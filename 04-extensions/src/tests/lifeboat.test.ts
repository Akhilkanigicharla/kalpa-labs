import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import { captureAll, chromeMajor, restore, type Br } from "../lib/capture";
import { detectAndParse, newImports, parseOneTab, parseSessionBuddy, sessionsOf } from "../lib/importers";
import { countTabs, restorable, type Session } from "../lib/model";
import { _clearForTests, applyEdit, deleteForever, dropAutos, listSessions, listTrash, pruneAuto, purgeTrash, putSession, restoreAll, trashSession, undeleteSession } from "../lib/store";
// @ts-expect-error plain .mjs helper
import { onetabText, sessionBuddyV3, sessionBuddyV4 } from "./fixtures/make-fixtures.mjs";

describe("importers (E6)", () => {
  it("worst-case text survives import and storage: emoji, Telugu, Hindi, RTL, a 3,000-character title (cut to 1,000), hostile HTML", async () => {
    const long = "ఆ".repeat(3000);
    const lines = [`https://a.test/🚀 | 🚀 Launch notes 🎉`, `https://b.test | తెలుగు వార్తలు`, `https://c.test | हिन्दी समाचार`,
      `https://d.test | مرحبا بالعالم`, `https://e.test | ${long}`, `https://f.test | <img src=x onerror=alert(1)>`, `javascript:alert(1) | bad`].join("\n");
    const p = parseOneTab(lines);
    expect([p.tabs, p.skipped]).toEqual([6, 1]);   // hardening rule 2: javascript: is left out at import and counted
    expect(p.session.windows.flatMap((w) => w.tabs).filter((t) => !restorable(t.url))).toEqual([]);
    const titles = p.session.windows.flatMap((w) => w.tabs.map((t) => t.title));
    expect(titles).toContain("🚀 Launch notes 🎉"); expect(titles).toContain("తెలుగు వార్తలు"); expect(titles).toContain(long.slice(0, 1000));
    expect(titles).toContain("<img src=x onerror=alert(1)>");
    await putSession(p.session);
    const back = (await listSessions()).find((x) => x.id === p.session.id)!;
    expect(back.windows.flatMap((w) => w.tabs.map((t) => t.title))).toEqual(titles);   // stored as text, never as HTML
  });
  it("OneTab text: 1,000 tabs in 10 groups, titles with ' | ' kept, preview counts", () => {
    const t0 = performance.now();
    const p = parseOneTab(onetabText());
    expect(performance.now() - t0).toBeLessThan(200);
    expect([p.tabs, p.groups, p.skipped, p.format]).toEqual([1000, 10, 0, "onetab-text"]);
    expect(p.session.windows[3]!.tabs[0]).toMatchObject({ url: "https://example.com/g3/page-0?q=300", title: "Page 300 – grupo 3 | test", groupKey: "onetab-4" });
  });
  it("OneTab: junk lines skipped, URL-only lines titled by URL, CRLF ok", () => {
    const p = parseOneTab("https://a.test | A\r\nnot a url\r\nhttps://b.test\r\n\r\nhttps://c.test | C");
    expect([p.tabs, p.groups, p.skipped]).toEqual([3, 2, 1]);
    expect(p.session.windows[0]!.tabs[1]!.title).toBe("https://b.test");
  });
  it("Session Buddy v3: 1,000 tabs across 10 windows, pinned kept", () => {
    const p = parseSessionBuddy(JSON.stringify(sessionBuddyV3()));
    expect([p.tabs, p.session.windows.length, p.format]).toEqual([1000, 10, "sessionbuddy-v3"]);
    expect(p.session.windows[0]!.tabs[0]!.pinned).toBe(true);
  });
  it("Session Buddy v4 collections: folders become named groups; missing URLs skipped", () => {
    const p = parseSessionBuddy(sessionBuddyV4());
    expect(p.format).toBe("sessionbuddy-v4");
    expect(p.session.windows.map((w) => w.groups[0]?.title)).toEqual(["Articles", "Video"]);
    expect([p.tabs, p.skipped]).toEqual([3, 2]);   // chrome:// and the missing URL are both left out at import
  });
  it("auto-detects the format", () => {
    expect(detectAndParse(onetabText(20, 2)).format).toBe("onetab-text");
    expect(detectAndParse(JSON.stringify(sessionBuddyV4())).format).toBe("sessionbuddy-v4");
  });
});

describe("store + auto-snapshot limits (E7)", () => {
  beforeEach(async () => { await _clearForTests(); });
  const mk = (kind: Session["kind"], createdAt: number): Session => ({ id: `${kind}-${createdAt}`, kind, createdAt, name: kind, windows: [{ tabs: [{ url: "https://x.test", title: "x" }], groups: [] }] });
  it("free plan keeps the last 3 auto snapshots and every manual/import session", async () => {
    for (let i = 1; i <= 6; i++) await putSession(mk("auto", i));
    await putSession(mk("manual", 0)); await putSession(mk("import", 7));
    expect(await pruneAuto("free")).toBe(3);
    const left = await listSessions();
    expect(left.filter((s) => s.kind === "auto").map((s) => s.createdAt)).toEqual([6, 5, 4]);
    expect(left.map((s) => s.kind)).toContain("manual");
  });
  it("pro keeps 90 days", async () => {
    const day = 864e5, now = 200 * day;
    await putSession(mk("auto", now - 91 * day)); await putSession(mk("auto", now - 10 * day));
    expect(await pruneAuto("pro", now)).toBe(1);
  });
  it("a snapshot starred or edited after the prune list was read is kept", async () => {
    for (let i = 1; i <= 3; i++) await putSession(mk("auto", i));
    await putSession({ ...mk("auto", 1), kind: "manual", starred: true });   // starred in between: became the person's own
    await putSession({ ...mk("auto", 2), starred: true });
    expect(await dropAutos(["auto-1", "auto-2", "auto-3", "gone"])).toBe(1);
    expect((await listSessions()).map((s) => s.id).sort()).toEqual(["auto-1", "auto-2"]);
  });
  it("restoring the same backup twice after an edit adds one copy, not two", async () => {
    const b = mk("manual", 1);
    await putSession({ ...b, name: "edited", updatedAt: 5 });
    expect(await restoreAll([b])).toBe(1);
    expect(await restoreAll([b])).toBe(0);
    expect(await listSessions()).toHaveLength(2);
  });
  it("the same OneTab text imported twice (double click) is stored once", async () => {
    const text = onetabText(5, 1);
    for (let i = 0; i < 2; i++) await applyEdit(newImports(sessionsOf(detectAndParse(text)), await listSessions()));
    expect(await listSessions()).toHaveLength(1);
  });
});

// ---- fake browser API: enough of tabs / windows / tabGroups to test capture and restore
function fakeBrowser(seed: { incognito?: boolean; tabs: { url: string; title?: string; pinned?: boolean; groupId?: number }[] }[], groups: Record<number, { title: string; color: string; collapsed: boolean }>) {
  let nextTab = 100, nextGroup = 900; const discarded: number[] = []; let failDiscard = false; const alias: Record<number, number> = {}; const created: { windowId: number; url: string; pinned: boolean; group?: number; asleep?: boolean }[] = []; const madeGroups: Record<number, unknown> = {};
  const at = (id: number) => created[(alias[id] ?? id) - 100]!;
  const br = {
    windows: {
      getAll: async () => seed.map((w, i) => ({ id: i + 1, incognito: !!w.incognito, focused: i === 0, tabs: w.tabs.map((t, j) => ({ id: i * 50 + j, url: t.url, title: t.title, pinned: !!t.pinned, groupId: t.groupId ?? -1 })) })),
      create: async ({ url }: { url: string }) => { const id = 500 + created.length; const tid = nextTab++; created.push({ windowId: id, url, pinned: false }); return { id, tabs: [{ id: tid }] }; },
    },
    tabs: {
      create: async ({ windowId, url, pinned }: { windowId: number; url: string; pinned: boolean }) => { created.push({ windowId, url, pinned }); return { id: nextTab++ }; },
      update: async (id: number, p: { pinned: boolean }) => { at(id).pinned = p.pinned; return {}; },
      group: async ({ tabIds }: { tabIds: number[] }) => { const g = nextGroup++; for (const t of tabIds) at(t).group = g; return g; },
      get: async (id: number) => ({ id, url: at(id).url, status: "complete", active: false }),
      // real Chrome gives a discarded tab a new id (checked 12 Nov 2026)
      discard: async (id: number) => { if (failDiscard) throw new Error("cannot discard"); const nid = id + 1000; alias[nid] = alias[id] ?? id; at(nid).asleep = true; discarded.push(id); return { id: nid }; },
    },
    tabGroups: {
      get: async (id: number) => ({ id, ...groups[id] }),
      update: async (id: number, p: unknown) => { madeGroups[id] = p; return {}; },
    },
  };
  return { br: br as unknown as Br, created, madeGroups, discarded, setFailDiscard: (v: boolean) => { failDiscard = v; } };
}

describe("capture and restore (E3)", () => {
  it("round-trips windows, pinned tabs and tab groups (title, colour, collapsed); skips incognito and chrome://", async () => {
    const { br, created, madeGroups } = fakeBrowser([
      { tabs: [{ url: "https://mail.test", pinned: true }, { url: "https://a.test", groupId: 7 }, { url: "https://b.test", groupId: 7 }, { url: "chrome://settings" }] },
      { incognito: true, tabs: [{ url: "https://secret.test" }] },
      { tabs: [{ url: "https://c.test", groupId: 8 }] },
    ], { 7: { title: "Research", color: "purple", collapsed: true }, 8: { title: "Bills", color: "red", collapsed: false } });
    const s = await captureAll(br, "manual", "Test");
    expect(countTabs(s)).toEqual({ tabs: 5, groups: 2, windows: 2 });
    expect(JSON.stringify(s)).not.toContain("secret.test");
    const r = await restore(br, s);
    expect(r).toEqual({ windows: 2, tabs: 4, skipped: 1, asleep: 0, alreadyOpen: 0 });
    expect(created.map((c) => c.url)).toEqual(["https://mail.test", "https://a.test", "https://b.test", "https://c.test"]);
    expect(created[0]!.pinned).toBe(true);
    expect(created[1]!.group).toBe(created[2]!.group);
    expect(Object.values(madeGroups)).toEqual([{ title: "Research", color: "purple", collapsed: true }, { title: "Bills", color: "red", collapsed: false }]);
  });
  it("big sessions restore asleep: tabs after the first load only when clicked (stops the browser freezing)", async () => {
    const urls = Array.from({ length: 20 }, (_, i) => ({ url: `https://site${i}.test` }));
    const { br, created, discarded } = fakeBrowser([{ tabs: urls }], {});
    const r = await restore(br, await captureAll(br, "manual", "Big"), 0, true);
    expect(r).toEqual({ windows: 1, tabs: 20, skipped: 0, asleep: 19, alreadyOpen: 0 });
    expect(created.map((c) => c.url)).toEqual(urls.map((u) => u.url));   // every tab keeps its address
    expect(discarded).not.toContain(100);                                 // the first tab stays awake
  });
  it("small sessions load normally, and a failed discard never stops a restore", async () => {
    const small = fakeBrowser([{ tabs: [{ url: "https://a.test" }, { url: "https://b.test" }] }], {});
    expect((await restore(small.br, await captureAll(small.br))).asleep).toBe(0);
    expect(small.discarded).toEqual([]);
    const big = fakeBrowser([{ tabs: Array.from({ length: 18 }, (_, i) => ({ url: `https://x${i}.test` })) }], {});
    big.setFailDiscard(true);
    expect(await restore(big.br, await captureAll(big.br), 0, true)).toEqual({ windows: 1, tabs: 18, skipped: 0, asleep: 0, alreadyOpen: 0 });
  });
  it("a big session keeps its tab groups even though sleeping tabs get new ids", async () => {
    const tabs = Array.from({ length: 20 }, (_, i) => ({ url: `https://g${i}.test`, groupId: i < 10 ? 7 : undefined }));
    const { br, created, madeGroups } = fakeBrowser([{ tabs }], { 7: { title: "Work", color: "blue", collapsed: false } });
    const r = await restore(br, await captureAll(br), 0, true);
    expect(r.asleep).toBe(19);
    const grouped = created.filter((c) => c.group !== undefined);
    expect(grouped.map((c) => c.url)).toEqual(tabs.slice(0, 10).map((t) => t.url));
    expect(Object.values(madeGroups)).toEqual([{ title: "Work", color: "blue", collapsed: false }]);
  });
  it("on Chrome older than 156 a big session opens gently but never sleeps (discard crashed Chrome 153)", async () => {
    const { br, created, discarded } = fakeBrowser([{ tabs: Array.from({ length: 20 }, (_, i) => ({ url: `https://o${i}.test` })) }], {});
    expect(await restore(br, await captureAll(br), 0, false)).toEqual({ windows: 1, tabs: 20, skipped: 0, asleep: 0, alreadyOpen: 0 });
    expect([created.length, discarded.length]).toEqual([20, 0]);
    expect([chromeMajor("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.8078.4 Safari/537.36"), chromeMajor("Node.js/22"), chromeMajor("Firefox/140")]).toEqual([156, 0, 0]);
  });
  it("restorable() only reopens web URLs (no local files from an imported list)", () => {
    expect(["https://x.test", "http://x.test"].every(restorable)).toBe(true);
    expect(["file:///C:/Users/a.pdf", "ftp://x.test", "chrome://settings", "about:blank", "javascript:alert(1)", "data:text/html,x", ""].some(restorable)).toBe(false);
  });
});

describe("A231 undo delete: Recently deleted keeps a session 7 days", () => {
  const mk = (id: string, name: string): Session => ({ id, name, kind: "manual", createdAt: 1, windows: [{ tabs: [{ url: `https://x.test/${id}`, title: name }] }] }) as unknown as Session;
  beforeEach(async () => { await _clearForTests(); });
  it("delete moves to Recently deleted, undo puts it back unchanged", async () => {
    const s = mk("s1", "తెలుగు 🚀 <b>x</b>"); await putSession(s);
    expect(await trashSession("s1", 1000)).toBe(true);
    expect(await listSessions()).toEqual([]);
    expect((await listTrash(1000)).map((t) => [t.id, t.deletedAt])).toEqual([["s1", 1000]]);
    expect(await undeleteSession("s1")).toBe(true);
    expect(await listSessions()).toEqual([{ ...s, windows: s.windows.map((w) => ({ ...w, groups: w.groups ?? [] })) }]);   // v0.7: old records are completed on read
    expect(await listTrash(1000)).toEqual([]);
  });
  it("unknown ids are refused, not crashed", async () => {
    expect(await trashSession("nope")).toBe(false);
    expect(await undeleteSession("nope")).toBe(false);
    expect(await deleteForever("nope")).toBe(false);
  });
  it("after 7 days it is gone for good; before that it stays; newest deleted first", async () => {
    await putSession(mk("a", "A")); await putSession(mk("b", "B"));
    await trashSession("a", 0); await trashSession("b", 1000);
    expect((await listTrash(7 * 864e5 - 1)).map((t) => t.id)).toEqual(["b", "a"]);
    expect((await listTrash(7 * 864e5 + 1)).map((t) => t.id)).toEqual(["b"]);   // a expired: hidden; v2.8.1 reading deletes nothing
    expect(await purgeTrash(7 * 864e5 + 2000)).toBe(2);   // the one place that deletes
    expect(await listTrash(0)).toEqual([]);
  });
  it("delete forever skips the 7 days", async () => {
    await putSession(mk("c", "C")); await trashSession("c");
    expect(await deleteForever("c")).toBe(true);
    expect(await listTrash()).toEqual([]); expect(await undeleteSession("c")).toBe(false);
  });
});

// ---- v2.7 review (22 Dec 2026): the defects found by the hard review, each with its test
import { closedSession, closedToDrop, CLOSED_KEEP, mergeWindows, upsertLive } from "../lib/closed";
import { backupSet } from "../lib/backup";
import { bannerSession, quietStart } from "../lib/tools";
describe("v2.7 review fixes", () => {
  const win = (urls: string[], group?: string) => ({ tabs: urls.map((url) => ({ url, title: url, groupKey: group ?? null })), groups: group ? [{ key: group, title: "G", color: "blue" as const, collapsed: false }] : [] });
  it("a closed window is saved at once, with its group; a lone tab or only chrome:// pages are not", () => {
    const s = closedSession(win(["https://a.test", "https://b.test", "chrome://settings"], "7"), 1000, "Closed window 10:00")!;
    expect(s.kind).toBe("auto"); expect(s.closed).toBe(true); expect(countTabs(s)).toEqual({ tabs: 2, groups: 1, windows: 1 });
    expect(closedSession(win(["https://a.test"]), 1, "x")).toBeNull();
    expect(closedSession(win(["chrome://a", "chrome://b"]), 1, "x")).toBeNull();
    expect(closedSession(undefined, 1, "x")).toBeNull();
  });
  it("the live window list only grows until a window closes: a capture taken mid-close can't erase what we're about to save", () => {
    const live = upsertLive({}, [1, 2], [win(["https://a.test"]), win(["https://b.test"])]);
    const after = upsertLive(live, [2], [win(["https://c.test"])]);   // window 1 is closing and no longer seen
    expect(Object.keys(after).sort()).toEqual(["1", "2"]); expect(after["2"]!.tabs[0]!.url).toBe("https://c.test");
  });
  it("closed-window copies keep the newest 10, never touch starred ones, and never push out Free's 3 snapshots", async () => {
    const ss = Array.from({ length: 14 }, (_, i) => ({ id: `c${i}`, createdAt: i, kind: "auto" as const, closed: true as const, starred: i === 0 ? true : undefined }));
    expect(closedToDrop(ss).sort()).toEqual(["c1", "c2", "c3"]); expect(CLOSED_KEEP).toBe(10);
    await _clearForTests();
    const now = Date.now(); const mk = (id: string, t: number, closed?: true): Session => ({ id, name: id, kind: "auto", createdAt: now - t, ...(closed ? { closed } : {}), windows: [win(["https://a.test", "https://b.test"])] });
    for (const s of [mk("a1", 1000), mk("a2", 2000), mk("a3", 3000), mk("w1", 10, true), mk("w2", 20, true), mk("w3", 30, true), mk("w4", 40, true)]) await putSession(s);
    await pruneAuto("free", now);
    expect((await listSessions()).map((s) => s.id).sort()).toEqual(["a1", "a2", "a3", "w1", "w2", "w3", "w4"]);
  });
  it("a schedule's save-and-close keeps every window it opened (it used to keep only the last)", () => {
    expect(mergeWindows([[win(["https://a.test"])], [win([])], [win(["https://b.test"]), win(["https://c.test"])]]).map((w) => w.tabs[0]!.url)).toEqual(["https://a.test", "https://b.test", "https://c.test"]);
  });
  it("a group that closes while saving no longer fails the whole save (its tabs are kept, ungrouped)", async () => {
    const { br } = fakeBrowser([{ tabs: [{ url: "https://a.test", groupId: 7 }, { url: "https://b.test", groupId: 8 }] }], { 7: { title: "Kept", color: "blue", collapsed: false } });
    const real = br.tabGroups.get; (br.tabGroups as unknown as { get: (id: number) => Promise<unknown> }).get = async (id: number) => { if (id === 8) throw new Error("No group with id: 8."); return real(id); };
    const s = await captureAll(br, "manual", "x");
    expect(countTabs(s)).toEqual({ tabs: 2, groups: 1, windows: 1 });
    expect(s.windows[0]!.tabs.map((t) => t.groupKey)).toEqual(["7", null]);
  });
  it("closing one restored tab mid-restore no longer drops every group and the windows after it", async () => {
    const { br, created, madeGroups } = fakeBrowser([], {});
    const s: Session = { id: "x", name: "x", kind: "manual", createdAt: 1, windows: [
      { tabs: [{ url: "https://a.test", title: "a", groupKey: "g" }, { url: "https://b.test", title: "b", groupKey: "g" }], groups: [{ key: "g", title: "Work", color: "blue", collapsed: false }] },
      { tabs: [{ url: "https://c.test", title: "c", groupKey: "h" }, { url: "https://d.test", title: "d", groupKey: "h" }], groups: [{ key: "h", title: "Home", color: "green", collapsed: false }] } ] };
    const get = br.tabs.get; let gone = -1;
    (br.tabs as unknown as { get: (id: number) => Promise<unknown> }).get = async (id: number) => { if (id === gone) throw new Error(`No tab with id: ${id}.`); return get(id); };
    const create = br.tabs.create; (br.tabs as unknown as { create: (p: unknown) => Promise<{ id: number }> }).create = async (p) => { const t = await (create as unknown as (p: unknown) => Promise<{ id: number }>)(p); if (gone < 0) gone = t.id; return t; };   // the person closes the first extra tab
    const group = br.tabs.group; (br.tabs as unknown as { group: (p: { tabIds: number[] }) => Promise<number> }).group = async (p) => { if (p.tabIds.includes(gone)) throw new Error(`No tab with id: ${gone}.`); return (group as unknown as (p: unknown) => Promise<number>)(p); };   // as Chrome does
    const r = await restore(br, s);
    expect(r.windows).toBe(2); expect(created.map((c) => c.url)).toEqual(["https://a.test", "https://b.test", "https://c.test", "https://d.test"]);
    expect(Object.values(madeGroups)).toEqual([{ title: "Work", color: "blue", collapsed: false }, { title: "Home", color: "green", collapsed: false }]);
  });
  it("the daily backup file stays small: all kept sessions, closed windows, and only the newest 3 snapshots", () => {
    const ss = [...Array.from({ length: 160 }, (_, i) => ({ id: `a${i}`, kind: "auto" as const, createdAt: i })), { id: "m", kind: "manual" as const, createdAt: 5 }, { id: "c", kind: "auto" as const, closed: true as const, createdAt: 1 }];
    expect(backupSet(ss).map((s) => s.id).sort()).toEqual(["a157", "a158", "a159", "c", "m"]);
  });
  it("a closed window is never offered as 'your tabs before the restart'", () => {
    const full: Session = { id: "full", name: "f", kind: "auto", createdAt: 10, windows: [win(["https://a.test"]), win(["https://b.test"])] };
    const shut: Session = { id: "shut", name: "s", kind: "auto", closed: true, createdAt: 20, windows: [win(["https://c.test", "https://d.test"])] };
    expect(bannerSession([shut, full], 30)?.id).toBe("full");
  });
  it("no asks or reminders in a new user's first 3 days; old installs without a date are not held back", () => {
    const now = 100 * 864e5;
    expect(quietStart(now - 864e5, now)).toBe(true); expect(quietStart(now - 4 * 864e5, now)).toBe(false); expect(quietStart(null, now)).toBe(false);
  });
  it("one check-in after 3 days, once, never on top of another question", async () => {
    const { shouldCheckIn } = await import("../lib/feedback");
    const now = 100 * 864e5, old = now - 4 * 864e5;
    expect(shouldCheckIn({ installedAt: now - 864e5, done: false, otherAsk: false }, now)).toBe(false);
    expect(shouldCheckIn({ installedAt: old, done: false, otherAsk: false }, now)).toBe(true);
    expect(shouldCheckIn({ installedAt: old, done: true, otherAsk: false }, now)).toBe(false);
    expect(shouldCheckIn({ installedAt: old, done: false, otherAsk: true }, now)).toBe(false);
    expect(shouldCheckIn({ installedAt: null, done: false, otherAsk: false }, now)).toBe(false);
  });
});
