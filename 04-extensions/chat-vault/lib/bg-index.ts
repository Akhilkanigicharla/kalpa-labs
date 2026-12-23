// The background's own search index, for the address bar ("ai" + words) and the side panel. Built once from the vault
// when first needed and kept while the background runs, so a keystroke searches memory, never the whole database.
// It stays true to the vault three ways: a save's change note refreshes just those chats; a vault page that changed
// something (rename, delete, import) says so and the next search re-checks every chat against a cheap fingerprint; and
// before answering, the count and the newest change time are compared with the database (two small reads).
import { db, getChat } from "./db";
import type { Chat } from "./model";
import { VaultIndex } from "./search";

const print = (c: Chat) => `${c.updatedAt}|${c.messages.length}|${c.title}|${c.tags.join(",")}|${c.url}`;
const usable = (c: Chat | undefined): c is Chat => !!c && !c.sealed;   // a locked chat has nothing to search in the open

let index: VaultIndex | null = null;
const prints = new Map<string, string>();
let sig = "";
let dirty = false;
let checkedAt = 0;
let work: Promise<unknown> = Promise.resolve();
/** Runs jobs one after another, so a refresh never interleaves with a build. */
const serial = <T>(fn: () => Promise<T>): Promise<T> => { const p = work.then(fn, fn); work = p.catch(() => {}); return p; };

/** How many chats, and the newest change time: changes when a chat is added, removed or updated. */
async function signature(): Promise<string> {
  const d = await db();
  const tx = d.transaction("chats");
  const [n, cur] = await Promise.all([tx.store.count(), tx.store.index("updatedAt").openKeyCursor(null, "prev")]);
  return `${n}|${cur?.key ?? 0}`;
}
async function build() {
  const all = (await (await db()).getAll("chats")).filter(usable);
  index = new VaultIndex(all);
  prints.clear();
  for (const c of all) prints.set(c.id, print(c));
  sig = await signature();
  dirty = false;
}
/** Re-checks every chat against its fingerprint and refreshes only those that differ. */
async function reconcile() {
  if (!index) return build();
  const all = (await (await db()).getAll("chats")).filter(usable);
  const seen = new Set<string>();
  for (const c of all) {
    seen.add(c.id);
    const p = print(c);
    if (prints.get(c.id) !== p) { index.add(c); prints.set(c.id, p); }
  }
  for (const id of [...prints.keys()]) if (!seen.has(id)) { index.remove(id); prints.delete(id); }
  sig = await signature();
  dirty = false;
}

/** The index, up to date. The first call builds it (about 2 s for 5,000 chats); later calls cost two small reads at most
 *  once a second. */
export function getIndex(): Promise<VaultIndex> {
  return serial(async () => {
    if (!index) await build();
    else if (dirty) await reconcile();
    else if (Date.now() - checkedAt > 1000) { if ((await signature()) !== sig) await reconcile(); }
    checkedAt = Date.now();
    return index!;
  });
}
/** Starts building in the background (the address bar calls this as soon as "ai " is typed). */
export const warm = () => { void getIndex().catch(() => {}); };

/** A save changed these chats (null: too many to list): refresh them, or re-check everything on the next search. */
export function changed(ids: string[] | null): Promise<void> {
  if (!index) return Promise.resolve();
  if (!ids) { dirty = true; return Promise.resolve(); }
  return serial(async () => {
    for (const id of ids) {
      const c = await getChat(id);
      if (usable(c)) { index!.add(c); prints.set(c.id, print(c)); } else { index!.remove(id); prints.delete(id); }
    }
    sig = await signature();
  });
}
/** Something changed that no note listed (a rename or delete in the vault): re-check on the next search. */
export const stale = () => { dirty = true; };
/** Tests only. */
export const _forget = () => { index = null; prints.clear(); sig = ""; dirty = false; checkedAt = 0; };
