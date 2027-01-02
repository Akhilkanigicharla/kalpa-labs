// v2.8.1 (second check, 31 Dec 2026): when the last Pro period that is over ended, so copies made during it (5-minute
// snapshots and restore points) are never deleted because Pro ended. The Pro card promises "If Pro ends, nothing you
// saved is deleted". A paid plan can end with no date left to read: a plan from our own checkout has no grace date, and
// a refund or "Remove the key" removes the record. So while paid Pro is on, the time is noted here (at most once a
// minute), and the moment it is seen off, that time becomes the end.
import { proEndedAt } from "./points";

type Store = { get(k: string | string[]): Promise<Record<string, unknown>>; set(o: Record<string, unknown>): Promise<void> };
const n = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : 0);

/** Call with whether paid Pro is on now. Returns when the last paid Pro period that is over ended (0 if none).
 *  v2.8.1 (third check): a refund or a revoked key seen before any run noted Pro as on (straight after the update) still
 *  counts: the refunded app record says when it was checked, and a revoked key leaves licenceRevokedAt.
 *  v2.8.1 (fourth check): the refund's date is noted ONCE (refundAt). The app record is checked again every day, so
 *  using its newest check date kept moving the end of Pro forward, and history never shortened as it does on Free. */
export async function notePaid(store: Store, paidOn: boolean, now: number): Promise<number> {
  const st = await store.get(["paidOnAt", "paidEndedAt", "appPro", "licenceRevokedAt", "refundAt"]);
  const app = st.appPro as { ok?: unknown; checkedAt?: unknown } | undefined;
  let refund = paidOn ? 0 : n(st.refundAt);
  if (!paidOn && !refund && app?.ok === false && n(app.checkedAt)) { refund = n(app.checkedAt); await store.set({ refundAt: refund }); }
  const on = Math.max(n(st.paidOnAt), refund, n(st.licenceRevokedAt)), ended = n(st.paidEndedAt);
  if (paidOn) { if (now - n(st.paidOnAt) > 60_000 || n(st.paidOnAt) > now || n(st.refundAt)) await store.set({ paidOnAt: now, refundAt: 0 }); return ended; }
  if (on > ended) { await store.set({ paidEndedAt: on }); return on; }
  return ended;
}

/** v2.8.1 (third check): a Pro period that ends early by another route (a friend's invite moving an ended trial's date)
 *  is noted as ended, so copies made during it stay. */
export async function notePastEnd(store: Store, end: number | null, now: number): Promise<void> {
  if (end === null || end > now) return;
  const { paidEndedAt } = await store.get(["paidEndedAt"]); if (end > n(paidEndedAt)) await store.set({ paidEndedAt: end });
}

/** The end of the last Pro period that is over: the trial's end, a paid plan's end (its grace date, or its end date
 *  when it has none, as on our own checkout), or the time paid Pro was last seen on. 0 when none has ended. */
export function lastProEnd(trialEnds: number | null, paid: { graceUntil: number | null; endsAt: number | null } | null, paidSeen: number, now: number): number {
  return Math.max(proEndedAt(trialEnds, paidSeen, now), proEndedAt(null, paid?.graceUntil ?? paid?.endsAt ?? null, now));
}
