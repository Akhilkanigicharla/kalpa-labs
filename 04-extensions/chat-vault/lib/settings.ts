// Small settings kept in browser.storage.local (the chats themselves are in IndexedDB, lib/db.ts).
import type { SiteId } from "./model";
import type { ProRecord } from "./pro";

export interface Settings {
  /** The person said yes on the welcome screen to the vault reading the AI chat pages they save (Chrome Web Store rule). */
  consent: boolean;
  /** Sites where open chats are saved by themselves. Empty until the person turns a site on. */
  autoSave: SiteId[];
  /** The small "Save" button shown on AI chat pages. */
  pageButton: boolean;
  /** "light" (white) unless the person picks dark; "system" is kept only for settings saved by older versions. */
  theme: "system" | "light" | "dark";
  pro: ProRecord | null;
  /** Shown once: the tip about keyboard shortcuts. */
  tipSeen: boolean;
}
export const DEFAULTS: Settings = { consent: false, autoSave: [], pageButton: true, theme: "light", pro: null, tipSeen: false };

export async function getSettings(): Promise<Settings> {
  const got = await browser.storage.local.get(Object.keys(DEFAULTS));
  return { ...DEFAULTS, ...(got as Partial<Settings>) };
}
export async function setSettings(patch: Partial<Settings>): Promise<Settings> {
  await browser.storage.local.set(patch);
  return getSettings();
}
