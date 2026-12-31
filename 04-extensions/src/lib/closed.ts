// v2.7 review (22 Dec 2026): Tab Lifeboat promised "a crash or close never wipes your tabs", but it only saved every
// 5 minutes, and Free keeps 3 of those. A window closed by mistake could be in no copy at all. Now (as Tab Session
// Manager does) the background keeps the last state of every open window in storage.session, updated a moment after any
// tab change, and the moment a window closes it is saved as its own "Closed window" copy. Those copies don't count
// toward the 3 automatic snapshots; the newest CLOSED_KEEP are kept on every plan.
import { CAPS, clip, newId, restorable, type SavedWindow, type Session } from "./model";

export const CLOSED_KEEP = 10;
/** A closed window is worth a copy only with at least this many pages that can be reopened (a lone tab is noise). */
export const CLOSED_MIN_TABS = 2;
export type Live = Record<string, SavedWindow>;

/** v2.8.1 (fourth check): closing a window's tabs one by one (Ctrl+W held) and then the window. The live record is
 *  written while the tabs go, so on its own it ends up holding 2 or 3 of 10. When the first tab of a run of closes goes,
 *  the record from just before it is kept aside; if the window closes while that run is still going (each close within
 *  CLOSE_STREAK of the last), the fuller record is saved. Tabs closed earlier, with a pause, stay closed. */
export const CLOSE_STREAK = 5_000;
export type Shrink = Record<string, { full: SavedWindow; last: number }>;
type Area = { get(k: string): Promise<Record<string, unknown>> };
export async function shrinkOf(a: Area): Promise<Shrink> {
  const v = (await a.get("liveShrink").catch(() => ({}) as Record<string, unknown>)).liveShrink;
  return v && typeof v === "object" ? (v as Shrink) : {};
}
export function noteTabClose(sh: Shrink, live: Live, winId: number, now: number): Shrink {
  const k = String(winId), cur = sh[k];
  if (cur && now - cur.last <= CLOSE_STREAK) return { ...sh, [k]: { ...cur, last: now } };
  const out = { ...sh }; delete out[k];
  if (live[k]) out[k] = { full: live[k], last: now };
  return out;
}
export function closingCopy(live: Live, sh: Shrink, winId: number, now: number): SavedWindow | undefined {
  const k = String(winId), s = sh[k], cur = live[k];
  return s && now - s.last <= CLOSE_STREAK && s.full.tabs.length > (cur?.tabs.length ?? 0) ? s.full : cur;
}

/** Adds or replaces the windows just captured. Never drops a window: only its close event does (a capture taken while a
 *  window is closing no longer sees it, and must not erase the state we are about to save). */
export function upsertLive(live: Live, ids: number[], wins: SavedWindow[]): Live {
  const out: Live = { ...live };
  ids.forEach((id, i) => { const w = wins[i]; if (w) out[String(id)] = w; });
  return out;
}
/** The copy saved when a window closes, or null if it held fewer than CLOSED_MIN_TABS pages worth reopening. */
export function closedSession(w: SavedWindow | undefined, now: number, label: string): Session | null {
  if (!w) return null;
  const tabs = w.tabs.filter((t) => restorable(t.url));
  if (tabs.length < CLOSED_MIN_TABS) return null;
  const keys = new Set(tabs.map((t) => t.groupKey).filter(Boolean));
  return { id: newId(), kind: "auto", closed: true, createdAt: now, name: clip(label, CAPS.name),
    windows: [{ tabs, groups: w.groups.filter((g) => keys.has(g.key)), focused: true }] };
}
/** Which closed-window copies to delete: all but the newest CLOSED_KEEP (starred ones are the person's and stay). */
export function closedToDrop(sessions: Pick<Session, "id" | "createdAt" | "kind" | "closed" | "starred" | "kept">[], keep = CLOSED_KEEP): string[] {
  return sessions.filter((s) => s.kind === "auto" && s.closed && !s.starred && !s.kept).sort((a, b) => b.createdAt - a.createdAt).slice(keep).map((s) => s.id);
}
/** A schedule's "save and close": every window it opened goes back into the session together (it used to save each
 *  window over the last, so a 2-window session came back with 1). Windows with nothing to save are left out. */
export function mergeWindows(caps: SavedWindow[][]): SavedWindow[] {
  return caps.flat().filter((w) => w.tabs.some((t) => restorable(t.url)));   // v2.8.1: a window of only a new tab saves nothing over the session
}
