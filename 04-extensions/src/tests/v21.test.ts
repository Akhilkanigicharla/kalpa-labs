// v2.1 (12 Dec 2026): tab rest, auto-archive, snooze, group by site, quick switch.
import { describe, expect, it } from "vitest";
import { checkMsg } from "../lib/messages";
import { archiveName, type LiveTab, MAX_PER_RUN, restLabel, toArchive, toRest } from "../lib/rest";
import { findOpen, groupBySite, groupTitle, siteOf } from "../lib/sites";
import { addSnooze, cleanSnoozed, dueNow, MAX_SNOOZED, nextWake, notDue, SNOOZE_CHOICES, type Snoozed, wakeTime } from "../lib/snooze";

const NOW = new Date(2026, 11, 12, 14, 0, 0).getTime();   // Saturday 12 Dec 2026, 2 PM local
const MIN = 60_000, H = 60 * MIN;
let nid = 0;
const tab = (o: Partial<LiveTab> = {}): LiveTab => ({ id: ++nid, windowId: 1, url: `https://site${nid}.test/`, title: `Tab ${nid}`, active: false, pinned: false, audible: false, discarded: false, lastAccessed: NOW - 2 * H, ...o });

describe("tab rest (unload idle tabs, never close them)", () => {
  it("rests only tabs idle longer than the chosen time, oldest first", () => {
    const old = tab({ lastAccessed: NOW - 90 * MIN }), older = tab({ lastAccessed: NOW - 5 * H }), fresh = tab({ lastAccessed: NOW - 5 * MIN });
    expect(toRest([old, older, fresh], NOW, 30)).toEqual([older.id, old.id]);
    expect(toRest([old, older, fresh], NOW, 0)).toEqual([]);   // off
  });
  it("never touches the tab you're on, pinned, playing sound, already resting, private, protected or non-web tabs", () => {
    const safe = [tab({ active: true }), tab({ pinned: true }), tab({ audible: true }), tab({ discarded: true }), tab({ incognito: true }),
      tab({ autoDiscardable: false }), tab({ url: "chrome://settings/" }), tab({ url: "file:///C:/x.pdf" }), tab({ lastAccessed: undefined })];
    expect(toRest(safe, NOW, 15)).toEqual([]);
  });
  it("'Rest other tabs now' rests everything else, and one run is capped for huge browsers", () => {
    const many = Array.from({ length: MAX_PER_RUN + 50 }, () => tab({ lastAccessed: NOW - MIN }));
    expect(toRest(many, NOW, 1e-9)).toHaveLength(MAX_PER_RUN);
    expect(restLabel(0)).toBe("Off"); expect(restLabel(30)).toBe("After 30 minutes"); expect(restLabel(120)).toBe("After 2 hours"); expect(restLabel(60)).toBe("After 1 hour");
  });
});

describe("auto-archive (save first, then close)", () => {
  it("archives loose tabs unused for the chosen hours; tabs in a group and safe tabs stay", () => {
    const stale = tab({ lastAccessed: NOW - 13 * H }), grouped = tab({ lastAccessed: NOW - 30 * H, groupId: 4 }), recent = tab({ lastAccessed: NOW - 2 * H });
    const pinned = tab({ lastAccessed: NOW - 50 * H, pinned: true }), active = tab({ lastAccessed: NOW - 50 * H, active: true }), resting = tab({ lastAccessed: NOW - 20 * H, discarded: true });
    expect(toArchive([stale, grouped, recent, pinned, active, resting], NOW, 12).map((t) => t.id)).toEqual([resting.id, stale.id]);
    expect(toArchive([stale], NOW, 0)).toEqual([]);
  });
  it("names the session with the day", () => {
    expect(archiveName(NOW)).toBe("Archived tabs · 12 Dec");
  });
});

describe("snooze", () => {
  const at = (iso: string) => new Date(iso).getTime();
  it("wake times in local time: 1 hour, 3 hours, this evening, tomorrow 9 AM, Saturday, Monday", () => {
    expect(wakeTime("hour", NOW)).toBe(NOW + H);
    expect(wakeTime("later", NOW)).toBe(NOW + 3 * H);
    expect(wakeTime("tonight", NOW)).toBe(at("2026-12-12T20:00:00"));
    expect(wakeTime("tonight", at("2026-12-12T19:45:00"))).toBe(at("2026-12-13T20:00:00"));   // too close to 8 PM: tomorrow evening
    expect(wakeTime("tomorrow", NOW)).toBe(at("2026-12-13T09:00:00"));
    expect(wakeTime("weekend", NOW)).toBe(at("2026-12-19T09:00:00"));   // already Saturday: next Saturday
    expect(wakeTime("weekend", at("2026-12-10T10:00:00"))).toBe(at("2026-12-12T09:00:00"));   // Thursday: this Saturday
    expect(wakeTime("nextweek", NOW)).toBe(at("2026-12-14T09:00:00"));
    expect(wakeTime("nextweek", at("2026-12-14T08:00:00"))).toBe(at("2026-12-21T09:00:00"));   // Monday: next Monday
    for (const c of SNOOZE_CHOICES) expect(wakeTime(c.id, NOW)).toBeGreaterThan(NOW);
  });
  it("keeps the list sorted, splits due from not due, finds the next wake, refuses non-web pages and caps the list", () => {
    const s = (id: string, wakeAt: number): Snoozed => ({ id, url: `https://${id}.test/`, title: id, wakeAt, at: NOW });
    let list = addSnooze([], s("b", NOW + 2 * H)); list = addSnooze(list, s("a", NOW + H));
    expect(list.map((x) => x.id)).toEqual(["a", "b"]);
    expect(nextWake(list)).toBe(NOW + H); expect(nextWake([])).toBeNull();
    expect(dueNow(list, NOW + 90 * MIN).map((x) => x.id)).toEqual(["a"]);
    expect(notDue(list, NOW + 90 * MIN).map((x) => x.id)).toEqual(["b"]);
    expect(() => addSnooze(list, { ...s("c", NOW), url: "javascript:alert(1)" })).toThrow(/Only web pages/);
    const full = Array.from({ length: MAX_SNOOZED }, (_, i) => s(`x${i}`, NOW + i));
    expect(() => addSnooze(full, s("y", NOW))).toThrow(/500 snoozed/);
  });
  it("junk in storage is dropped, never opened", () => {
    expect(cleanSnoozed([{ id: "1", url: "https://a.test/", title: "a", wakeAt: 1, at: 1 }, { id: "2", url: "javascript:x", title: "b", wakeAt: 1, at: 1 }, null, 5, { id: 3 }]).map((x) => x.id)).toEqual(["1"]);
    expect(cleanSnoozed("nope")).toEqual([]);
  });
});

describe("group by site and quick switch", () => {
  it("groups loose tabs of the same site per window, biggest first; pinned and grouped tabs stay put", () => {
    const tabs = [
      { id: 1, windowId: 1, url: "https://www.youtube.com/a", pinned: false }, { id: 2, windowId: 1, url: "https://youtube.com/b", pinned: false },
      { id: 3, windowId: 1, url: "https://docs.google.com/x", pinned: false }, { id: 4, windowId: 1, url: "https://docs.google.com/y", pinned: false },
      { id: 5, windowId: 1, url: "https://docs.google.com/z", pinned: false }, { id: 6, windowId: 1, url: "https://docs.google.com/w", pinned: true },
      { id: 7, windowId: 1, url: "https://docs.google.com/v", pinned: false, groupId: 9 }, { id: 8, windowId: 2, url: "https://youtube.com/c", pinned: false },
      { id: 9, windowId: 1, url: "chrome://newtab/", pinned: false }, { id: 10, windowId: 1, url: "chrome://newtab/", pinned: false },
    ];
    expect(groupBySite(tabs)).toEqual([{ windowId: 1, site: "docs.google.com", tabIds: [3, 4, 5] }, { windowId: 1, site: "youtube.com", tabIds: [1, 2] }]);
    expect(groupTitle("docs.google.com")).toBe("docs.google"); expect(groupTitle("youtube.com")).toBe("youtube"); expect(groupTitle("localhost")).toBe("localhost");
    expect(groupTitle("uidai.gov.in")).toBe("uidai"); expect(groupTitle("bbc.co.uk")).toBe("bbc"); expect(groupTitle("127.0.0.1")).toBe("127.0.0.1"); expect(groupTitle("example.in")).toBe("example");
    expect(siteOf("https://WWW.Example.COM/x")).toBe("example.com"); expect(siteOf("file:///x")).toBeNull();
  });
  it("never makes more than 20 groups in one window", () => {
    const tabs = Array.from({ length: 60 }, (_, i) => ({ id: i, windowId: 1, url: `https://s${i % 30}.test/${i}`, pinned: false }));
    expect(groupBySite(tabs)).toHaveLength(20);
  });
  it("quick switch finds open tabs by every word, title matches first", () => {
    const tabs = [{ id: 1, windowId: 1, title: "Inbox (3) - Gmail", url: "https://mail.google.com/" }, { id: 2, windowId: 2, title: "Flipkart invoice", url: "https://flipkart.com/orders" },
      { id: 3, windowId: 1, title: "Order details", url: "https://www.flipkart.com/account/orders?invoice=1" }];
    expect(findOpen(tabs, "flipkart invoice").map((h) => h.id)).toEqual([2, 3]);
    expect(findOpen(tabs, "gmail").map((h) => h.id)).toEqual([1]);
    expect(findOpen(tabs, "   ")).toEqual([]);
    expect(findOpen(tabs, "nothing here")).toEqual([]);
  });
});

describe("new messages pass the gate", () => {
  it("rest, archive, group and snooze messages are known", () => {
    for (const type of ["rest-status", "rest-set", "archive-set", "rest-now", "group-sites", "snooze-add", "snooze-list", "snooze-open", "snooze-cancel"]) expect(checkMsg({ type })?.type).toBe(type);
  });
});
