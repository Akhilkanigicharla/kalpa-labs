// v2.8 "Someday" card (Tabs.do, UIST 2021: people close tabs once they trust the tabs will come back to them). One old
// saved tab is shown at a time, the same one all day, with Open / Done with it / Not now. Nothing is deleted: "Done"
// only stops that page from being shown again. Pure functions; the popup draws the card (entrypoints/popup/extras.ts).
import { restorable, sameKey, type Session } from "./model";

export interface Someday { sessionId: string; sessionName: string; url: string; title: string; savedAt: number }
export const SOMEDAY = { minDays: 14, maxDone: 500 } as const;

/** The day on the customer's own clock (2026-12-25), not in London: "today" must not change in the middle of their morning. */
export const localDay = (now = Date.now()) => { const d = new Date(now); return new Date(now - d.getTimezoneOffset() * 60_000).toISOString().slice(0, 10); };

/** A small stable number for a day (FNV-1a), so the card doesn't change every time the popup opens. */
function dayHash(text: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h;
}

/** Today's card: a tab from a session the person saved or imported at least 14 days ago, that isn't open now and that
 *  they haven't marked done. Automatic snapshots and closed windows are left out (they weren't chosen). */
export function pickSomeday(sessions: Session[], done: Iterable<string>, openUrls: Iterable<string>, now = Date.now(), minDays: number = SOMEDAY.minDays): Someday | null {
  const skip = new Set([...done, ...openUrls].map(sameKey));
  const seen = new Set<string>(); const pool: Someday[] = [];
  for (const s of sessions) {
    if ((s.kind !== "manual" && s.kind !== "import") || s.closed || now - s.createdAt < minDays * 864e5) continue;
    for (const w of s.windows) for (const t of w.tabs) {
      const k = sameKey(t.url);
      if (!restorable(t.url) || skip.has(k) || seen.has(k)) continue;
      seen.add(k); pool.push({ sessionId: s.id, sessionName: s.name, url: t.url, title: t.title || t.url, savedAt: s.createdAt });
    }
  }
  if (!pool.length) return null;
  pool.sort((a, b) => (a.url < b.url ? -1 : a.url > b.url ? 1 : 0));
  return pool[dayHash(localDay(now)) % pool.length] ?? null;
}

/** The "done" list after marking one more page: newest last, capped so storage stays small. */
export function markDone(done: unknown, url: string, max: number = SOMEDAY.maxDone): string[] {
  const list = (Array.isArray(done) ? done : []).filter((x): x is string => typeof x === "string" && x.length <= 8192);
  const k = sameKey(url);
  return [...list.filter((x) => x !== k), k].slice(-max);
}
