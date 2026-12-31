// v2.8.1 second check (31 Dec 2026, reviewers' findings 2, 3, 4, 7, 8, 9, 10). Each test failed before its fix.
import "fake-indexeddb/auto";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ageNow } from "../lib/age-clock";
import { parseBackup, toBackup } from "../lib/backup";
import type { SavedWindow, Session } from "../lib/model";
import { pointsToDrop } from "../lib/points";
import { lastProEnd, notePaid } from "../lib/pro-end";
import { leaveWrites } from "../lib/spaces";
import { syncSpare } from "../lib/spare";
import { _clearForTests, listSessions, listTrash, pruneAuto, purgeTrash, putSession, restoreAll, trashCopy, trashSession } from "../lib/store";

const D = 864e5, H = 36e5;
const win = (urls: string[]): SavedWindow => ({ tabs: urls.map((url) => ({ url, title: url })), groups: [] });
const sess = (id: string, extra: Partial<Session> = {}): Session => ({ id, name: id, createdAt: Date.now(), kind: "auto", windows: [win([`https://${id}.test/`])], ...extra });
function mem(m: Record<string, unknown> = {}) {
  return { m, get: async (k: string | string[]) => Object.fromEntries((Array.isArray(k) ? k : [k]).filter((x) => x in m).map((x) => [x, m[x]])), set: async (o: Record<string, unknown>) => { Object.assign(m, o); } };
}

describe("2. a paid plan ending deletes nothing made during it", () => {
  beforeEach(async () => { await _clearForTests(); });
  it("a plan from our own checkout (no grace date) protects up to its end date", () => {
    const now = Date.now();
    expect(lastProEnd(now - 40 * D, { graceUntil: null, endsAt: now - D }, 0, now)).toBe(now - D);
  });
  it("a refund or a removed key leaves no date: the time paid Pro was last seen on counts", async () => {
    const st = mem(), t0 = Date.now() - 10 * D;
    expect(await notePaid(st, true, t0)).toBe(0);
    expect(await notePaid(st, true, t0 + 5 * D)).toBe(0);
    expect(await notePaid(st, false, t0 + 5 * D + 300_000)).toBe(t0 + 5 * D);   // seen off: the last time it was on is the end
    expect(lastProEnd(null, null, t0 + 5 * D, t0 + 6 * D)).toBe(t0 + 5 * D);
    expect(lastProEnd(null, { graceUntil: null, endsAt: t0 + 30 * D }, t0 + 5 * D, t0 + 6 * D)).toBe(t0 + 5 * D);   // refunded early: the far end date is ignored
  });
  it("29 daily snapshots from a paid month stay after it ends (they became 3)", async () => {
    const now = Date.now(), end = now - D;
    for (let i = 0; i < 29; i++) await putSession(sess(`p${i}`, { createdAt: end - i * D - H }));
    await pruneAuto("free", now, [], lastProEnd(now - 60 * D, { graceUntil: null, endsAt: end }, 0, now));
    expect((await listSessions()).length).toBe(29);
  });
});

describe("3. restoring a backup file keeps closed windows as closed windows", () => {
  beforeEach(async () => { await _clearForTests(); });
  it("10 closed windows round-tripped through a file are all still there after pruning (became 1 or 3)", async () => {
    const now = Date.now();
    const closed = Array.from({ length: 10 }, (_, i) => sess(`c${i}`, { createdAt: now - (i + 1) * 60_000, closed: true, windows: [win([`https://c${i}.test/a`, `https://c${i}.test/b`])] }));
    const back = parseBackup(JSON.stringify(toBackup(closed, now))).sessions;
    expect(back.every((s) => s.closed === true)).toBe(true);
    await restoreAll(back);
    await pruneAuto("free", now); await pruneAuto("pro", now);
    expect((await listSessions()).length).toBe(10);
  });
});

function world(start: Session[]) {
  let db = [...start]; const trash: Session[] = []; const st = mem();
  const d = { store: st, list: async () => db, trash: async () => trash, restoreAll: async (s: Session[]) => { for (const x of s) if (!db.some((y) => y.id === x.id)) db.push(x); return s.length; }, now: () => Date.now() };
  return { d, st, trash, set: (s: Session[]) => { db = s; }, get: () => db };
}
describe("4 and 10. the spare copy repairs what the browser lost", () => {
  it("someone who never pressed Save gets their automatic copies back, even after a fresh one landed", async () => {
    const w = world([sess("a0"), sess("a1"), sess("pt", { point: "start" })]);
    await syncSpare(w.d);
    w.set([sess("fresh")]);   // the browser emptied the database, then a new snapshot was taken
    expect(await syncSpare(w.d)).toBe(3);
    expect(w.get().map((s) => s.id).sort()).toEqual(["a0", "a1", "fresh", "pt"]);
  });
  it("a partial loss of your own saves is repaired (4 of 5 gone)", async () => {
    const own = ["w1", "w2", "w3", "w4", "w5"].map((id) => sess(id, { kind: "manual" }));
    const w = world([...own]); await syncSpare(w.d);
    w.set([own[0]!]);
    expect(await syncSpare(w.d)).toBe(4);
    expect(w.get().map((s) => s.id).sort()).toEqual(["w1", "w2", "w3", "w4", "w5"]);
  });
  it("what you deleted yourself never comes back, even after Recently deleted is emptied", async () => {
    const w = world([sess("keep", { kind: "manual" }), sess("bye", { kind: "manual" })]); await syncSpare(w.d);
    w.set([sess("keep", { kind: "manual" })]); w.trash.push(sess("bye", { kind: "manual" }));
    expect(await syncSpare(w.d)).toBe(0);
    w.trash.length = 0;   // emptied, or 7 days passed
    expect(await syncSpare(w.d)).toBe(0); expect(w.get().map((s) => s.id)).toEqual(["keep"]);
  });
});

describe("7. leaving a space never empties it", () => {
  const space = sess("sp", { kind: "manual", source: "space", windows: [win(["https://mail.test/", "https://docs.test/"])] });
  it("a window with only a new tab or pinned tabs leaves the space as it was", () => {
    expect(leaveWrites(space, { tabs: [], groups: [] }, Date.now(), "old")).toEqual({ put: null, old: null });
  });
  it("changed tabs: the old copy goes to Recently deleted first", async () => {
    await _clearForTests();
    const w = leaveWrites(space, win(["https://news.test/"]), Date.now(), "old1");
    expect(w.put?.windows[0]?.tabs.map((t) => t.url)).toEqual(["https://news.test/"]);
    expect(w.old?.windows[0]?.tabs).toHaveLength(2); expect(w.old?.id).toBe("old1");
    await trashCopy(w.old!); expect((await listTrash()).map((s) => s.id)).toEqual(["old1"]);
    expect(leaveWrites(space, win(["https://mail.test/", "https://docs.test/"]), Date.now(), "x").old).toBeNull();   // same tabs: no copy
  });
});

describe("8. a clock that was ahead can't make new copies vanish", () => {
  beforeEach(async () => { await _clearForTests(); });
  it("three snapshots dated in the future don't push out the ones made now", async () => {
    const now = Date.now();
    for (let i = 0; i < 3; i++) await putSession(sess(`fut${i}`, { createdAt: now + (i + 1) * D }));
    for (let i = 0; i < 3; i++) await putSession(sess(`now${i}`, { createdAt: now - i * 1000 }));
    await pruneAuto("free", now);
    expect((await listSessions()).map((s) => s.id).filter((id) => id.startsWith("now")).sort()).toEqual(["now0", "now1", "now2"]);
  });
  it("restore points dated in the future don't count toward the limit", () => {
    const now = Date.now();
    const pts = [...[1, 2, 3].map((i) => sess(`f${i}`, { createdAt: now + i * D, point: "start" as const })), sess("n0", { createdAt: now, point: "now" as const })];
    expect(pointsToDrop(pts, 3, 0, now)).toEqual([]);
  });
});

describe("9. a clock that jumps a year ahead can't wipe history or Recently deleted", () => {
  beforeEach(async () => { await _clearForTests(); });
  afterEach(() => { vi.useRealTimers(); });
  it("a big jump is held however often it runs, and followed once it has run on for 3 days", async () => {
    const st = mem(), t0 = Date.now();
    expect(await ageNow(st, t0)).toBe(t0);
    const jumped = t0 + 365 * D;
    for (let i = 0; i < 860; i++) expect(await ageNow(st, jumped + i * 300_000)).toBe(t0);   // 860 runs, 5 minutes apart (just under 3 days): held
    expect(await ageNow(st, jumped + 3 * D)).toBe(jumped + 3 * D);   // the new time has run on for 3 days: follow it
  });
  it("put right during the hold: it carries on from the real time, nothing was deleted by age", async () => {
    const st = mem(), t0 = Date.now();
    await ageNow(st, t0); expect(await ageNow(st, t0 + 365 * D)).toBe(t0);
    expect(await ageNow(st, t0 + 3_600_000)).toBe(t0 + 3_600_000);
    expect(await ageNow(st, t0 + 365 * D + 3 * D)).toBe(t0 + 3_600_000);   // a new jump starts a new hold
  });
  it("ordinary time and a weekend away are followed at once; a month away gets the clean-up 3 days later", async () => {
    const st = mem(), t0 = Date.now();
    await ageNow(st, t0);
    expect(await ageNow(st, t0 + 300_000)).toBe(t0 + 300_000);
    expect(await ageNow(st, t0 + 2 * D)).toBe(t0 + 2 * D);
    const back = t0 + 32 * D;
    expect(await ageNow(st, back)).toBe(t0 + 2 * D);
    expect(await ageNow(st, back + 3 * D)).toBe(back + 3 * D);
  });
  it("30 Pro snapshots and Recently deleted survive the jump, even when the list is read (all went)", async () => {
    const t0 = Date.now(), st = mem(); await ageNow(st, t0);
    for (let i = 0; i < 30; i++) await putSession(sess(`h${i}`, { createdAt: t0 - i * D - H }));
    await putSession(sess("mine", { kind: "manual" })); await trashSession("mine", t0);
    const jumped = t0 + 365 * D, age = await ageNow(st, jumped);
    vi.useFakeTimers({ toFake: ["Date"] }); vi.setSystemTime(jumped);   // the computer's clock is now a year ahead
    const w = { store: mem(), list: listSessions, trash: () => listTrash(), restoreAll, now: () => jumped };
    await syncSpare(w);   // the spare copy reads Recently deleted seconds after every snapshot
    await pruneAuto("pro", jumped, [], 0, age); await purgeTrash(age);
    expect((await listSessions()).filter((s) => s.id.startsWith("h")).length).toBe(30);
    expect((await listTrash()).map((s) => s.id)).toEqual(["mine"]);
    expect((await listTrash(age)).map((s) => s.id)).toEqual(["mine"]);   // shown, by the age clock
  });
});
