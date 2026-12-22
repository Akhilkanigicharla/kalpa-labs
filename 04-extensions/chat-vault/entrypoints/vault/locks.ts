// Open folder locks for this page only (feature 12). Keys live in memory; closing the vault or 15 idle minutes forgets them.
import * as db from "../../lib/db";
import { moveIn, moveOut } from "../../lib/lock";

export const openKeys = new Map<string, CryptoKey>();
let idle = 0;
const IDLE_MS = 15 * 60_000;
export function keepOpen(onLock: () => void) {
  clearTimeout(idle);
  if (openKeys.size) idle = window.setTimeout(() => { openKeys.clear(); onLock(); }, IDLE_MS);
}

/** Moves a chat to a folder, sealing or unsealing on the way when a locked folder is involved. Returns a message on refusal. */
export async function moveChat(id: string, to: string | null): Promise<string | null> {
  const stored = await db.getChat(id);
  if (!stored) return null;
  const folders = await db.allFolders();
  const target = to ? folders.find((f) => f.id === to) : null;
  const fromKey = stored.sealed && stored.folderId ? openKeys.get(stored.folderId) : undefined;
  if (stored.sealed && !fromKey) return "This chat is in a locked folder. Unlock the folder first to move it.";
  const toKey = target?.lock ? openKeys.get(target.id) : undefined;
  if (target?.lock && !toKey) return `"${target.name}" is locked. Unlock it first to move chats in.`;
  if (stored.sealed) await moveOut(stored, fromKey!, target?.lock ? null : to);
  if (target?.lock) await moveIn((await db.getChat(id))!, target, toKey!);
  else if (!stored.sealed) await db.updateChat(id, { folderId: to });
  return null;
}
