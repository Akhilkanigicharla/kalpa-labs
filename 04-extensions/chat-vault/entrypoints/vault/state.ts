// The vault's shared state. ES module exports are live: screens read these directly; only this file changes them.
import * as db from "../../lib/db";
import { openChat } from "../../lib/lock";
import { openKeys } from "./locks";
import type { Chat, Folder } from "../../lib/model";
import { PAYMENTS_ON, proState } from "../../lib/pro";
import { VaultIndex } from "../../lib/search";
import { getSettings, type Settings, setSettings } from "../../lib/settings";

export let settings: Settings;
export let index = new VaultIndex();
export let chats: Chat[] = [];
export let folders: Folder[] = [];
export let ready = false;
/** Every feature is unlocked while payments are off (early access). With payments on, a confirmed pass unlocks them. */
export const isPro = () => !PAYMENTS_ON || proState(settings?.pro).pro;
/** True while nothing can be bought: no Pro walls, no price page in the side bar. */
export const allFree = !PAYMENTS_ON;

const after: Array<() => void> = [];
/** Called after every reload (the side bar redraws its folders). */
export const onReload = (fn: () => void) => { after.push(fn); };

export async function reload() {
  // after the first load, a reload follows a change made here (import, rename, delete): the address bar's index re-checks
  if (ready) void browser.runtime.sendMessage({ type: "vault:changed" }).catch(() => {});
  [chats, folders] = await Promise.all([db.allChats(), db.allFolders()]);
  // chats in a locked folder that is open this session are read in memory only (never written back as plain text)
  if (openKeys.size) chats = await Promise.all(chats.map((c) => { const k = c.sealed && c.folderId ? openKeys.get(c.folderId) : undefined; return k ? openChat(c, k).catch(() => c) : c; }));
  index = new VaultIndex(chats);
  ready = true;
  for (const fn of after) fn();
}
const order = (a: Chat, b: Chat) => Number(b.pinned) - Number(a.pinned) || b.updatedAt - a.updatedAt;   // as db.allChats
/** Refreshes only the chats that changed (a save in another tab, the side panel or auto-save), and their search entries. */
export async function refreshChats(ids: string[]) {
  if (!ready) return reload();
  const next = [...chats];
  for (const id of ids) {
    let c = await db.getChat(id);
    const k = c?.sealed && c.folderId ? openKeys.get(c.folderId) : undefined;
    if (c && k) c = await openChat(c, k).catch(() => c);
    const at = next.findIndex((x) => x.id === id);
    if (!c) { if (at >= 0) next.splice(at, 1); index.remove(id); continue; }
    if (at >= 0) next[at] = c; else next.push(c);
    index.add(c);
  }
  chats = next.sort(order);   // a new array, so caches keyed on the list (related chats) refresh
  for (const fn of after) fn();
}
export async function loadSettings() { settings = await getSettings(); return settings; }
export async function updateSettings(patch: Partial<Settings>) { settings = await setSettings(patch); return settings; }
export const useSettings = (s: Settings) => { settings = s; };

let renderFn: () => Promise<void> = async () => {};
/** Redraws the current screen (set by main.ts). */
export const render = () => renderFn();
export const setRender = (fn: () => Promise<void>) => { renderFn = fn; };
