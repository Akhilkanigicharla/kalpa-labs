// A whole account-sync run, with a stand-in site and storage: the gate (nothing is sent without the person's yes and an
// allowed policy), incremental runs, no second read of chats an export file brought in, the daily cap, and the stops.
import { describe, expect, it } from "vitest";
import type { Imported } from "../lib/import-base";
import { makeMsg } from "../lib/model";
import { readKnown, startSync } from "../lib/sync/content-host";
import { runSync, STOP_AFTER_KNOWN, upToDate } from "../lib/sync/run";
import { type Area, DAILY_CAP, gate, NOTICE_VERSION, type SyncStore, turnOn, utcDay } from "../lib/sync/store";
import { type Connector, makeCtx } from "../lib/sync/types";
import { Control } from "../lib/sync/rate";
import { BUNDLED, mergePolicy, policyFrom } from "../lib/sync-policy";
import { fakeClock } from "./fixtures/sync/clock";
import { chatgptConv, chatgptList } from "./fixtures/sync/sites";

const T = 1_766_000_000;
const memArea = (init: Record<string, unknown> = {}) => {
  const data: Record<string, unknown> = structuredClone(init);
  const area: Area = { get: async (k) => Object.fromEntries((Array.isArray(k) ? k : [k]).filter((x) => x in data).map((x) => [x, structuredClone(data[x])])), set: async (o) => { Object.assign(data, structuredClone(o)); } };
  return { area, data };
};
const json = (v: unknown) => new Response(JSON.stringify(v), { status: 200, headers: { "content-type": "application/json" } });
const accepted = (extra: Partial<SyncStore> = {}): Record<string, unknown> => ({ consent: true, "sync.on": ["chatgpt"], "sync.accept": { chatgpt: { at: 1, v: NOTICE_VERSION } }, ...extra });

/** A stand-in chatgpt.com with `chats` (id -> updated seconds). `fail` answers one path with a given response. */
function site(chats: Record<string, number>, fail?: { path: string; res: () => Response }) {
  const paths: string[] = [];
  const fetch = async (u: string) => {
    const p = new URL(u);
    const path = p.pathname + p.search;
    paths.push(path);
    if (fail && path.startsWith(fail.path)) return fail.res();
    if (path === "/api/auth/session") return json({ accessToken: "t" });
    if (p.pathname === "/backend-api/conversations") {
      const list = Object.entries(chats).sort((a, b) => b[1] - a[1]).map(([id, at]) => ({ id, at }));
      const off = Number(p.searchParams.get("offset")), lim = Number(p.searchParams.get("limit"));
      return json(chatgptList(list.slice(off, off + lim), list.length));
    }
    const id = decodeURIComponent(p.pathname.split("/").pop()!);
    return json(chatgptConv(id, chats[id]!));
  };
  return { fetch, paths, reads: () => paths.filter((x) => x.startsWith("/backend-api/conversation/")).map((x) => x.split("/").pop()) };
}
function host(area: Area, s: ReturnType<typeof site>, clock = fakeClock(0.5, T * 1000).clock) {
  const saved: Imported[] = [], sent: { type: string; [k: string]: unknown }[] = [];
  const deps = { fetch: s.fetch, clock, area, origin: "https://chatgpt.com", doc: null, local: null,
    send: async (m: unknown) => { const x = m as { type: string; chats?: Imported[] }; sent.push(x); if (x.type === "sync:save") { saved.push(...x.chats!); return { ok: true }; } return null; } };
  return { deps, saved, sent };
}

describe("gate: no sync without the person's yes and an allowed policy", () => {
  const now = T * 1000;
  it("needs consent, the policy, the accepted notice (current wording) and the switch", () => {
    expect(gate("chatgpt", {}, now)).toEqual({ ok: false, why: "no-consent" });
    expect(gate("perplexity", accepted() as SyncStore, now)).toEqual({ ok: false, why: "off-by-us" });
    expect(gate("chatgpt", { ...accepted(), "sync.accept": {} } as SyncStore, now)).toEqual({ ok: false, why: "not-accepted" });
    expect(gate("chatgpt", { ...accepted(), "sync.accept": { chatgpt: { at: 1, v: NOTICE_VERSION - 1 } } } as SyncStore, now).ok).toBe(false);
    expect(gate("chatgpt", { ...accepted(), "sync.on": [] } as SyncStore, now)).toEqual({ ok: false, why: "switched-off" });
    expect(gate("chatgpt", accepted() as SyncStore, now)).toEqual({ ok: true, gapMs: 2500, budget: DAILY_CAP });
  });
  it("a remote list that turns the site off closes the gate", () => {
    const cache = { fetchedAt: now, goodAt: now, remote: { version: 2, sites: { chatgpt: { allowed: false } } } };
    expect(gate("chatgpt", { ...accepted(), "sync.policy": cache } as SyncStore, now)).toEqual({ ok: false, why: "off-by-us" });
  });
  it("turnOn refuses without an accepted notice or when the policy says no, and records the date it was accepted", async () => {
    const { area, data } = memArea({ consent: true });
    expect(await turnOn("chatgpt", false, policyFrom(undefined), now, area)).toBe(false);
    expect(await turnOn("copilot", true, policyFrom(undefined), now, area)).toBe(false);
    expect(await turnOn("claude", true, mergePolicy(BUNDLED, { version: 2, sites: {} }), now, area)).toBe(false);
    expect(await turnOn("chatgpt", true, policyFrom(undefined), now, area)).toBe(true);
    expect(data["sync.accept"]).toEqual({ chatgpt: { at: now, v: NOTICE_VERSION } });
    expect(data["sync.on"]).toEqual(["chatgpt"]);
  });
  it("sends not one request when the gate is closed", async () => {
    for (const init of [{}, { consent: true }, accepted({ "sync.on": [] }), { ...accepted(), "sync.accept": {} }]) {
      const s = site({ a: T });
      const { deps } = host(memArea(init).area, s);
      expect((await startSync("chatgpt", {}, deps)).started).toBe(false);
      expect(s.paths).toEqual([]);
    }
  });
});

describe("a whole run on a stand-in ChatGPT", () => {
  it("first run reads every chat, saves them, and records what it read", async () => {
    const { area, data } = memArea(accepted());
    const s = site({ a: T, b: T - 10, c: T - 20 });
    const h = host(area, s);
    const r = await startSync("chatgpt", {}, h.deps);
    await r.done;
    expect(h.saved.map((c) => c.siteChatId).sort()).toEqual(["a", "b", "c"]);
    expect(data["sync.seen.chatgpt"]).toEqual({ a: T * 1000, b: (T - 10) * 1000, c: (T - 20) * 1000 });
    expect(data["sync.runs"]).toMatchObject({ chatgpt: { status: "ok", complete: true, readToday: 3, day: utcDay(T * 1000) } });
    expect(h.sent.find((m) => m.type === "sync:done")).toMatchObject({ status: "ok", requests: 5 });
    expect(JSON.stringify(data)).not.toContain('"t"');   // the session token is never stored
    // progress n of N reached the vault, and the last word came after the run was recorded
    expect(h.sent.filter((m) => m.type === "sync:progress").at(-1)).toMatchObject({ phase: "done", done: 3, total: 3, saved: 3 });
  });
  it("the next run reads only what changed, and skips chats an export file already brought in", async () => {
    const { area } = memArea(accepted());
    const first = host(area, site({ a: T, b: T - 10 }));
    await (await startSync("chatgpt", {}, first.deps)).done;
    const s = site({ a: T + 50, b: T - 10, c: T - 30, d: T - 40 });
    const h = host(area, s);
    // "d" came in from an export file with the same change time: no need to read it again
    await (await startSync("chatgpt", { d: (T - 40) * 1000, junk: Number.NaN as unknown as number }, h.deps)).done;
    expect(s.reads().sort()).toEqual(["a", "c"]);
  });
  it("a check page stops the run at once and keeps what was saved; a sign-in answer says so", async () => {
    const { area, data } = memArea(accepted());
    const s = site({ a: T, b: T - 10, c: T - 20 }, { path: "/backend-api/conversation/b", res: () => new Response("<html>Just a moment...</html>", { status: 403, headers: { "content-type": "text/html" } }) });
    const h = host(area, s);
    await (await startSync("chatgpt", {}, h.deps)).done;
    expect(s.reads()).toEqual(["a", "b"]);
    expect(data["sync.runs"]).toMatchObject({ chatgpt: { status: "challenge", complete: false } });
    expect(h.saved.map((c) => c.siteChatId)).toEqual(["a"]);
    const s2 = site({ a: T }, { path: "/api/auth/session", res: () => new Response("{}", { status: 401, headers: { "content-type": "application/json" } }) });
    await (await startSync("chatgpt", {}, host(memArea(accepted()).area, s2).deps)).done;
    expect(s2.paths).toEqual(["/api/auth/session"]);
  });
  it("a 429 waits about a minute, then goes on", async () => {
    let n = 0;
    const s = site({ a: T }, { path: "/backend-api/conversation/a", res: () => (n++ ? json(chatgptConv("a", T)) : new Response("{}", { status: 429 })) });
    const { area, data } = memArea(accepted());
    const fc = fakeClock(0.5, T * 1000);
    const h = host(area, s, fc.clock);
    await (await startSync("chatgpt", {}, h.deps)).done;
    expect(fc.sleeps).toContain(60_000);
    expect(h.sent.some((m) => m.type === "sync:progress" && m.phase === "waiting")).toBe(true);
    expect(data["sync.runs"]).toMatchObject({ chatgpt: { status: "ok" } });
  });
  it("reads at most the day's cap, then says the rest comes tomorrow", async () => {
    const chats = Object.fromEntries(Array.from({ length: 12 }, (_, i) => [`k${i}`, T - i]));
    const { area, data } = memArea(accepted({ "sync.runs": { chatgpt: { day: utcDay(T * 1000), readToday: DAILY_CAP - 5 } } }));
    const s = site(chats);
    await (await startSync("chatgpt", {}, host(area, s).deps)).done;
    expect(s.reads()).toHaveLength(5);
    expect(data["sync.runs"]).toMatchObject({ chatgpt: { status: "partial", complete: false, readToday: DAILY_CAP } });
    expect((await startSync("chatgpt", {}, host(area, site(chats)).deps)).why).toBe("daily-cap");
  });
});

describe("runSync details", () => {
  const conn = (pages: { id: string; updatedAt: number }[][]): Connector & { listed: () => number } => {
    let listed = 0;
    return { site: "chatgpt", verified: true, newestFirst: true, listed: () => listed,
      async *list() { for (const p of pages) { listed++; yield p.map((x) => ({ ...x, title: x.id })); } },
      async read(_ctx, it) { return { site: "chatgpt", siteChatId: it.id, title: it.title, url: "", createdAt: 1, updatedAt: it.updatedAt, messages: [makeMsg("user", "hi")] }; } };
  };
  const ctx = makeCtx({ origin: "https://chatgpt.com", fetch: async () => json({}), clock: fakeClock().clock, control: new Control(), gapMs: 2500 });
  it("up to date means read before or in the vault, and not changed since", () => {
    expect(upToDate({ id: "a", title: "", updatedAt: 5 }, { a: 5 }, {})).toBe(true);
    expect(upToDate({ id: "a", title: "", updatedAt: 6 }, { a: 5 }, {})).toBe(false);
    expect(upToDate({ id: "a", title: "", updatedAt: 6 }, {}, { a: 9 })).toBe(true);
    expect(upToDate({ id: "a", title: "", updatedAt: 0 }, {}, {})).toBe(false);
  });
  it("stops listing early only when the run before read everything", async () => {
    const known = Object.fromEntries(Array.from({ length: 60 }, (_, i) => [`k${i}`, 10]));
    const pages = [Array.from({ length: 30 }, (_, i) => ({ id: `k${i}`, updatedAt: 10 })), Array.from({ length: 30 }, (_, i) => ({ id: `k${i + 30}`, updatedAt: 10 })), [{ id: "old-unread", updatedAt: 1 }]];
    const c1 = conn(pages);
    const r1 = await runSync({ connector: c1, ctx, seen: known, earlyStop: true, save: async () => {} });
    expect(c1.listed()).toBe(1);
    expect(r1).toMatchObject({ status: "ok", complete: true, skipped: STOP_AFTER_KNOWN });
    const c2 = conn(pages);
    const r2 = await runSync({ connector: c2, ctx, seen: known, earlyStop: false, save: async () => {} });
    expect(c2.listed()).toBe(3);
    expect(r2.read).toBe(1);
  });
  it("reads a chat listed twice only once", async () => {
    const r = await runSync({ connector: conn([[{ id: "a", updatedAt: 2 }], [{ id: "a", updatedAt: 2 }]]), ctx, seen: {}, save: async () => {} });
    expect(r.read).toBe(1);
  });
  it("readKnown keeps only well-formed entries", () => {
    expect(readKnown({ a: 1, b: "x", c: -1, d: Number.POSITIVE_INFINITY, ["e".repeat(201)]: 1 })).toEqual({ a: 1 });
    expect(readKnown([1, 2])).toEqual({});
    expect(readKnown(null)).toEqual({});
  });
});
