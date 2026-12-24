// v2.9 the spare copy. Research (04-extensions/research, 24 Dec 2026): the most common one-star review of the big tab
// savers is "everything I saved vanished after an update", and Chromium extension developers report IndexedDB emptied
// even with unlimitedStorage. So a second copy of what matters (your own sessions, restore points, the newest 3
// snapshots) lives in storage.local, a separate store. If the session database comes back with none of them, they are
// put back by themselves and the popup says so for 7 days.
import { backupSet, parseBackup, toBackup } from "./backup";
import type { Session } from "./model";

type Store = { get(k: string | string[]): Promise<Record<string, unknown>>; set(o: Record<string, unknown>): Promise<void> };
export interface SpareDeps { store: Store; list: () => Promise<Session[]>; trash: () => Promise<Pick<Session, "id">[]>; restoreAll: (s: Session[]) => Promise<unknown>; now?: () => number }
const own = (s: Pick<Session, "kind">) => s.kind !== "auto";
export const HEALED_DAYS = 7;

/** Heal first, then refresh the spare copy. Returns how many sessions came back (0 almost always). */
export async function syncSpare(d: SpareDeps): Promise<number> {
  const now = (d.now ?? Date.now)();
  const live = await d.list();
  let healed = 0;
  const { spare } = await d.store.get("spare");
  if (typeof spare === "string") {
    let saved: Session[] = [];
    try { saved = parseBackup(spare).sessions; } catch { /* a damaged spare copy is simply replaced below */ }
    const mine = saved.filter(own), there = new Set([...live.map((s) => s.id), ...(await d.trash()).map((s) => s.id)]);
    // Only when NONE of your own sessions is left (in the list or in Recently deleted): that is lost storage, not a delete.
    if (mine.length && !mine.some((s) => there.has(s.id))) {
      await d.restoreAll(saved);
      healed = saved.length;
      await d.store.set({ healed: { at: now, count: mine.length } });
    }
  }
  const keep = backupSet(healed ? await d.list() : live, 3);
  await d.store.set({ spare: JSON.stringify(toBackup(keep, now)), spareAt: now });
  return healed;
}

/** What the popup shows: how many of your sessions came back, for 7 days after it happened. */
export function healedNote(v: unknown, now = Date.now()): number | null {
  const h = v as { at?: unknown; count?: unknown } | null;
  if (!h || typeof h.at !== "number" || typeof h.count !== "number" || h.count < 1) return null;
  return now - h.at <= HEALED_DAYS * 864e5 ? h.count : null;
}
