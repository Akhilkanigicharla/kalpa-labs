// v2.8 restore points and the Someday card: the browser side (alarms, tab counts, storage, messages).
// The rules live in lib/points.ts and lib/someday.ts; entrypoints/background.ts only calls installPoints() and
// passes unknown messages to pointsMsg().
import { type Br, captureAll, stamp } from "./capture";
import type { Msg } from "./messages";
import { countTabs, newId, safeUrl, type Session } from "./model";
import { cfgFor, checkCfg, checkPoint, limitStep, type PointCfg, type PointCheck, type PointWhy, POINTS, pointLabel, pointsToDrop, samePoint, seal } from "./points";
import { nextAt } from "./schedule";
import { markDone, pickSomeday } from "./someday";
import { dropAutos, getSession, listSessions, putSession } from "./store";
import { bannerSession } from "./tools";

export interface PointDeps { br: Br; plan: () => Promise<"free" | "pro">; proEnded?: () => Promise<number>; boot?: () => Promise<number>; banner?: (at: number) => Promise<void> }   // boot: when this browser run started   // proEnded: lib/points.ts proEndedAt (points made before it stay)
const ALL_DAYS = [0, 1, 2, 3, 4, 5, 6];
let lock: Promise<unknown> = Promise.resolve();
const serial = <T>(f: () => Promise<T>): Promise<T> => { const r = lock.then(f, f); lock = r.catch(() => {}); return r; };

async function cfg(d: PointDeps): Promise<PointCfg> { return cfgFor((await d.br.storage.local.get("points")).points, await d.plan()); }

/** The only place restore points are deleted (after a new point, and when the person saves the settings): past the
 *  newest `keep`, never a starred one, never one made during a Pro period that is already over. */
async function dropExtraPoints(d: PointDeps, keep: number, justMade = "") {
  return dropAutos(pointsToDrop(await listSessions(), keep, (await d.proEnded?.()) ?? 0).filter((id) => id !== justMade));   // never the point just made
}

/** Seal, store, read back and check one restore point, then keep only the newest `keep`. Returns the stored copy,
 *  or null when there was nothing to keep (no web pages, or the same tabs as the newest point). */
async function keepPoint(d: PointDeps, s: Session, why: PointWhy): Promise<Session | null> {
  if (!s.windows.some((w) => w.tabs.some((t) => safeUrl(t.url)))) return null;
  const all = await listSessions();
  if (why !== "now" && samePoint(all, s)) return null;
  const sealed = await seal<Session>({ id: newId(), name: s.name, createdAt: s.createdAt, kind: "auto", windows: s.windows, point: why });   // a clean copy: no star, note or edit time
  await putSession(sealed);
  const back = await getSession(sealed.id);   // write, then read back: a point that can't be read is reported now, not on the bad day
  const check: PointCheck = back ? await checkPoint(back) : { id: sealed.id, state: "damaged", tabs: countTabs(sealed).tabs, reopen: 0 };
  await d.br.storage.local.set({ pointLast: { at: sealed.createdAt, id: sealed.id, why, state: check.state, tabs: check.tabs } });
  await dropExtraPoints(d, (await cfg(d)).keep, sealed.id);
  return back ?? null;
}

export function takePoint(d: PointDeps, why: PointWhy, note = ""): Promise<Session | null> {
  return serial(async () => {
    const s = await captureAll(d.br, "auto");
    return keepPoint(d, { ...s, name: `${pointLabel(why)}${note} · ${stamp(new Date(s.createdAt))}` }, why);
  });
}
/** On browser start: the newest automatic snapshot taken before this start is the state the browser was in when it
 *  closed or crashed. It is copied as a restore point, so the 5-minute snapshots that follow can't push it out. */
export function startPoint(d: PointDeps, bootAt = Date.now()): Promise<Session | null> {
  return serial(async () => {
    if (!(await cfg(d)).start) return null;
    const before = bannerSession((await listSessions()).filter((s) => s.kind === "auto" && !s.point), bootAt);
    if (!before) return null;
    return keepPoint(d, { ...before, name: `${pointLabel("start")} · ${stamp(new Date(before.createdAt))}`, createdAt: Date.now() }, "start");
  });
}

/** v2.8.1 (fourth check): what a browser start owes (the restart banner, then the start point) is noted as due in
 *  storage.session, which lasts while the browser runs, and cleared only once both are done. A worker stopped half-way
 *  (a busy computer right after a crash) finishes it on its next wake. Called with `boot` from onStartup, and without it
 *  at every worker start to pick up what is still due. */
export async function startDue(d: PointDeps, boot?: number): Promise<void> {
  const ss = d.br.storage.session;
  const due = boot ?? (await ss.get("startDue").catch(() => ({}) as Record<string, unknown>)).startDue;
  if (typeof due !== "number" || !Number.isFinite(due)) return;
  if (boot !== undefined) await ss.set({ startDue: boot });
  await d.banner?.(due); await startPoint(d, due);
  await ss.remove("startDue");
}

export async function armDaily(d: PointDeps, now = Date.now()) {
  const c = await cfg(d);
  const at = c.daily && (await d.plan()) === "pro" ? nextAt(ALL_DAYS, c.daily, now) : null;
  if (at === null) await d.br.alarms.clear("point-daily"); else await d.br.alarms.create("point-daily", { when: at });
}

let countT: ReturnType<typeof setTimeout> | undefined;
/** Checks the open tab count a moment after tabs open; one restore point when it passes the limit. */
export async function checkLimit(d: PointDeps) {
  const c = await cfg(d); if (c.limit === null) return null;
  const count = (await d.br.tabs.query({ windowType: "normal" })).filter((t) => !t.incognito).length;
  const { pointArmed } = await d.br.storage.local.get("pointArmed");
  const step = limitStep(pointArmed !== false, count, c.limit);
  await d.br.storage.local.set({ pointArmed: step.armed });
  return step.fire ? takePoint(d, "limit", ` (${count} tabs)`) : null;
}

export async function checkAllPoints(d: PointDeps) {
  const pts = (await listSessions()).filter((s) => s.point);
  const checks: PointCheck[] = []; for (const s of pts) checks.push(await checkPoint(s));
  const r = { at: Date.now(), total: checks.length, good: checks.filter((c) => c.state === "ok" || c.state === "edited").length, damaged: checks.filter((c) => c.state === "damaged").map((c) => c.id) };
  await d.br.storage.local.set({ pointCheck: r });
  return r;
}

const SOMEDAY_MSGS = new Set(["someday-get", "someday-done"]);
/** Messages for this feature; null when the message is someone else's. */
export async function pointsMsg(d: PointDeps, msg: Msg): Promise<Record<string, unknown> | null> {
  const br = d.br;
  switch (msg.type) {
    case "points-status": {
      const plan = await d.plan(); const all = await listSessions();
      const rows = all.filter((s) => s.point).map((s) => ({ id: s.id, name: s.name, createdAt: s.createdAt, why: s.point, starred: !!s.starred, ...countTabs(s) }));
      const st = await br.storage.local.get(["pointLast", "pointCheck"]);
      return { ok: true, plan, cfg: await cfg(d), max: plan === "pro" ? POINTS.pro : POINTS.free, points: rows, last: st.pointLast ?? null, check: st.pointCheck ?? null };
    }
    case "points-set": {
      let input: unknown; try { input = JSON.parse(msg.text ?? "{}"); } catch { return { ok: false, error: "Something went wrong. Try again." }; }
      const c = checkCfg(input, await d.plan()); if (typeof c === "string") return { ok: false, error: c };
      await br.storage.local.set({ points: c, pointArmed: true }); await armDaily(d);
      await dropExtraPoints(d, c.keep);
      return { ok: true, cfg: c };
    }
    case "points-now": { const s = await takePoint(d, "now"); return s ? { ok: true, id: s.id, tabs: countTabs(s).tabs } : { ok: false, error: "There are no web pages open to keep." }; }
    case "points-check": return { ok: true, ...(await checkAllPoints(d)) };
    default: return SOMEDAY_MSGS.has(msg.type) ? somedayMsg(d, msg) : null;
  }
}

async function somedayMsg(d: PointDeps, msg: Msg): Promise<Record<string, unknown>> {
  const { somedayDone } = await d.br.storage.local.get("somedayDone");
  if (msg.type === "someday-done") {
    if (!msg.url || !safeUrl(msg.url)) return { ok: false, error: "That page can't be marked." };
    await d.br.storage.local.set({ somedayDone: markDone(somedayDone, msg.url) }); return { ok: true };
  }
  const open = (await d.br.tabs.query({})).map((t) => t.url ?? "").filter(Boolean);
  return { ok: true, item: pickSomeday(await listSessions(), Array.isArray(somedayDone) ? somedayDone : [], open) };
}

/** Called once from the background's top level (listeners must be added before the worker's first event finishes). */
export function installPoints(d: PointDeps) {
  const br = d.br;
  br.runtime.onStartup.addListener(() => { void (d.boot?.() ?? Promise.resolve(Date.now())).then((b) => startDue(d, b)).catch(() => { /* retried */ }); void armDaily(d).catch(() => { /* retried */ }); });
  void startDue(d).catch(() => { /* still due: tried again on the next wake */ });   // v2.8.1: a start left half-done   // v2.8.1: the tabs from before this run, even if a snapshot ran first
  br.runtime.onInstalled.addListener(() => { void armDaily(d).catch(() => {}); });
  br.alarms.onAlarm.addListener((a) => { if (a.name === "point-daily") void takePoint(d, "daily").catch(() => {}).finally(() => void armDaily(d, Date.now() + 60_000).catch(() => {})); });
  br.tabs.onCreated.addListener(() => { clearTimeout(countT); countT = setTimeout(() => void checkLimit(d).catch(() => {}), 2000); });
}
