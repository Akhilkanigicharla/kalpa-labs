// v2.8 restore points (research/tab-lifeboat-pro-research-2026-12-23.md). The 5-minute snapshots roll over fast; a
// restore point is a copy kept apart from them: when the browser starts (the tabs from before it closed or crashed),
// once a day at the person's time (Pro), and when the open tab count passes their limit. Each one is sealed with a
// SHA-256 of its tabs and can be test-restored, so "Check them all now" shows a damaged copy as damaged, never silently lost.
// Pure functions only; the browser side is lib/points-bg.ts.
import { parseBackup, toBackup } from "./backup";
import { countTabs, fingerprint, type Session } from "./model";
import { TIME_RE } from "./schedule";

export type PointWhy = NonNullable<Session["point"]>;
export interface PointCfg { start: boolean; daily: string | null; limit: number | null; keep: number }
/** Free keeps up to 3 restore points, Pro up to 30. Daily points are Pro (research: scheduled snapshots are the paid part). */
export const POINTS = { free: 3, pro: 30, minLimit: 10, maxLimit: 2000 } as const;
export const defaultCfg = (plan: "free" | "pro"): PointCfg => ({ start: true, daily: plan === "pro" ? "12:00" : null, limit: 60, keep: plan === "pro" ? 14 : 3 });

/** Settings from storage or the page, made safe for this plan. Returns an English reason when they can't be used. */
export function checkCfg(x: unknown, plan: "free" | "pro"): PointCfg | string {
  const d = defaultCfg(plan);
  if (x === undefined || x === null) return d;
  if (typeof x !== "object" || Array.isArray(x)) return "Something went wrong. Try again.";
  const raw = x as Record<string, unknown>;
  const o: Record<string, unknown> = Object.fromEntries(["start", "daily", "limit", "keep"].filter((k) => Object.hasOwn(raw, k)).map((k) => [k, raw[k]]));   // own fields only
  const daily = o.daily === undefined ? d.daily : o.daily === null || o.daily === "" ? null : typeof o.daily === "string" && TIME_RE.test(o.daily) ? o.daily : undefined;
  if (daily === undefined) return "Pick a time for the daily restore point, or turn it off.";
  if (daily && plan !== "pro") return "pro";
  const limit = o.limit === undefined ? d.limit : o.limit === null || o.limit === "" ? null : Number(o.limit);
  if (limit !== null && (!Number.isInteger(limit) || limit < POINTS.minLimit || limit > POINTS.maxLimit)) return `Pick a tab limit from ${POINTS.minLimit} to ${POINTS.maxLimit}, or turn it off.`;
  const max = plan === "pro" ? POINTS.pro : POINTS.free;
  const keep = Number(o.keep ?? d.keep);
  if (!Number.isInteger(keep) || keep < 1) return "Keep at least 1 restore point.";
  return { start: o.start !== false, daily, limit, keep: Math.min(keep, max) };
}

/** Stored settings after a plan change: a lapsed Pro keeps working as Free (daily off, keep cut to 3), nothing is deleted
 *  until the next restore point is taken. */
export const cfgFor = (x: unknown, plan: "free" | "pro"): PointCfg => {
  const c = checkCfg(x, plan);
  if (typeof c !== "string") return c;
  const o = (x && typeof x === "object" ? x : {}) as Record<string, unknown>;
  const again = checkCfg({ ...o, daily: null }, plan);
  return typeof again === "string" ? defaultCfg(plan) : again;
};

const LABEL: Record<PointWhy, string> = { start: "Before the browser closed", daily: "Daily restore point", limit: "Tab limit passed", now: "Restore point" };
export const pointLabel = (why: PointWhy) => LABEL[why];

/** Upward crossing of the tab limit fires once; it re-arms after the count drops below 90% of the limit. */
export function limitStep(armed: boolean, count: number, limit: number | null): { fire: boolean; armed: boolean } {
  if (limit === null) return { fire: false, armed: true };
  if (armed && count >= limit) return { fire: true, armed: false };
  if (!armed && count < Math.floor(limit * 0.9)) return { fire: false, armed: true };
  return { fire: false, armed };
}

/** The restore points to delete: unstarred ones past the newest `keep`. Starred ones became the person's own.
 *  `proEnded` (proEndedAt below): points made during a Pro period that is already over (the trial, or a paid plan
 *  with its grace days) are kept and don't count toward `keep`, whatever the plan is now. So the trial ending
 *  deletes nothing (the Pro card promises it; 25 Dec 2026 review), and neither does Pro starting again later. */
export function pointsToDrop(sessions: Pick<Session, "id" | "createdAt" | "kind" | "point" | "starred" | "kept">[], keep: number, proEnded = 0, now = Date.now()): string[] {
  // v2.8.1: a point dated in the future (the clock was ahead, then put right) is left alone and doesn't count, so it can't push out the new ones
  return sessions.filter((s) => s.kind === "auto" && s.point && !s.starred && !s.kept && !(proEnded && s.createdAt <= proEnded) && s.createdAt <= now + FUTURE_SLACK).sort((a, b) => b.createdAt - a.createdAt).slice(Math.max(0, keep)).map((s) => s.id);
}
/** A copy more than this far in the future was made while the clock was wrong: it is never counted or deleted by count. */
export const FUTURE_SLACK = 60_000;

/** When the last Pro period that is already over ended: the trial's end, or a paid plan's end with its grace days.
 *  0 when none has ended yet (a trial or plan still running doesn't count: its points roll over under `keep`). */
export function proEndedAt(trialEnds: number | null, paidGraceUntil: number | null, now: number): number {
  return Math.max(0, ...[trialEnds, paidGraceUntil].filter((t): t is number => typeof t === "number" && Number.isFinite(t) && t <= now));
}
/** True when the newest restore point already holds exactly these tabs (a second copy would add nothing). */
export function samePoint(sessions: Session[], s: Pick<Session, "windows">): boolean {
  const newest = sessions.filter((x) => x.point).sort((a, b) => b.createdAt - a.createdAt)[0];
  return !!newest && fingerprint(newest) === fingerprint(s);
}

/** What the seal covers: every tab's address, title, pin and group, every group, in order. Not the name or note,
 *  which the person may change. */
export const canonical = (s: Pick<Session, "windows">) => JSON.stringify(s.windows.map((w) => [
  w.tabs.map((t) => [t.url, t.title, !!t.pinned, t.groupKey ?? null]), (w.groups ?? []).map((g) => [g.key, g.title, g.color, !!g.collapsed])]));

export async function sha256hex(text: string): Promise<string> {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
export async function seal<T extends Session>(s: T): Promise<T> { return { ...s, sum: await sha256hex(canonical(s)) }; }

export type PointState = "ok" | "edited" | "damaged" | "unsealed";
export interface PointCheck { id: string; state: PointState; tabs: number; reopen: number }
/** Integrity check + test restore of one saved copy. The seal must match (unless the person edited it since), and the
 *  copy must come back through the backup format, which is the same path a real restore and a backup file take. */
export async function checkPoint(s: Session): Promise<PointCheck> {
  const tabs = countTabs(s).tabs;
  let reopen = 0;
  try { const back = parseBackup(JSON.stringify(toBackup([s]))).sessions[0]; reopen = back ? countTabs(back).tabs : 0; } catch { reopen = 0; }
  const edited = typeof s.updatedAt === "number" && s.updatedAt > s.createdAt;
  let state: PointState = !s.sum ? "unsealed" : edited ? "edited" : (await sha256hex(canonical(s))) === s.sum ? "ok" : "damaged";
  if (tabs > 0 && reopen === 0) state = "damaged";   // nothing in it would reopen: as good as lost, so say so
  return { id: s.id, state, tabs, reopen };
}
/** How many sessions in a backup file don't match their own seal (changed or damaged since they were saved). */
export async function damagedCount(sessions: Session[]): Promise<number> {
  let n = 0;
  for (const s of sessions) if (s.sum && !(typeof s.updatedAt === "number" && s.updatedAt > s.createdAt) && (await sha256hex(canonical(s))) !== s.sum) n++;
  return n;
}
