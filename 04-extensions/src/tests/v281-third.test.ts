// v2.8.1 third check (31 Dec 2026). The worker-level checks are tests/worker/third-check.mjs (built worker, virtual
// clock); these are the same faults at the level of the code that was changed. Each test failed before its fix.
import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import { keepRestored } from "../lib/backup";
import { mergeWindows } from "../lib/closed";
import type { SavedWindow, Session } from "../lib/model";
import { notePaid, notePastEnd } from "../lib/pro-end";
import { openDue } from "../lib/snooze";
import { syncSpare } from "../lib/spare";
import { _clearForTests, getSession, listSessions, pruneAuto, putSession, restoreAll, trashSession, undeleteSession } from "../lib/store";
import { bannerSession, staleSince } from "../lib/tools";

const NOW = Date.UTC(2026, 11, 31, 6), DAY = 864e5, MIN = 60_000;
const win = (...urls: string[]): SavedWindow => ({ tabs: urls.map((url) => ({ url, title: url, pinned: false })), groups: [] }) as unknown as SavedWindow;
const ses = (id: string, at: number, o: Partial<Session> = {}): Session => ({ id, name: id, createdAt: at, kind: "manual", windows: [win(`https://${id}.test/`)], ...o }) as Session;
const mem = () => { const m: Record<string, unknown> = {}; return { m, get: async (k: string | string[]) => Object.fromEntries((Array.isArray(k) ? k : [k]).filter((x) => x in m).map((x) => [x, m[x]])), set: async (o: Record<string, unknown>) => { Object.assign(m, o); } }; };

describe("fault 1: Undo, then lost storage", () => {
  it("a session brought back by Undo is protected by the spare copy again", async () => {
    let db = [ses("keep", NOW - DAY), ses("work", NOW - DAY)]; let trash: Session[] = []; const store = mem();
    const d = { store, list: async () => db, trash: async () => trash, restoreAll: async (s: Session[]) => { db.push(...s.filter((x) => !db.some((y) => y.id === x.id))); }, now: () => NOW };
    await syncSpare(d);
    trash = db.filter((s) => s.id === "work"); db = db.filter((s) => s.id !== "work"); await syncSpare(d);   // deleted
    db = [...db, ...trash]; trash = []; await syncSpare(d);                                                // Undo
    db = []; await syncSpare(d);                                                                            // the browser empties the database
    expect(db.map((s) => s.id).sort()).toEqual(["keep", "work"]);
  });
});

describe("fault 3: a scheduled session closed while showing only a new tab", () => {
  it("a window of only new tabs saves nothing over the session", () => {
    expect(mergeWindows([[win("chrome://newtab/")]])).toEqual([]);
    expect(mergeWindows([[win("chrome://newtab/")], [win("https://mail.test/")]]).length).toBe(1);
  });
});

describe("fault 6: snoozed tabs with no window open", () => {
  it("opens a window for them and reports only what opened", async () => {
    const made: string[] = [];
    const br = { windows: { getLastFocused: async () => { throw new Error("No last-focused window"); }, create: async (o: { url?: string }) => { made.push(o.url ?? ""); return { id: 7 }; } },
      tabs: { create: async (o: { url?: string }) => { if (o.url?.includes("bad")) throw new Error("no"); made.push(o.url ?? ""); return {}; } } };
    const items = ["a", "bad", "c"].map((id) => ({ id, url: `https://${id}.test/`, title: id, wakeAt: NOW - MIN, at: NOW - DAY }));
    const opened = await openDue(br, items);
    expect(made).toEqual(["https://a.test/", "https://c.test/"]);
    expect([...opened].sort()).toEqual(["a", "c"]);   // "bad" stays snoozed
  });
});

describe("fault 7: copies restored from a file", () => {
  beforeEach(async () => { await _clearForTests(); });
  it("stay after the next thinning on Free", async () => {
    const autos = Array.from({ length: 5 }, (_, i) => ses(`oa${i}`, NOW - 3 * DAY - i * MIN, { kind: "auto" }));
    await restoreAll(keepRestored(autos));
    await pruneAuto("free", NOW, [], 0, NOW);
    expect((await listSessions()).filter((s) => s.id.startsWith("oa")).length).toBe(5);
    expect(keepRestored([ses("m", NOW)])[0]?.kept).toBeUndefined();   // your own sessions are not changed
    expect(keepRestored(autos).every((s) => s.kept && !s.starred)).toBe(true);   // fourth check: kept, not starred
  });
});

describe("fault 8: Undelete when a copy with the same id came back from a file", () => {
  beforeEach(async () => { await _clearForTests(); });
  it("keeps both, so edits to the restored copy are not lost", async () => {
    await putSession(ses("x", NOW - DAY)); await trashSession("x");
    await putSession({ ...ses("x", NOW - DAY), name: "edited", note: "my note" } as Session);
    expect(await undeleteSession("x")).toBe(true);
    const all = await listSessions();
    expect((await getSession("x"))?.name).toBe("edited");
    expect(all.length).toBe(2);
  });
});

describe("refund hole and invite: copies made during paid Pro", () => {
  it("a refund seen before any run noted Pro as on still gives the end of Pro", async () => {
    const s = mem(); s.m.appPro = { ok: false, checkedAt: NOW - MIN };
    expect(await notePaid(s, false, NOW)).toBe(NOW - MIN);
    const k = mem(); k.m.licenceRevokedAt = NOW - 2 * MIN;
    expect(await notePaid(k, false, NOW)).toBe(NOW - 2 * MIN);
  });
  it("an invite that moves an ended trial's date keeps the old end", async () => {
    const s = mem(); await notePastEnd(s, NOW - 5 * DAY, NOW); expect(s.m.paidEndedAt).toBe(NOW - 5 * DAY);
    await notePastEnd(s, NOW + DAY, NOW); expect(s.m.paidEndedAt).toBe(NOW - 5 * DAY);   // a future end is not an end
  });
});

describe("likely faults", () => {
  it("crash start: the banner offers the tabs from before this run, not this run's first snapshot", () => {
    const before = ses("before", NOW - 4 * MIN, { kind: "auto", windows: [win(...Array.from({ length: 30 }, (_, i) => `https://w${i}.test/`))] });
    const first = ses("first", NOW, { kind: "auto" });
    expect(bannerSession([first, before], NOW)?.id).toBe("before");
  });
  it("clock put right: a last run dated in the future doesn't hide a stopped snapshot", () => {
    expect(staleSince({ lastRun: NOW + 365 * DAY, bootAt: NOW - 3 * 3600_000, now: NOW, everyMin: 5 })).toBe(NOW - 3 * 3600_000);
  });
});
