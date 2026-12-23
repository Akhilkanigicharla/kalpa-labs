// Saving imported chats without ever making a second copy: a chat is known by its site and its id on that site, so the
// same export (or a newer one) brought in again updates chats in place. The same chat found in two dropped files at once
// is folded into one first. The totals are checked against the vault itself: duplicates must stay 0.
import * as db from "./db";
import type { Imported } from "./import-base";
import { mergeMessages } from "./model";
import { breathe } from "./zip-stream";

export interface SaveTotals {
  /** Chats the vault did not have. */ added: number;
  /** Chats it had, now with new messages (or words for a chat that was only a link). */ updated: number;
  /** Chats it already had exactly. */ same: number;
  /** In a locked folder: left alone until the folder is opened. */ locked: number;
  /** Extra copies the vault gained (new chats beyond `added`); always 0 unless something is wrong. */ duplicates: number;
}

const key = (c: Imported) => `${c.site}:${c.siteChatId}`;

/** The same chat in several dropped files (two exports, or split files that repeat a chat) becomes one. */
export function foldBatch(list: Imported[]): Imported[] {
  const by = new Map<string, Imported>();
  for (const c of list) {
    const o = by.get(key(c));
    if (!o) { by.set(key(c), c); continue; }
    const newer = c.updatedAt >= o.updatedAt ? c : o, older = newer === c ? o : c;
    by.set(key(c), { ...newer, messages: mergeMessages(older.messages, newer.messages), createdAt: Math.min(o.createdAt, c.createdAt), updatedAt: Math.max(o.updatedAt, c.updatedAt) });
  }
  return [...by.values()];
}

async function count() { return (await db.db()).count("chats"); }

/** Saves every chat; onProgress(done, total) between steps so a long list never freezes the page. */
export async function saveBatch(list: Imported[], onProgress?: (done: number, total: number) => void): Promise<SaveTotals> {
  const chats = foldBatch(list);
  const t: SaveTotals = { added: 0, updated: 0, same: 0, locked: 0, duplicates: 0 };
  const before = await count();
  for (let i = 0; i < chats.length; i++) {
    try {
      const s = await db.saveChat(chats[i]!, "import");
      if (s.created) t.added++; else if (s.added > 0) t.updated++; else t.same++;
    } catch (e) {
      if ((e as Error).message === "sealed") t.locked++; else throw e;
    }
    if (i % 50 === 49) { onProgress?.(i + 1, chats.length); await breathe(); }
  }
  onProgress?.(chats.length, chats.length);
  t.duplicates = Math.max(0, (await count()) - before - t.added);
  return t;
}

/** "12 new · 340 updated · 5 already up to date · 0 duplicates" */
export function totalsLine(t: SaveTotals): string {
  const n = (x: number) => x.toLocaleString();
  return [`${n(t.added)} new`, `${n(t.updated)} updated`, t.same ? `${n(t.same)} already up to date` : "", t.locked ? `${n(t.locked)} in locked folders (open them, then import again)` : "", `${n(t.duplicates)} duplicates`].filter(Boolean).join(" · ");
}

/** The one line on top of an import's summary: "3 files · 1,240 chats · 12 new · 0 duplicates", with updated, up-to-date
 *  and locked counts only when there are any. */
export function summaryLine(files: number, t: SaveTotals): string {
  const n = (x: number) => x.toLocaleString();
  const chats = t.added + t.updated + t.same;
  return [`${n(files)} ${files === 1 ? "file" : "files"}`, `${n(chats)} ${chats === 1 ? "chat" : "chats"}`, `${n(t.added)} new`,
    t.updated ? `${n(t.updated)} updated` : "", t.same ? `${n(t.same)} already up to date` : "", t.locked ? `${n(t.locked)} in locked folders` : "",
    `${n(t.duplicates)} duplicates`].filter(Boolean).join(" · ");
}
