// The vault's shared state. ES module exports are live: screens read these directly; only this file changes them.
import * as db from "../../lib/db";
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
