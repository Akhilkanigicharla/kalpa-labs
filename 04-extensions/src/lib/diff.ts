// v2.2: "What changed?" (research #15: nobody offers it). Compares the tabs open now with an earlier automatic
// snapshot and lists the pages that were open then and are gone now, with one-click reopen. Built on the snapshots
// Tab Lifeboat already takes every 5 minutes, so it works offline and sends nothing anywhere.
import { restorable, sameKey, type SavedTab, type Session } from "./model";

export type Since = "hour" | "morning" | "yesterday";
export const SINCE: { id: Since; label: string }[] = [
  { id: "hour", label: "In the last hour" }, { id: "morning", label: "Since this morning" }, { id: "yesterday", label: "Since this time yesterday" },
];

/** The snapshot to compare against: the newest automatic snapshot at or before the time ("hour", "yesterday"), or the
 *  first one taken today ("morning"). Manual saves count when no snapshot fits. */
export function baseline(sessions: Session[], since: Since, now: number): Session | null {
  const has = (s: Session) => s.windows.some((w) => w.tabs.length);
  const pool = sessions.filter((s) => has(s) && !s.closed && s.source !== "space" && s.source !== "archive");
  const pick = (list: Session[]) => list.find((s) => s.kind === "auto") ?? list[0] ?? null;
  if (since === "morning") {
    const start = new Date(now); start.setHours(0, 0, 0, 0);
    return pick(pool.filter((s) => s.createdAt >= start.getTime() && s.createdAt <= now).sort((a, b) => a.createdAt - b.createdAt));
  }
  const at = now - (since === "hour" ? 3_600_000 : 86_400_000);
  return pick(pool.filter((s) => s.createdAt <= at).sort((a, b) => b.createdAt - a.createdAt));
}

export interface Diff { at: number; gone: SavedTab[]; added: number; kept: number }
/** Pages open in the snapshot and not open now (each address once), and how many open now weren't there then. */
export function diffTabs(then: Session, nowTabs: { url: string }[]): Diff {
  const nowKeys = new Set(nowTabs.map((t) => sameKey(t.url)));
  const thenKeys = new Set<string>(); const gone: SavedTab[] = []; let kept = 0;
  for (const w of then.windows) for (const t of w.tabs) {
    if (!restorable(t.url)) continue;
    const k = sameKey(t.url); if (thenKeys.has(k)) continue; thenKeys.add(k);
    if (nowKeys.has(k)) kept++; else gone.push({ url: t.url, title: t.title || t.url });
  }
  const added = [...nowKeys].filter((k) => !thenKeys.has(k) && /^https?:/i.test(k)).length;
  return { at: then.createdAt, gone, added, kept };
}
