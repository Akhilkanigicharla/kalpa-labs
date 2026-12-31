// v2.8 restore points, integrity seal, test restore, the Someday card (research/tab-lifeboat-pro-research-2026-12-23.md)
import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import { backupSet, parseBackup, toBackup } from "../lib/backup";
import type { Br } from "../lib/capture";
import type { Session } from "../lib/model";
import type { Msg } from "../lib/messages";
import { canonical, cfgFor, checkCfg, checkPoint, damagedCount, defaultCfg, limitStep, POINTS, proEndedAt, pointsToDrop, samePoint, seal } from "../lib/points";
import { checkAllPoints, checkLimit, pointsMsg, startPoint, takePoint } from "../lib/points-bg";
import { markDone, pickSomeday, SOMEDAY } from "../lib/someday";
import { _clearForTests, listSessions, pruneAuto, putSession } from "../lib/store";

const D = 864e5;
const sess = (id: string, urls: string[], extra: Partial<Session> = {}): Session => ({
  id, name: id, createdAt: Date.now(), kind: "auto", windows: [{ tabs: urls.map((url, i) => ({ url, title: `T${i} ${url}` })), groups: [] }], ...extra,
});

describe("restore point settings", () => {
  it("defaults: Free = start + tab limit, keep 3; Pro adds a daily point at noon and keeps 14", () => {
    expect(defaultCfg("free")).toEqual({ start: true, daily: null, limit: 60, keep: 3 });
    expect(defaultCfg("pro")).toEqual({ start: true, daily: "12:00", limit: 60, keep: 14 });
  });
  it("checks every field and caps keep by plan", () => {
    expect(checkCfg({ daily: "25:00" }, "pro")).toMatch(/time/);
    expect(checkCfg({ daily: "09:30" }, "free")).toBe("pro");   // daily points are Pro
    expect(checkCfg({ limit: 5 }, "free")).toMatch(/10 to 2000/);
    expect(checkCfg({ limit: "abc" }, "free")).toMatch(/tab limit/);
    expect(checkCfg({ keep: 0 }, "free")).toMatch(/at least 1/);
    expect(checkCfg({ keep: 99, daily: "07:00", limit: 100 }, "pro")).toEqual({ start: true, daily: "07:00", limit: 100, keep: POINTS.pro });
    expect(checkCfg({ keep: 99, limit: null, start: false }, "free")).toEqual({ start: false, daily: null, limit: null, keep: POINTS.free });
    expect(checkCfg([], "free")).toMatch(/went wrong/);
    expect(checkCfg({ __proto__: { daily: "08:00" } }, "free")).toEqual(defaultCfg("free"));   // prototype fields are not read as settings
  });
  it("a lapsed Pro plan keeps working as Free: daily goes off, keep drops to 3, nothing else changes", () => {
    expect(cfgFor({ start: true, daily: "07:00", limit: 80, keep: 30 }, "free")).toEqual({ start: true, daily: null, limit: 80, keep: 3 });
    expect(cfgFor("garbage", "free")).toEqual(defaultCfg("free"));
  });
});

describe("tab limit", () => {
  it("fires once when the count passes the limit, and re-arms below 90%", () => {
    let armed = true; const fired: number[] = [];
    for (const n of [50, 59, 60, 70, 80, 58, 55, 54, 53, 61]) { const r = limitStep(armed, n, 60); armed = r.armed; if (r.fire) fired.push(n); }
    expect(fired).toEqual([60, 61]);
    expect(limitStep(true, 500, null)).toEqual({ fire: false, armed: true });   // limit off
  });
});

describe("seal, integrity check and test restore", () => {
  it("a sealed copy checks ok; a changed tab is damaged; a hand edit is 'edited', not damaged", async () => {
    const s = await seal(sess("a", ["https://a.test/1", "https://a.test/2"]));
    expect(s.sum).toMatch(/^[0-9a-f]{64}$/);
    expect(await checkPoint(s)).toEqual({ id: "a", state: "ok", tabs: 2, reopen: 2 });
    const bad = { ...s, windows: [{ ...s.windows[0]!, tabs: [s.windows[0]!.tabs[0]!] }] };
    expect((await checkPoint(bad)).state).toBe("damaged");
    expect((await checkPoint({ ...bad, updatedAt: s.createdAt + 1000 })).state).toBe("edited");
    expect((await checkPoint(sess("u", ["https://u.test"]))).state).toBe("unsealed");
  });
  it("renaming does not break the seal (the name isn't covered); a copy with nothing that reopens is damaged", async () => {
    const s = await seal(sess("b", ["https://b.test"]));
    expect((await checkPoint({ ...s, name: "Renamed 🚀 తెలుగు" })).state).toBe("ok");
    const only = await seal(sess("c", ["chrome://settings", "file:///etc/passwd"]));
    expect(await checkPoint(only)).toMatchObject({ state: "damaged", tabs: 2, reopen: 0 });
  });
  it("the seal survives a backup file round trip, and a changed file is caught", async () => {
    const s = await seal(sess("d", ["https://d.test/ü?q=1#x", "https://d.test/2"], { point: "daily" }));
    const back = parseBackup(JSON.stringify(toBackup([s]))).sessions[0]!;
    expect([back.point, back.sum]).toEqual(["daily", s.sum]);
    expect(await damagedCount([back])).toBe(0);
    const text = JSON.stringify(toBackup([s])).replace("https://d.test/2", "https://evil.test/2");
    expect(await damagedCount(parseBackup(text).sessions)).toBe(1);
    expect(parseBackup(JSON.stringify(toBackup([{ ...s, sum: "not-a-hash", point: "bogus" as never }]))).sessions[0]).not.toHaveProperty("sum");
  });
  it("canonical covers address, title, pin, group, in order", () => {
    const a = sess("e", ["https://x.test", "https://y.test"]); const b = sess("e", ["https://y.test", "https://x.test"]);
    expect(canonical(a)).not.toBe(canonical(b));
  });
});

describe("keeping restore points apart from 5-minute snapshots", () => {
  beforeEach(async () => { await _clearForTests(); });
  it("pointsToDrop keeps the newest N unstarred points only", () => {
    const now = Date.now();
    const list = [0, 1, 2, 3, 4].map((i) => ({ id: `p${i}`, createdAt: now - i * 1000, kind: "auto" as const, point: "limit" as const, starred: i === 4 }));
    expect(pointsToDrop([...list, { id: "snap", createdAt: now, kind: "auto" as const }], 2)).toEqual(["p2", "p3"]);
  });
  it("after the Pro trial ends, restore points made during it are kept; only newer ones count toward Free's 3", () => {
    const now = Date.now(), ended = now - 10 * D;   // the trial ended 10 days ago
    const during = Array.from({ length: 14 }, (_, i) => ({ id: `t${i}`, createdAt: ended - (i + 1) * D, kind: "auto" as const, point: "daily" as const }));
    const after = Array.from({ length: 5 }, (_, i) => ({ id: `a${i}`, createdAt: now - i * 1000, kind: "auto" as const, point: "start" as const }));
    const drop = pointsToDrop([...during, ...after], 3, ended);
    expect(drop).toEqual(["a3", "a4"]);   // none of the 14 trial points; the 3 newest after it stay
    expect(pointsToDrop([...during, ...after], 3)).toHaveLength(16);   // without the trial end (Pro on) the plain keep rule applies
  });
  it("proEndedAt: only a Pro period that is already over counts (trial, or a paid plan with its grace days)", () => {
    const now = Date.now();
    expect(proEndedAt(null, null, now)).toBe(0);                       // never had Pro
    expect(proEndedAt(now + D, null, now)).toBe(0);                    // trial still running
    expect(proEndedAt(now - D, null, now)).toBe(now - D);              // trial over
    expect(proEndedAt(now - 20 * D, now + 30 * D, now)).toBe(now - 20 * D);   // paid Pro on now: the trial's end still protects
    expect(proEndedAt(now - 20 * D, now - 2 * D, now)).toBe(now - 2 * D);     // paid plan lapsed too: its end counts
    expect(proEndedAt(Number.NaN, Infinity, now)).toBe(0);             // junk from storage counts for nothing
  });
  it("free pruning (newest 3 snapshots) never deletes a restore point", async () => {
    const now = Date.now();
    for (let i = 0; i < 6; i++) await putSession(sess(`s${i}`, [`https://s${i}.test`], { createdAt: now - i * 60_000 }));
    await putSession(sess("pt", ["https://pt.test"], { createdAt: now - 10 * D, point: "start" }));
    await pruneAuto("free", now);
    expect((await listSessions()).map((s) => s.id).sort()).toEqual(["pt", "s0", "s1", "s2"]);
  });
  it("the daily backup file always carries restore points", () => {
    const now = Date.now();
    const list = [sess("a1", ["https://a.test"], { createdAt: now }), sess("a2", ["https://a.test"], { createdAt: now - 1 }), sess("p", ["https://p.test"], { createdAt: now - 9 * D, point: "daily" })];
    expect(backupSet(list, 1).map((s) => s.id)).toEqual(["a1", "p"]);
  });
  it("samePoint: identical tabs to the newest point are not stored twice", () => {
    const p = sess("p", ["https://a.test"], { point: "limit" });
    expect(samePoint([p], sess("x", ["https://a.test"]))).toBe(true);
    expect(samePoint([p], sess("x", ["https://b.test"]))).toBe(false);
  });
});

function fakeBr(tabs: string[], store: Record<string, unknown> = {}) {
  const alarms: Record<string, unknown> = {};
  const br = {
    windows: { getAll: async () => [{ id: 1, incognito: false, focused: true, tabs: tabs.map((url, i) => ({ id: i, url, title: url, pinned: false, groupId: -1 })) }] },
    tabs: { query: async () => tabs.map((url, i) => ({ id: i, url, incognito: false })) },
    tabGroups: { get: async () => null },
    storage: { local: {
      get: async (k: string | string[]) => Object.fromEntries((Array.isArray(k) ? k : [k]).filter((x) => x in store).map((x) => [x, store[x]])),
      set: async (o: Record<string, unknown>) => { Object.assign(store, o); },
    } },
    alarms: { create: async (n: string, o: unknown) => { alarms[n] = o; }, clear: async (n: string) => { delete alarms[n]; return true; } },
  };
  return { br: br as unknown as Br, store, alarms, tabs };
}

describe("restore points in the browser (fake browser + real IndexedDB)", () => {
  beforeEach(async () => { await _clearForTests(); });
  it("takePoint seals, stores, reads back and records the check; an identical second point is skipped", async () => {
    const f = fakeBr(["https://a.test", "https://b.test", "chrome://newtab"]);
    const d = { br: f.br, plan: async () => "free" as const };
    const s = await takePoint(d, "daily");
    expect(s?.point).toBe("daily"); expect(s?.sum).toMatch(/^[0-9a-f]{64}$/);
    expect(f.store.pointLast).toMatchObject({ why: "daily", state: "ok", tabs: 3 });
    expect(await takePoint(d, "limit")).toBeNull();
    expect((await takePoint(d, "now"))?.point).toBe("now");   // "Keep a restore point now" always keeps one
  });
  it("the trial ending deletes no restore point made during it: a new point after it trims only newer ones", async () => {
    const now = Date.now(), ended = now - 2 * D;
    for (let i = 0; i < 10; i++) await putSession(sess(`trial${i}`, [`https://trial${i}.test`], { createdAt: ended - (i + 1) * 3_600_000, point: "daily" }));
    const f = fakeBr([]); const d = { br: f.br, plan: async () => "free" as const, proEnded: async () => ended };
    for (let i = 0; i < 5; i++) { f.tabs.splice(0, f.tabs.length, `https://after${i}.test`); await takePoint(d, "now"); await new Promise((r) => setTimeout(r, 2)); }
    const pts = (await listSessions()).filter((s) => s.point);
    expect(pts.filter((s) => s.id.startsWith("trial"))).toHaveLength(10);   // every trial point is still there
    expect(pts.filter((s) => !s.id.startsWith("trial"))).toHaveLength(3);   // Free keeps the newest 3 made after the trial
  });
  it("saving the restore point settings after the trial ended deletes no trial point (second delete path)", async () => {
    const now = Date.now(), ended = now - 2 * D;
    for (let i = 0; i < 10; i++) await putSession(sess(`trial${i}`, [`https://trial${i}.test`], { createdAt: ended - (i + 1) * 3_600_000, point: "daily" }));
    const f = fakeBr([]); const d = { br: f.br, plan: async () => "free" as const, proEnded: async () => ended };
    expect(await pointsMsg(d, { type: "points-set", text: JSON.stringify({ keep: 3, limit: 60 }) } as Msg)).toMatchObject({ ok: true });
    expect((await listSessions()).filter((s) => s.point)).toHaveLength(10);   // all 10 still there after Save
  });
  it("Pro starting again (a paid plan after the trial) deletes no point from the earlier trial", async () => {
    const now = Date.now(), trialEnd = now - 5 * D;
    for (let i = 0; i < 12; i++) await putSession(sess(`trial${i}`, [`https://trial${i}.test`], { createdAt: trialEnd - (i + 1) * 3_600_000, point: "daily" }));
    const f = fakeBr([], { points: { keep: 3 } }); const d = { br: f.br, plan: async () => "pro" as const, proEnded: async () => trialEnd };
    for (let i = 0; i < 5; i++) { f.tabs.splice(0, f.tabs.length, `https://paid${i}.test`); await takePoint(d, "now"); await new Promise((r) => setTimeout(r, 2)); }
    const pts = (await listSessions()).filter((s) => s.point);
    expect(pts.filter((s) => s.id.startsWith("trial"))).toHaveLength(12);   // the earlier trial's points all stay
    expect(pts.filter((s) => !s.id.startsWith("trial"))).toHaveLength(3);    // the paid period rolls over under its own keep
  });
  it("only the newest `keep` points stay; nothing is kept when no web page is open", async () => {
    const f = fakeBr([]); const d = { br: f.br, plan: async () => "free" as const };
    expect(await takePoint(d, "now")).toBeNull();
    for (let i = 0; i < 5; i++) { f.tabs.splice(0, f.tabs.length, `https://t${i}.test`); await takePoint(d, "now"); await new Promise((r) => setTimeout(r, 2)); }
    const pts = (await listSessions()).filter((s) => s.point);
    expect(pts.length).toBe(3);
    expect(pts.map((p) => p.windows[0]!.tabs[0]!.url)).toEqual(["https://t4.test", "https://t3.test", "https://t2.test"]);
  });
  it("startPoint copies the last snapshot from before the browser started", async () => {
    const f = fakeBr(["https://now.test"]); const d = { br: f.br, plan: async () => "free" as const };
    const boot = Date.now();
    await putSession(sess("before", ["https://before.test/1", "https://before.test/2"], { createdAt: boot - 60_000 }));
    await putSession(sess("after", ["https://after.test"], { createdAt: boot + 60_000 }));
    const p = await startPoint(d, boot);
    expect(p?.point).toBe("start"); expect(p?.windows[0]?.tabs.map((t) => t.url)).toEqual(["https://before.test/1", "https://before.test/2"]);
    expect(p?.name).toMatch(/^Before the browser closed · /);
    f.store.points = { start: false };
    expect(await startPoint(d, boot)).toBeNull();   // turned off
  });
  it("checkLimit keeps one point when the tab count passes the limit", async () => {
    const f = fakeBr(Array.from({ length: 12 }, (_, i) => `https://x.test/${i}`), { points: { limit: 10 } });
    const d = { br: f.br, plan: async () => "free" as const };
    expect((await checkLimit(d))?.name).toMatch(/Tab limit passed \(12 tabs\)/);
    expect(await checkLimit(d)).toBeNull();   // already fired, waits to re-arm
  });
  it("messages: status, settings (Pro-only daily), check all, someday", async () => {
    const f = fakeBr(["https://a.test"]); const free = { br: f.br, plan: async () => "free" as const }; const pro = { br: f.br, plan: async () => "pro" as const };
    expect(await pointsMsg(free, { type: "points-set", text: JSON.stringify({ daily: "08:00" }) })).toEqual({ ok: false, error: "pro" });
    expect(await pointsMsg(pro, { type: "points-set", text: JSON.stringify({ daily: "08:00", limit: 40, keep: 5 }) })).toMatchObject({ ok: true, cfg: { daily: "08:00", keep: 5 } });
    expect(f.alarms["point-daily"]).toBeTruthy();
    await pointsMsg(free, { type: "points-set", text: "{}" }); expect(f.alarms["point-daily"]).toBeUndefined();
    expect(await pointsMsg(free, { type: "points-set", text: "{bad" })).toMatchObject({ ok: false });
    await pointsMsg(free, { type: "points-now" });
    expect(await pointsMsg(free, { type: "points-status" })).toMatchObject({ ok: true, plan: "free", max: 3, points: [{ why: "now", tabs: 1 }] });
    expect(await checkAllPoints(free)).toMatchObject({ total: 1, good: 1, damaged: [] });
    expect(await pointsMsg(free, { type: "list" })).toBeNull();   // someone else's message
    expect(await pointsMsg(free, { type: "someday-done", url: "javascript:alert(1)" })).toMatchObject({ ok: false });
    expect(await pointsMsg(free, { type: "someday-get" })).toEqual({ ok: true, item: null });
  });
});

describe("Someday card", () => {
  const now = Date.UTC(2026, 11, 23, 10);
  const old = (id: string, urls: string[], kind: Session["kind"] = "manual") => sess(id, urls, { kind, createdAt: now - 30 * D });
  it("picks a tab from an old saved or imported session; not snapshots, not recent, not open, not done", () => {
    const list = [old("auto", ["https://auto.test"], "auto"), sess("new", ["https://new.test"], { kind: "manual", createdAt: now - D }), old("m", ["https://m.test/a", "https://open.test", "chrome://x"]), old("i", ["https://done.test/"], "import")];
    const got = new Set<string>();
    for (let day = 0; day < 10; day++) { const p = pickSomeday(list, ["https://done.test"], ["https://open.test/"], now + day * D); if (p) got.add(p.url); }
    expect([...got]).toEqual(["https://m.test/a"]);
    expect(pickSomeday(list, ["https://m.test/a", "https://done.test"], ["https://open.test"], now)).toBeNull();
  });
  it("stays the same all day and changes between days", () => {
    const list = [old("m", Array.from({ length: 40 }, (_, i) => `https://s.test/${i}`))];
    expect(pickSomeday(list, [], [], now)?.url).toBe(pickSomeday(list, [], [], now + 3600_000)?.url);
    const days = new Set(Array.from({ length: 10 }, (_, i) => pickSomeday(list, [], [], now + i * D)?.url));
    expect(days.size).toBeGreaterThan(1);
  });
  it("markDone keeps a capped, de-duplicated list and ignores junk", () => {
    expect(markDone(["https://a.test", 5, null], "https://a.test/")).toEqual(["https://a.test"]);
    const many = markDone(Array.from({ length: SOMEDAY.maxDone }, (_, i) => `https://x.test/${i}`), "https://new.test");
    expect(many.length).toBe(SOMEDAY.maxDone); expect(many.at(-1)).toBe("https://new.test");
  });
});
