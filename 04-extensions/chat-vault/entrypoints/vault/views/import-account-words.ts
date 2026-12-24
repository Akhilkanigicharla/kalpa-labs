// The plain words of the account-sync card (views/import-account.ts): what a run's progress line says, why a sync can't
// start, and the line for a site where sync isn't offered. Kept apart so the card's code stays short and every message
// is in one place for review and translation.
import type { SiteId } from "../../../lib/model";
import type { Progress } from "../../../lib/sync/run";
import { DAILY_CAP } from "../../../lib/sync/store";
import type { Availability } from "../../../lib/sync-policy";
import { plural } from "../ui";

export const ACTIVE = new Set<Progress["phase"]>(["listing", "reading", "paused", "waiting"]);
export const PROBLEM = new Set<Progress["phase"]>(["sign-in", "challenge", "busy", "error"]);

const minutes = (ms = 0) => Math.max(1, Math.round(ms / 60_000));

export function progressWords(name: string, p: Progress): string {
  switch (p.phase) {
    case "listing": return `Reading your ${name} chat list…${p.found ? ` ${plural(p.found, "chat")} found so far.` : ""}`;
    case "reading": return `Saving ${p.done} of ${p.total}`;
    case "paused": return `Paused at ${p.done} of ${p.total}. Press Resume to go on.`;
    case "waiting": return `${name} asked us to slow down. Trying again in about ${plural(minutes(p.waitMs), "minute")}; you can cancel.`;
    case "done": return p.total ? `Done: ${plural(p.saved, "chat")} saved or updated.` : "Done: everything was already up to date.";
    case "partial": return `${plural(p.saved, "chat")} saved today. To go easy on ${name}, sync reads at most ${DAILY_CAP} chats a day; press Sync now tomorrow for the rest.`;
    case "cancelled": return `Stopped. ${plural(p.saved, "chat")} saved before you stopped.`;
    case "sign-in": return `${name} says you're signed out. Sign in to ${name} in that tab, then press Sync now.`;
    case "challenge": return `${name} showed a check page or answered in a way we didn't expect, so sync stopped and won't retry by itself. Open ${name}, make sure it works, then try again later. ${plural(p.saved, "chat")} saved.`;
    case "busy": return `${name} is busy or asked us to slow down, so sync stopped. ${plural(p.saved, "chat")} saved. Please try again later.`;
    default: return `Something went wrong. ${plural(p.saved, "chat")} saved; your vault is safe. Try again later, or use the export file.`;
  }
}

/** Why "Sync now" didn't start, in plain words. */
export function startWords(name: string, why?: string): string {
  switch (why) {
    case "running": return "A sync is already running in that tab.";
    case "off-by-us": return `Sync from ${name} isn't available right now. Import its export file instead.`;
    case "not-accepted": return "Turn the switch off and on again to read the short notice first.";
    case "no-consent": return "Open the welcome screen and say yes to saving chats first.";
    case "daily-cap": return `You've synced ${DAILY_CAP} chats from ${name} today. Press Sync now tomorrow for the rest.`;
    case "wrong-site": return `That tab isn't ${name}. Open ${name} in a tab, then press Sync now.`;
    default: return "Turn the switch on first.";
  }
}

/** A site where sync isn't offered: later (a beta) or not at all. */
export const unavailableWords = (name: string, a: Availability) =>
  a === "later" ? `Sync from ${name} isn't available yet. Import its export file instead.` : `Sync from ${name} isn't available. Import its export file instead.`;

/** The company behind each site, for the notice's "not affiliated" line. */
export const COMPANY: Partial<Record<SiteId, string>> = { chatgpt: "OpenAI", claude: "Anthropic", gemini: "Google", deepseek: "DeepSeek", grok: "xAI" };
