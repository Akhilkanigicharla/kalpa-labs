// The vault: IndexedDB in this browser only (extension origin). unlimitedStorage in the manifest stops Chrome evicting it,
// and clearing browsing data does not touch extension storage (developer.chrome.com storage docs, read 19 Dec 2026).
import { type DBSchema, type IDBPDatabase, openDB } from "idb";
import { type Card, type Chat, type Folder, mergeMessages, type Msg, type Prompt, type SavedSearch, type SiteId, type Source } from "./model";

interface VaultDB extends DBSchema {
  chats: { key: string; value: Chat; indexes: { updatedAt: number; site: string } };
  folders: { key: string; value: Folder };
  prompts: { key: string; value: Prompt };
  trash: { key: string; value: { id: string; at: number; chat: Chat } };
  // v2 (Dec 2026, the 15 features)
  searches: { key: string; value: SavedSearch };
  cards: { key: string; value: Card; indexes: { due: number; chatId: string } };
  /** Meaning-search vectors, one per message: id = `${chatId}|${msgKey}` (feature 10). */
  vectors: { key: string; value: { id: string; chatId: string; v: Float32Array } ; indexes: { chatId: string } };
  /** Small values a feature keeps for itself (sync handles, last run, etc.). */
  kv: { key: string; value: { k: string; v: unknown } };
}

let dbp: Promise<IDBPDatabase<VaultDB>> | null = null;
export const DB_NAME = "chat-vault";
export function db(): Promise<IDBPDatabase<VaultDB>> {
  dbp ??= openDB<VaultDB>(DB_NAME, 2, {
    upgrade(d, old) {
      if (old < 1) {
        const c = d.createObjectStore("chats", { keyPath: "id" });
        c.createIndex("updatedAt", "updatedAt");
        c.createIndex("site", "site");
        d.createObjectStore("folders", { keyPath: "id" });
        d.createObjectStore("prompts", { keyPath: "id" });
        d.createObjectStore("trash", { keyPath: "id" });
      }
      if (old < 2) {   // existing vaults keep every chat; only new stores are added
        d.createObjectStore("searches", { keyPath: "id" });
        const k = d.createObjectStore("cards", { keyPath: "id" });
        k.createIndex("due", "due");
        k.createIndex("chatId", "chatId");
        d.createObjectStore("vectors", { keyPath: "id" }).createIndex("chatId", "chatId");
        d.createObjectStore("kv", { keyPath: "k" });
      }
    },
  });
  return dbp;
}
/** Tests only: forget the open connection (fake-indexeddb is reset between tests). */
export const _reset = () => { dbp = null; };

export async function kvGet<T>(k: string): Promise<T | undefined> { return (await (await db()).get("kv", k))?.v as T | undefined; }
export async function kvSet(k: string, v: unknown) { await (await db()).put("kv", { k, v }); }

export const uid = () => `${Date.now().toString(36)}${crypto.getRandomValues(new Uint32Array(1))[0]!.toString(36)}`;

export interface Incoming { site: SiteId; siteChatId: string; title: string; url: string; messages: Msg[]; createdAt?: number; updatedAt?: number; tags?: string[] }
export interface SaveResult { chat: Chat; created: boolean; added: number }

/** Saves or updates one chat. Folder, tags, pin and stars the person set are always kept. */
export async function saveChat(inc: Incoming, source: Source, now = Date.now()): Promise<SaveResult> {
  const d = await db();
  const id = `${inc.site}:${inc.siteChatId}`;
  const tx = d.transaction("chats", "readwrite");
  const old = await tx.store.get(id);
  if (old?.sealed) { await tx.done; throw new Error("sealed"); }   // in a locked folder: unlock it to save new messages
  const messages = mergeMessages(old?.messages ?? [], inc.messages);
  const chat: Chat = {
    id, site: inc.site, siteChatId: inc.siteChatId,
    title: (inc.title || old?.title || "Untitled chat").slice(0, 300),
    url: inc.url || old?.url || "",
    createdAt: Math.min(old?.createdAt ?? Number.POSITIVE_INFINITY, inc.createdAt ?? now),
    updatedAt: Math.max(old?.updatedAt ?? 0, inc.updatedAt ?? now),
    savedAt: now,
    source: old?.source === "page" ? "page" : source,
    folderId: old?.folderId ?? null, tags: old?.tags ?? (inc.tags ?? []).slice(0, 10), pinned: old?.pinned ?? false,
    messages,
  };
  await tx.store.put(chat);
  await tx.done;
  return { chat, created: !old, added: messages.length - (old?.messages.length ?? 0) };
}

/** Chats found in the browser's own history (lib/history.ts): title and link only. A chat already in the vault keeps
 *  everything it has; a link found before only gets a better title or a newer visit. */
export async function saveLinks(found: { site: SiteId; siteChatId: string; url: string; title: string; generic: boolean; at: number }[], now = Date.now()) {
  const d = await db();
  const tx = d.transaction("chats", "readwrite");
  let added = 0;
  for (const f of found) {
    const id = `${f.site}:${f.siteChatId}`;
    const old = await tx.store.get(id);
    const at = f.at || now;
    if (!old) {
      await tx.store.put({ id, site: f.site, siteChatId: f.siteChatId, title: f.title, url: f.url, createdAt: at, updatedAt: at, savedAt: now, source: "history", folderId: null, tags: [], pinned: false, messages: [] });
      added++;
    } else if (old.source === "history" && !old.messages.length && !old.sealed) {
      const title = f.generic && old.title ? old.title : f.title;
      if (title !== old.title || at > old.updatedAt) await tx.store.put({ ...old, title, updatedAt: Math.max(old.updatedAt, at) });
    }
  }
  await tx.done;
  return { found: found.length, added };
}
/** Takes away every link that only came from history (chats with saved messages stay). */
export async function removeLinks() {
  const d = await db();
  const tx = d.transaction("chats", "readwrite");
  let n = 0;
  for (const c of await tx.store.getAll()) if (c.source === "history" && !c.messages.length) { await tx.store.delete(c.id); n++; }
  await tx.done;
  return n;
}

export async function allChats(): Promise<Chat[]> {
  const list = await (await db()).getAll("chats");
  return list.sort((a, b) => Number(b.pinned) - Number(a.pinned) || b.updatedAt - a.updatedAt);
}
export const getChat = async (id: string) => (await db()).get("chats", id);
export async function updateChat(id: string, patch: Partial<Pick<Chat, "title" | "folderId" | "tags" | "pinned" | "messages">>): Promise<Chat | null> {
  const d = await db();
  const tx = d.transaction("chats", "readwrite");
  const c = await tx.store.get(id);
  if (!c) { await tx.done; return null; }
  // a sealed chat (private folder lock) is only ever rewritten by lib/lock.ts, so plain text never lands next to it
  if (c.sealed && Object.keys(patch).some((k) => k !== "pinned")) { await tx.done; throw new Error("sealed"); }
  if (patch.folderId && patch.folderId !== c.folderId && (await d.get("folders", patch.folderId))?.lock) { await tx.done; throw new Error("locked-folder"); }
  const next = { ...c, ...patch };
  await tx.store.put(next);
  await tx.done;
  return next;
}
export async function starMessage(chatId: string, key: string, on: boolean): Promise<Chat | null> {
  const c = await getChat(chatId);
  if (!c) return null;
  return updateChat(chatId, { messages: c.messages.map((m) => (m.key === key ? { ...m, starred: on } : m)) });
}

/** Delete goes to a trash first, so Undo can bring it back (UX pattern 19). Trash is emptied after 30 days. */
export async function trashChats(ids: string[], now = Date.now()): Promise<number> {
  const d = await db();
  const tx = d.transaction(["chats", "trash"], "readwrite");
  let n = 0;
  for (const id of ids) {
    const c = await tx.objectStore("chats").get(id);
    if (!c) continue;
    await tx.objectStore("trash").put({ id, at: now, chat: c });
    await tx.objectStore("chats").delete(id);
    n++;
  }
  await tx.done;
  return n;
}
export async function undoTrash(ids: string[]): Promise<number> {
  const d = await db();
  const tx = d.transaction(["chats", "trash"], "readwrite");
  let n = 0;
  for (const id of ids) {
    const t = await tx.objectStore("trash").get(id);
    if (!t) continue;
    await tx.objectStore("chats").put(t.chat);
    await tx.objectStore("trash").delete(id);
    n++;
  }
  await tx.done;
  return n;
}
export async function emptyOldTrash(now = Date.now(), days = 30): Promise<number> {
  const d = await db();
  const old = (await d.getAll("trash")).filter((t) => now - t.at > days * 864e5);
  for (const t of old) await d.delete("trash", t.id);
  return old.length;
}

export const allFolders = async () => (await (await db()).getAll("folders")).sort((a, b) => a.name.localeCompare(b.name));
export async function addFolder(name: string, parentId: string | null = null): Promise<Folder> {
  const f: Folder = { id: uid(), name: name.trim().slice(0, 60) || "New folder", createdAt: Date.now(), parentId };
  await (await db()).put("folders", f);
  return f;
}
export async function renameFolder(id: string, name: string) {
  const d = await db(); const f = await d.get("folders", id);
  if (f) await d.put("folders", { ...f, name: name.trim().slice(0, 60) || f.name });
}
/** Moves a folder (and everything inside it) under another folder, or to the top level (null). Never into itself. */
export async function moveFolder(id: string, parentId: string | null) {
  const d = await db();
  const tx = d.transaction("folders", "readwrite");
  const all = await tx.store.getAll();
  const f = all.find((x) => x.id === id);
  if (!f) { await tx.done; throw new Error("missing"); }
  if (parentId !== null) {
    if (!all.some((x) => x.id === parentId)) { await tx.done; throw new Error("missing"); }
    for (let p: string | null | undefined = parentId; p; p = all.find((x) => x.id === p)?.parentId) if (p === id) { await tx.done; throw new Error("cycle"); }
  }
  await tx.store.put({ ...f, parentId });
  await tx.done;
}
/** What removing a folder changed, so Undo can put it all back. */
export interface FolderRemoval { folder: Folder; chatIds: string[]; childIds: string[] }
/** Removing a folder never removes chats: its chats and its folders move up one level (to "No folder" at the top). */
export async function removeFolder(id: string): Promise<FolderRemoval | null> {
  const d = await db();
  const tx = d.transaction(["folders", "chats"], "readwrite");
  const folder = await tx.objectStore("folders").get(id);
  if (!folder) { await tx.done; return null; }
  if (folder.lock) { await tx.done; throw new Error("locked"); }   // its chats are sealed with the folder's passphrase
  const up = folder.parentId ?? null;
  const chatIds: string[] = [];
  const childIds: string[] = [];
  for (const c of await tx.objectStore("chats").getAll()) if (c.folderId === id) { chatIds.push(c.id); await tx.objectStore("chats").put({ ...c, folderId: up }); }
  for (const f of await tx.objectStore("folders").getAll()) if (f.parentId === id) { childIds.push(f.id); await tx.objectStore("folders").put({ ...f, parentId: up }); }
  await tx.objectStore("folders").delete(id);
  await tx.done;
  return { folder, chatIds, childIds };
}
/** Undo for removeFolder. */
export async function restoreFolder(r: FolderRemoval) {
  const d = await db();
  const tx = d.transaction(["folders", "chats"], "readwrite");
  await tx.objectStore("folders").put(r.folder);
  for (const id of r.chatIds) { const c = await tx.objectStore("chats").get(id); if (c && !c.sealed) await tx.objectStore("chats").put({ ...c, folderId: r.folder.id }); }
  for (const id of r.childIds) { const f = await tx.objectStore("folders").get(id); if (f) await tx.objectStore("folders").put({ ...f, parentId: r.folder.id }); }
  await tx.done;
}

// ---------- smart folders: saved searches (feature 3)
export const allSearches = async () => (await (await db()).getAll("searches")).sort((a, b) => a.name.localeCompare(b.name));
export async function saveSearch(s: Partial<SavedSearch> & { query: string }): Promise<SavedSearch> {
  const v: SavedSearch = { id: s.id ?? uid(), name: (s.name || s.query).trim().slice(0, 60) || "Saved search", query: s.query.trim().slice(0, 300), createdAt: s.createdAt ?? Date.now(), ...(s.pinned ? { pinned: true } : {}) };
  await (await db()).put("searches", v);
  return v;
}
export const removeSearch = async (id: string) => (await db()).delete("searches", id);

export const allPrompts = async () => (await (await db()).getAll("prompts")).sort((a, b) => (b.usedAt ?? b.createdAt) - (a.usedAt ?? a.createdAt));
export async function savePrompt(p: Partial<Prompt> & { text: string }): Promise<Prompt> {
  const v: Prompt = { id: p.id ?? uid(), title: (p.title || (p.text.split("\n")[0] ?? "")).trim().slice(0, 80), text: p.text.slice(0, 20000), createdAt: p.createdAt ?? Date.now(), usedAt: p.usedAt };
  await (await db()).put("prompts", v);
  return v;
}
export const removePrompt = async (id: string) => (await db()).delete("prompts", id);

/** Writes a whole chat as given (used by the folder lock to seal and unseal). */
export async function putChat(c: Chat) { await (await db()).put("chats", c); }

/** Everything, for a backup file. Chats in a locked folder stay sealed in it (only their passphrase opens them). */
export async function dump() {
  const d = await db();
  return { kind: "ai-chat-vault-backup", v: 1, at: Date.now(), chats: await d.getAll("chats"), folders: await d.getAll("folders"), prompts: await d.getAll("prompts"), searches: await d.getAll("searches"), cards: await d.getAll("cards") };
}
export type Dump = Omit<Awaited<ReturnType<typeof dump>>, "searches" | "cards"> & { searches?: SavedSearch[]; cards?: Card[] };
/** Restore merges: nothing already in the vault is removed. */
export async function restoreDump(b: Dump): Promise<{ chats: number; folders: number; prompts: number }> {
  if (b?.kind !== "ai-chat-vault-backup" || !Array.isArray(b.chats)) throw new Error("not-a-backup");
  const d = await db();
  // a folder already here wins: its lock (if any) is the one its sealed chats were made with
  for (const f of b.folders ?? []) if (f?.id && f.name && !(await d.get("folders", f.id))) await d.put("folders", f);
  for (const p of b.prompts ?? []) if (p?.id && p.text) await d.put("prompts", p);
  for (const s of b.searches ?? []) if (s?.id && typeof s.query === "string" && s.name) await d.put("searches", s);
  for (const k of b.cards ?? []) if (k?.id && k.chatId && typeof k.front === "string" && !(await d.get("cards", k.id))) await d.put("cards", k);
  let n = 0;
  for (const c of b.chats) {
    if (!c?.id || !c.site || !Array.isArray(c.messages)) continue;
    const old = await d.get("chats", c.id);
    if (old && (old.sealed || c.sealed)) { n++; continue; }   // sealed text can't be merged; the copy already here is kept
    await d.put("chats", old ? { ...c, messages: mergeMessages(old.messages, c.messages), folderId: old.folderId ?? c.folderId, tags: [...new Set([...old.tags, ...c.tags])] } : c);
    n++;
  }
  return { chats: n, folders: b.folders?.length ?? 0, prompts: b.prompts?.length ?? 0 };
}
