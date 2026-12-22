// The vault's shared state. ES module exports are live: screens read these directly; only this file changes them.
import * as db from "../../lib/db";
import { openChat } from "../../lib/lock";
import { openKeys } from "./locks";
import type { Chat, Folder } from "../../lib/model";
import { proState } from "../../lib/pro";
import { VaultIndex } from "../../lib/search";
import { getSettings, type Settings, setSettings } from "../../lib/settings";

export let settings: Settings;
export let index = new VaultIndex();
export let chats: Chat[] = [];
export let folders: Folder[] = [];
export let ready = false;
export const isPro = () => proState(settings?.pro).pro;

const after: Array<() => void> = [];
/** Called after every reload (the side bar redraws its folders). */
export const onReload = (fn: () => void) => { after.push(fn); };

export async function reload() {
  [chats, folders] = await Promise.all([db.allChats(), db.allFolders()]);
  // chats in a locked folder that is open this session are read in memory only (never written back as plain text)
  if (openKeys.size) chats = await Promise.all(chats.map((c) => { const k = c.sealed && c.folderId ? openKeys.get(c.folderId) : undefined; return k ? openChat(c, k).catch(() => c) : c; }));
  index = new VaultIndex(chats);
  ready = true;
  for (const fn of after) fn();
}
export async function loadSettings() { settings = await getSettings(); return settings; }
export async function updateSettings(patch: Partial<Settings>) { settings = await setSettings(patch); return settings; }
export const useSettings = (s: Settings) => { settings = s; };

let renderFn: () => Promise<void> = async () => {};
/** Redraws the current screen (set by main.ts). */
export const render = () => renderFn();
export const setRender = (fn: () => Promise<void>) => { renderFn = fn; };
