// v2.8.1 fourth check (31 Dec 2026). Each test failed before its fix; the worker-level checks are in
// tests/worker/third-check.mjs (L1 at five speeds, F1, R1).
import { describe, expect, it } from "vitest";
import { backupSet } from "../lib/backup";
import { closingCopy, type Live, noteTabClose, type Shrink } from "../lib/closed";
import type { SavedWindow, Session } from "../lib/model";
import { notePaid } from "../lib/pro-end";
import { syncSpare } from "../lib/spare";

const NOW = Date.UTC(2026, 11, 31, 6), DAY = 864e5;
const win = (n: number): SavedWindow => ({ tabs: Array.from({ length: n }, (_, i) => ({ url: `https://q${i}.test/`, title: `q${i}`, pinned: false })), groups: [] }) as unknown as SavedWindow;
const mem = () => { const m: Record<string, unknown> = {}; return { m, get: async (k: string | string[]) => Object.fromEntries((Array.isArray(k) ? k : [k]).filter((x) => x in m).map((x) => [x, m[x]])), set: async (o: Record<string, unknown>) => { Object.assign(m, o); } }; };

describe("closing a window's tabs one by one", () => {
  for (const pace of [200, 400, 1000, 1400, 3000]) it(`keeps all 10 when they go ${pace} ms apart and then the window`, () => {
    let live: Live = { 7: win(10) }; let sh: Shrink = {}; let t = NOW;
    for (let n = 9; n >= 1; n--) { sh = noteTabClose(sh, live, 7, t); live = { 7: win(n) }; t += pace; }   // the record follows each close
    expect(closingCopy(live, sh, 7, t)?.tabs.length).toBe(10);
  });
  it("tabs closed earlier, with a pause before the window, stay closed", () => {
    let live: Live = { 7: win(10) }; let sh: Shrink = {};
    sh = noteTabClose(sh, live, 7, NOW); live = { 7: win(9) }; sh = noteTabClose(sh, live, 7, NOW + 500); live = { 7: win(8) };
    expect(closingCopy(live, sh, 7, NOW + 60_000)?.tabs.length).toBe(8);
    sh = noteTabClose(sh, live, 7, NOW + 60_000); live = { 7: win(7) };   // a new run starts from the record just before it
    expect(closingCopy(live, sh, 7, NOW + 61_000)?.tabs.length).toBe(8);
  });
  it("without a run of closes, the window is saved as recorded", () => {
    expect(closingCopy({ 7: win(4) }, {}, 7, NOW)?.tabs.length).toBe(4);
  });
});

describe("a refund's date is noted once", () => {
  it("checks on later days don't move the end of Pro", async () => {
    const s = mem(); s.m.appPro = { ok: false, checkedAt: NOW };
    expect(await notePaid(s, false, NOW)).toBe(NOW);
    for (let i = 1; i <= 20; i++) { s.m.appPro = { ok: false, checkedAt: NOW + i * DAY }; expect(await notePaid(s, false, NOW + i * DAY)).toBe(NOW); }
  });
  it("buying again and a second refund notes the new date", async () => {
    const s = mem(); s.m.appPro = { ok: false, checkedAt: NOW }; await notePaid(s, false, NOW);
    s.m.appPro = { ok: true, checkedAt: NOW + DAY }; await notePaid(s, true, NOW + DAY);
    s.m.appPro = { ok: false, checkedAt: NOW + 30 * DAY }; expect(await notePaid(s, false, NOW + 30 * DAY)).toBe(NOW + 30 * DAY);
  });
});

describe("starred copies restored from a file", () => {
  const auto = (id: string, at: number, starred?: boolean) => ({ id, name: id, createdAt: at, kind: "auto", starred, windows: [win(2)] }) as Session;
  it("are in the backup set (daily file and spare copy)", () => {
    const set = backupSet([auto("new1", NOW), auto("new2", NOW - 1), auto("new3", NOW - 2), auto("oa1", NOW - 3 * DAY, true), auto("old", NOW - 4 * DAY)]);
    expect(set.map((s) => s.id).sort()).toEqual(["new1", "new2", "new3", "oa1"]);
  });
  it("come back when the database is emptied", async () => {
    let db: Session[] = [auto("new1", NOW), auto("oa1", NOW - 3 * DAY, true), auto("oa2", NOW - 4 * DAY, true)]; const store = mem();
    const d = { store, list: async () => db, trash: async () => [], restoreAll: async (s: Session[]) => { db.push(...s); }, now: () => NOW };
    await syncSpare(d); db = []; await syncSpare(d);
    expect(db.map((s) => s.id).sort()).toEqual(["new1", "oa1", "oa2"]);
  });
});
