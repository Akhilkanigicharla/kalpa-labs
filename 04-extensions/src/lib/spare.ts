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
const GONE_DAYS = 30;

/** Heal first, then refresh the spare copy. Returns how many sessions came back (0 almost always).
 *  v2.8.1 (second check, 31 Dec 2026): it also heals when only automatic copies were kept (nothing of the spare copy is
 *  left anywhere), and when some of your own sessions vanished without passing through Recently deleted (a partial
 *  loss). What you delete yourself is remembered for 30 days ("spareGone"), so it never comes back. */
export async function syncSpare(d: SpareDeps): Promise<number> {
  const now = (d.now ?? Date.now)();
  const live = await d.list(), trash = await d.trash();
  const st = await d.store.get(["spare", "spareGone"]);
  const gone: Record<string, number> = {};
  for (const [id, at] of Object.entries(st.spareGone && typeof st.spareGone === "object" ? (st.spareGone as Record<string, unknown>) : {}))
    if (typeof at === "number" && now - at < GONE_DAYS * 864e5) gone[id] = at;
  for (const s of trash) gone[s.id] ??= now;   // seen in Recently deleted: the person deleted it
  for (const s of live) delete gone[s.id];       // v2.8.1: an Undo brought it back, so it is protected again
  let healed = 0;
  if (typeof st.spare === "string") {
    let saved: Session[] = [];
    try { saved = parseBackup(st.spare).sessions; } catch { /* a damaged spare copy is simply replaced below */ }
    const there = new Set([...live.map((s) => s.id), ...trash.map((s) => s.id)]);
    const missing = saved.filter((s) => !there.has(s.id) && !(s.id in gone));
    // Lost storage, not a delete: nothing of the spare copy is left anywhere, or own sessions vanished without a delete.
    const back = saved.length && !saved.some((s) => there.has(s.id)) ? missing : missing.filter(own);
    if (back.length) {
      await d.restoreAll(back);
      healed = back.length;
      await d.store.set({ healed: { at: now, count: back.filter(own).length || back.length } });
    }
  }
  const keep = backupSet(healed ? await d.list() : live, 3);
  await d.store.set({ spare: JSON.stringify(toBackup(keep, now)), spareAt: now, spareGone: gone });
  return healed;
}

/** What the popup shows: how many of your sessions came back, for 7 days after it happened. */
export function healedNote(v: unknown, now = Date.now()): number | null {
  const h = v as { at?: unknown; count?: unknown } | null;
  if (!h || typeof h.at !== "number" || typeof h.count !== "number" || h.count < 1) return null;
  return now - h.at <= HEALED_DAYS * 864e5 ? h.count : null;
}
