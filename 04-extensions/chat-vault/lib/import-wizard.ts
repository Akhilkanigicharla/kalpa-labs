// The import guide's memory: which AIs the person uses and how far each export has got (not started, requested and
// waiting for the email, file ready, imported). Kept in the vault's own small-values store, on this computer only.
import * as db from "./db";
import { guideFor } from "./export-guides";
import type { Imported } from "./import-base";
import { SITE_IDS, SITE_NAMES, type SiteId } from "./model";

export type Status = "todo" | "requested" | "ready" | "imported";
export interface SiteState { status: Status; requestedAt?: number; importedAt?: number; chats?: number }
export interface WizardState { picked: SiteId[]; sites: Partial<Record<SiteId, SiteState>> }

export const KEY = "import.wizard";
export const STATUS_LABEL: Record<Status, string> = { todo: "Not started", requested: "Requested, waiting for email", ready: "File ready", imported: "Imported" };
const DAY = 86400e3;

export const emptyWizard = (): WizardState => ({ picked: [], sites: {} });
export async function loadWizard(): Promise<WizardState> {
  const s = await db.kvGet<WizardState>(KEY);
  if (!s || !Array.isArray(s.picked)) return emptyWizard();
  return { picked: s.picked.filter((x) => SITE_IDS.includes(x)), sites: s.sites ?? {} };
}
export const saveWizard = (s: WizardState) => db.kvSet(KEY, s);

/** Turns an AI on or off in "Which AIs do you use?" (order kept as the sites list). */
export function pick(s: WizardState, site: SiteId, on: boolean): WizardState {
  const set = new Set(s.picked);
  if (on) set.add(site); else set.delete(site);
  return { ...s, picked: SITE_IDS.filter((x) => set.has(x)) };
}

export function setStatus(s: WizardState, site: SiteId, status: Status, now = Date.now()): WizardState {
  const old = s.sites[site] ?? { status: "todo" };
  const next: SiteState = { ...old, status };
  if (status === "requested") next.requestedAt = now;
  if (status === "todo") { delete next.requestedAt; delete next.importedAt; delete next.chats; }
  return { ...s, sites: { ...s.sites, [site]: next } };
}

/** After an import: each AI found gets "Imported N chats" (and joins the picked list if it wasn't in it). */
export function markImported(s: WizardState, chats: Imported[], now = Date.now()): WizardState {
  const per = new Map<SiteId, number>();
  for (const c of chats) per.set(c.site, (per.get(c.site) ?? 0) + 1);
  let out = s;
  for (const [site, n] of per) {
    out = pick(out, site, true);
    out = { ...out, sites: { ...out.sites, [site]: { ...(out.sites[site] ?? {}), status: "imported", importedAt: now, chats: n } } };
  }
  return out;
}

const ago = (ms: number) => {
  const d = Math.floor(ms / DAY);
  if (d >= 1) return d === 1 ? "yesterday" : `${d} days ago`;
  const h = Math.floor(ms / 3600e3);
  return h >= 1 ? `${h} hour${h === 1 ? "" : "s"} ago` : "just now";
};
const date = (t: number) => new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

/** One friendly line under each AI's card: where things stand and what to watch for. */
export function reminder(site: SiteId, st: SiteState | undefined, now = Date.now()): string {
  const g = guideFor(site), name = SITE_NAMES[site];
  const link = g.linkDays ? ` When it arrives, download it within ${g.expiry.replace(/ after the email arrives$/, "")}: the link stops working after that.` : "";
  switch (st?.status ?? "todo") {
    case "requested": {
      const waited = now - (st?.requestedAt ?? now);
      const late = site === "chatgpt" ? waited > 7 * DAY : site === "gemini" ? waited > 3 * DAY : waited > 2 * DAY;
      return `Requested ${ago(waited)} (${date(st?.requestedAt ?? now)}). ${name} says: ${g.wait}.${link}${late ? " Still nothing? Check spam, then ask again." : ""}`;
    }
    case "ready": return `File ready: drop it below.${g.linkDays ? ` The link works for ${g.expiry}.` : ""}`;
    case "imported": return `Imported ${(st?.chats ?? 0).toLocaleString()} chat${st?.chats === 1 ? "" : "s"} on ${date(st?.importedAt ?? now)}. Export again any time: importing again updates chats, never doubles them.`;
    default: return g.instant ? "Takes a minute: the file comes straight away." : `Not started. ${name} sends the file by email (${g.wait}).`;
  }
}

/** Which AI a report's format names ("Gemini (Google Takeout)" → gemini). */
export const siteOfFormat = (f: string): SiteId | undefined => SITE_IDS.find((s) => f.toLowerCase().startsWith(SITE_NAMES[s].toLowerCase()));
