// Gentle requests: spacing with jitter, backoff on 429/5xx then stop, and the stop-at-once rules (401/403, a challenge
// page, a redirect, an answer that isn't JSON). A fake clock keeps tests instant.
import { describe, expect, it } from "vitest";
import { backoffMs, BACKOFF_MS, Control, judge, Limiter, politely, SignInNeeded, SiteBusy, SiteChallenge, SyncCancelled, SyncHttpError } from "../lib/sync/rate";
import { makeCtx } from "../lib/sync/types";
import { fakeClock } from "./fixtures/sync/clock";

const res = (status: number, headers: Record<string, string> = {}, body = "{}") => new Response(status === 204 || status === 304 ? null : body, { status, headers });

describe("Limiter", () => {
  it("spaces requests at least 2.5 s apart, stretched by at most 30%", async () => {
    for (const r of [0, 0.5, 1]) {
      const { clock, sleeps } = fakeClock(r);
      const l = new Limiter(2500, clock);
      for (let i = 0; i < 5; i++) await l.wait();
      expect(sleeps).toHaveLength(4);   // the first request goes at once
      for (const s of sleeps) { expect(s).toBeGreaterThanOrEqual(2500); expect(s).toBeLessThanOrEqual(3250); }
    }
  });
  it("Claude's 4 s gap", async () => {
    const { clock, sleeps } = fakeClock(0);
    const l = new Limiter(4000, clock);
    await l.wait(); await l.wait();
    expect(sleeps).toEqual([4000]);
  });
});

describe("backoffMs", () => {
  const c = { now: () => 0, random: () => 0.5 };
  it("waits about 1 minute, then about 5, then stops", () => {
    expect([0, 1].map((a) => backoffMs(a, null, c))).toEqual([...BACKOFF_MS]);
    expect(backoffMs(2, null, c)).toBeNull();
  });
  it("waits longer when the site's Retry-After asks (seconds or a date), and stops past 30 minutes", () => {
    expect(backoffMs(0, "120", c)).toBe(120_000);
    expect(backoffMs(0, "5", c)).toBe(60_000);   // never shorter than the schedule
    expect(backoffMs(0, new Date(600_000).toUTCString(), c)).toBe(600_000);
    expect(backoffMs(0, "99999", c)).toBeNull();
  });
});

describe("judge", () => {
  it("stops on sign-in, challenge and redirect answers", () => {
    expect(() => judge(res(401))).toThrow(SignInNeeded);
    expect(() => judge(res(403, { "content-type": "application/json" }))).toThrow(SignInNeeded);
    expect(() => judge(res(403, { "content-type": "text/html; charset=utf-8" }, "<html>"))).toThrow(SiteChallenge);
    expect(() => judge(res(200, { "cf-mitigated": "challenge" }))).toThrow(SiteChallenge);
    expect(() => judge(res(302, { location: "/login" }, ""))).toThrow(SiteChallenge);
    expect(() => judge(res(404))).toThrow(SyncHttpError);
    expect(judge(res(429))).toBe("retry");
    expect(judge(res(503))).toBe("retry");
    expect(judge(res(200))).toBe("ok");
  });
});

describe("politely", () => {
  const run = (statuses: number[], control = new Control(), retryAfter = "") => {
    const { clock, sleeps } = fakeClock();
    let n = 0;
    const waits: number[] = [];
    const p = politely(async () => res(statuses[Math.min(n++, statuses.length - 1)]!, retryAfter ? { "retry-after": retryAfter } : {}), { limiter: new Limiter(2500, clock), clock, control, onWait: (ms) => waits.push(ms) });
    return { p, sleeps, waits, calls: () => n };
  };
  it("retries a 429 after about a minute and tells the page it's waiting", async () => {
    const x = run([429, 200]);
    expect((await x.p).status).toBe(200);
    expect(x.calls()).toBe(2);
    expect(x.waits).toEqual([60_000]);
  });
  it("gives up after two waits on 5xx", async () => {
    const x = run([503]);
    await expect(x.p).rejects.toBeInstanceOf(SiteBusy);
    expect(x.calls()).toBe(3);
    expect(x.waits).toEqual([60_000, 300_000]);
  });
  it("stops at once, with no retry, on 401, 403 and a challenge page", async () => {
    for (const s of [401, 403]) {
      const x = run([s, 200]);
      await expect(x.p).rejects.toBeInstanceOf(SignInNeeded);
      expect(x.calls()).toBe(1);
    }
  });
  it("does not retry other errors", async () => {
    const x = run([404, 200]);
    await expect(x.p).rejects.toBeInstanceOf(SyncHttpError);
    expect(x.calls()).toBe(1);
  });
  it("sends nothing once cancelled", async () => {
    const control = new Control();
    control.cancel();
    const x = run([200], control);
    await expect(x.p).rejects.toBeInstanceOf(SyncCancelled);
    expect(x.calls()).toBe(0);
  });
  it("waits while paused and goes on after resume", async () => {
    const control = new Control();
    control.pause();
    const x = run([200], control);
    await new Promise((r) => setTimeout(r, 10));
    expect(x.calls()).toBe(0);
    control.resume();
    expect((await x.p).status).toBe(200);
  });
});

describe("makeCtx (one site, its own session, answers checked)", () => {
  const ctxWith = (answer: () => Response, seen: RequestInit[] = [], urls: string[] = []) => makeCtx({
    origin: "https://chatgpt.com", clock: fakeClock().clock, control: new Control(), gapMs: 2500,
    fetch: async (u, i) => { urls.push(u); seen.push(i); return answer(); },
  });
  it("sends same-origin requests with the browser's cookies, no-store, and redirects not followed", async () => {
    const seen: RequestInit[] = [], urls: string[] = [];
    const ctx = ctxWith(() => res(200, { "content-type": "application/json" }, '{"a":1}'), seen, urls);
    expect(await ctx.json("/backend-api/x")).toEqual({ a: 1 });
    expect(urls).toEqual(["https://chatgpt.com/backend-api/x"]);
    expect(seen[0]).toMatchObject({ credentials: "include", cache: "no-store", redirect: "manual" });
    expect(ctx.stats.requests).toBe(1);
  });
  it("refuses a path that leaves the site", async () => {
    const ctx = ctxWith(() => res(200));
    await expect(ctx.json("https://evil.example/x")).rejects.toThrow("other-origin");
    await expect(ctx.json("//evil.example/x")).rejects.toThrow("other-origin");
  });
  it("stops on an answer that isn't JSON or is a page", async () => {
    await expect(ctxWith(() => res(200, { "content-type": "text/html" }, "<html>Just a moment...</html>")).json("/x")).rejects.toBeInstanceOf(SiteChallenge);
    await expect(ctxWith(() => res(200, { "content-type": "text/plain" }, "hello")).json("/x")).rejects.toBeInstanceOf(SiteChallenge);
    await expect(ctxWith(() => res(200, { "content-type": "application/json" }, "{oops")).json("/x")).rejects.toBeInstanceOf(SiteChallenge);
    await expect(ctxWith(() => res(200, {}, "<!doctype html><p>sign in</p>")).text("/x")).rejects.toBeInstanceOf(SiteChallenge);
  });
  it("never mistakes a chat that mentions a captcha for a check page", async () => {
    const ctx = ctxWith(() => res(200, { "content-type": "application/json" }, JSON.stringify({ text: "how do I add a captcha? Just a moment..." })));
    expect(await ctx.json("/x")).toEqual({ text: "how do I add a captcha? Just a moment..." });
  });
});
