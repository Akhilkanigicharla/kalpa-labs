// v0.4 (4 Dec 2026): favicon strip, starred sessions, "Open here" restore, message gate for the new types.
import { describe, expect, it } from "vitest";
import { parseBackup, toBackup } from "../lib/backup";
import { restore, type Br } from "../lib/capture";
import { checkMsg } from "../lib/messages";
import { iconUrls, type Session } from "../lib/model";

const tab = (url: string) => ({ url, title: url });
const session = (windows: string[][], extra: Partial<Session> = {}): Session =>
  ({ id: "s1", name: "Test", kind: "manual", createdAt: 1, windows: windows.map((w) => ({ tabs: w.map(tab), groups: [] })), ...extra });

describe("favicon strip (iconUrls)", () => {
  it("takes one page per site, skips addresses that can't be reopened, stops at the limit", () => {
    const s = session([["javascript:alert(1)", "https://a.test/1", "https://a.test/2", "file:///etc/passwd", "https://b.test"], ["https://c.test", "https://d.test", "https://e.test"]]);
    expect(iconUrls(s)).toEqual(["https://a.test/1", "https://b.test", "https://c.test", "https://d.test"]);
    expect(iconUrls(s, 2)).toEqual(["https://a.test/1", "https://b.test"]);
    expect(iconUrls(session([["chrome://settings"]]))).toEqual([]);
  });
});

describe("starred sessions survive a backup file", () => {
  it("keeps starred: true, and never invents it", () => {
    const back = parseBackup(JSON.stringify(toBackup([session([["https://a.test"]], { starred: true }), session([["https://b.test"]], { id: "s2" })], 1)));
    expect(back.sessions.map((s) => s.starred)).toEqual([true, undefined]);
  });
  it("ignores a non-boolean starred value", () => {
    const raw = JSON.parse(JSON.stringify(toBackup([session([["https://a.test"]])], 1)));
    raw.sessions[0].starred = "yes";
    expect(parseBackup(JSON.stringify(raw)).sessions[0]!.starred).toBeUndefined();
  });
});

describe("restore: Open here", () => {
  function fake() {
    const made: { windowId: number; url: string; active?: boolean }[] = []; let next = 100; let win = 500;
    const br = {
      windows: { create: async ({ url }: { url: string }) => { const id = win++; made.push({ windowId: id, url }); return { id, tabs: [{ id: next++ }] }; } },
      tabs: {
        create: async ({ windowId, url, active }: { windowId: number; url: string; active?: boolean }) => { made.push({ windowId, url, active }); return { id: next++ }; },
        update: async () => ({}), group: async () => 1,
      },
      tabGroups: { update: async () => ({}) },
    };
    return { br: br as unknown as Br, made };
  }
  it("puts the first window's tabs in the current window and opens the others as new windows", async () => {
    const { br, made } = fake();
    const r = await restore(br, session([["https://a.test", "https://b.test"], ["https://c.test"]]), 0, false, [], false, 7);
    expect(r.tabs).toBe(3);
    expect(made.slice(0, 2).map((m) => m.windowId)).toEqual([7, 7]);
    expect(made[0]!.active).toBe(true);
    expect(made[2]!.windowId).toBe(500);
  });
  it("without a window id it still opens new windows (old behaviour)", async () => {
    const { br, made } = fake();
    await restore(br, session([["https://a.test"]]), 0, false, []);
    expect(made[0]!.windowId).toBe(500);
  });
});

describe("message gate knows the v0.4 types", () => {
  it("accepts star and save-close, still refuses unknown types", () => {
    expect(checkMsg({ type: "star", id: "x" })).toEqual({ type: "star", id: "x" });
    expect(checkMsg({ type: "save-close", scope: "window" })).toEqual({ type: "save-close", scope: "window" });
    expect(checkMsg({ type: "close-everything" })).toBeNull();
  });
});
