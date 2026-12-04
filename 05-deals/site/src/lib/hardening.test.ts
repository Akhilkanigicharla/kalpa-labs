// A371: hardening of the kit delivery path. Fake secrets, fake payloads, fake clocks, fake upstreams.
import { describe, expect, test, vi } from "vitest";
import { handleWebhook, memoryStore, validateEvent, MAX_BODY, REPLAY_WINDOW_S, type Store } from "./delivery";
import { alertAkhil, backoff, checkLink, clean, maskEmail, maskPhone, RateLimiter, retry, sameString, signLink, TimeoutError } from "./guard";

const SECRET = "test_webhook_secret_not_real";
async function sign(body: string, secret = SECRET) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(body)))].map((b) => b.toString(16).padStart(2, "0")).join("");
}
const NOW = 1_800_000_000_000; // fixed clock (ms)
const ev = (o: Record<string, unknown> = {}, top: Record<string, unknown> = {}) => JSON.stringify({ event: "payment.captured", created_at: NOW / 1000 - 60, ...top,
  payload: { payment: { entity: { id: "pay_TESTharden0001", amount: 19900, currency: "INR", email: "asha@example.com", notes: { kit: "tax-sip-2026-27", tier: "kit", consent: "yes" }, ...o } } } });
const quiet = () => { const lines: any[] = []; return { lines, log: (level: string, event: string, f: Record<string, unknown> = {}) => lines.push({ level, event, ...clean(f) }) }; };
const env = (store: Store = memoryStore(), extra = {}) => ({ RAZORPAY_WEBHOOK_SECRET: SECRET, KIT_COPY_URLS: "{}", store, ...extra });
const fast = { tries: 2, timeoutMs: 50, baseMs: 1, maxMs: 2, sleep: async () => {} };

describe("signature", () => {
  test("forged, truncated, non-hex, upper/lowercase and wrong-secret signatures", async () => {
    const b = ev(), good = await sign(b), q = quiet();
    expect((await handleWebhook(b, good.toUpperCase(), "evt_s1", env(), { now: NOW, log: q.log as any })).status).toBe(200); // hex case is not a secret
    for (const s of ["", "00", good.slice(0, 63), good + "0", "z".repeat(64), await sign(b, "wrong_secret_123"), good.replace(/.$/, (c) => (c === "0" ? "1" : "0"))])
      expect((await handleWebhook(b, s, "evt_s2", env(), { now: NOW, log: q.log as any })).status).toBe(401);
    expect(JSON.stringify(q.lines)).not.toContain(good);                     // signatures never reach the log
  });
  test("a short or missing secret refuses everything", async () => {
    const b = ev();
    expect((await handleWebhook(b, await sign(b, "short"), "e", { ...env(), RAZORPAY_WEBHOOK_SECRET: "short" }, { now: NOW })).status).toBe(401);
  });
  test("constant-time compare handles unequal lengths", () => {
    expect(sameString("abc", "abc")).toBe(true); expect(sameString("abc", "abcd")).toBe(false); expect(sameString("", "a")).toBe(false);
  });
});

describe("idempotency and replay", () => {
  test("same payment under a new event id is not delivered twice", async () => {
    const e = env(), b = ev(), s = await sign(b);
    expect((await handleWebhook(b, s, "evt_r1", e, { now: NOW })).result).toBe("delivered");
    expect((await handleWebhook(b, s, "evt_r2", e, { now: NOW })).result).toBe("duplicate");
    expect((await handleWebhook(b, s, "evt_r1", e, { now: NOW })).result).toBe("duplicate");
  });
  test("a validly signed event older than the window (or from the future) is acknowledged but delivers nothing", async () => {
    const e = env();
    const old = ev({}, { created_at: NOW / 1000 - REPLAY_WINDOW_S - 1 });
    expect(await handleWebhook(old, await sign(old), "evt_old", e, { now: NOW })).toMatchObject({ status: 200, result: "stale" });
    const fut = ev({}, { created_at: NOW / 1000 + 3600 });
    expect((await handleWebhook(fut, await sign(fut), "evt_fut", e, { now: NOW })).result).toBe("stale");
    expect(await e.store.get("pay:pay_TESTharden0001")).toBeNull();
  });
  test("dedupe keys get a 7-day expiry (longer than the replay window)", async () => {
    const puts: any[] = []; const m = memoryStore();
    const st: Store = { get: m.get, put: async (k, v, o) => { puts.push([k, o]); return m.put(k, v); } };
    const b = ev(); await handleWebhook(b, await sign(b), "evt_ttl", env(st), { now: NOW });
    expect(puts.find(([k]) => k === "evt:evt_ttl")[1].expirationTtl).toBeGreaterThan(REPLAY_WINDOW_S);
  });
});

describe("input validation", () => {
  test("oversized body → 413 before the signature is even computed", async () => {
    const b = ev({ description: "x".repeat(MAX_BODY) });
    expect((await handleWebhook(b, await sign(b), "e", env(), { now: NOW })).status).toBe(413);
  });
  test.each([
    [{ id: "pay_<script>" }], [{ id: 42 }], [{ amount: -1 }], [{ amount: 1.5 }], [{ amount: "19900" }], [{ amount: 1e12 }], [{ currency: "inr" }],
    [{ email: "a".repeat(300) }], [{ notes: Object.fromEntries(Array.from({ length: 16 }, (_, i) => [`k${i}`, "v"])) }], [{ notes: { kit: { nested: 1 } } }],
    [{ description: "d".repeat(3000) }],
  ])("schema rejects %j with 400 and stores nothing", async (bad) => {
    const e = env(), b = ev(bad);
    expect((await handleWebhook(b, await sign(b), "evt_v", e, { now: NOW })).status).toBe(400);
    expect(await e.store.get("evt:evt_v")).toBeNull();
  });
  test("weird but signed JSON shapes", () => {
    expect(validateEvent(null)).toBeTruthy(); expect(validateEvent([])).toBeTruthy(); expect(validateEvent({ event: "x".repeat(70) })).toBeTruthy();
    expect(validateEvent({ event: "refund.created" })).toBeNull();
  });
  test("a bad event id header is refused", async () => {
    const b = ev(); expect((await handleWebhook(b, await sign(b), "evt\n../x", env(), { now: NOW })).status).toBe(400);
  });
  test("notes.kit = __proto__ cannot pick a product", async () => {
    const e = env(), b = ev({ notes: { kit: "__proto__", consent: "yes" } });
    expect((await handleWebhook(b, await sign(b), "evt_p", e, { now: NOW })).result).toBe("review");
  });
});

describe("A175 consent tick", () => {
  test("no '18+ or parent/guardian consents' tick → held for review, never delivered", async () => {
    for (const notes of [{ kit: "tax-sip-2026-27", tier: "kit" }, { kit: "tax-sip-2026-27", tier: "kit", consent: "no" }, { kit: "tax-sip-2026-27", tier: "kit", consent: "" }]) {
      const e = env(), b = ev({ notes });
      expect((await handleWebhook(b, await sign(b), "evt_c", e, { now: NOW })).result).toBe("review");
      expect(JSON.parse((await e.store.get("pay:pay_TESTharden0001"))!).reason).toMatch(/consent/);
    }
  });
});

describe("dead-letter + alerts", () => {
  test("a review order lands in dlq: with a masked email and alerts Akhil's private chat only", async () => {
    const sent: any[] = []; const fetchFn = (async (url: string, init: any) => { sent.push({ url, body: JSON.parse(init.body) }); return new Response("{}", { status: 200 }); }) as any;
    const e = env(memoryStore(), { ALERT_BOT_TOKEN: "123:FAKE", ALERT_CHAT_ID: "424242" }), b = ev({ amount: 100 });
    expect((await handleWebhook(b, await sign(b), "evt_d", e, { now: NOW, fetchFn })).result).toBe("review");
    const d = JSON.parse((await e.store.get("dlq:pay_TESTharden0001"))!);
    expect(d.email).toBe("a***@example.com"); expect(sent).toHaveLength(1); expect(sent[0].body.chat_id).toBe("424242");
    expect(sent[0].body.text).not.toContain("asha@");
  });
  test("group or channel chat ids are refused; missing config skips", async () => {
    const f = vi.fn();
    expect(await alertAkhil({ ALERT_BOT_TOKEN: "t", ALERT_CHAT_ID: "-100123" }, "x", f as any)).toBe("skipped");
    expect(await alertAkhil({}, "x", f as any)).toBe("skipped"); expect(f).not.toHaveBeenCalled();
  });
  test("Telegram 5xx is retried with backoff, then gives up without throwing", async () => {
    let n = 0; const f = (async () => { n++; return new Response("", { status: 502 }); }) as any;
    expect(await alertAkhil({ ALERT_BOT_TOKEN: "t", ALERT_CHAT_ID: "424242" }, "x", f, fast)).toBe("failed"); expect(n).toBe(2);
  });
});

describe("slow or failing upstream (KV)", () => {
  test("a hanging store → 503 with Retry-After and error id inside the deadline, nothing half-written", async () => {
    const hang: Store = { get: () => new Promise(() => {}), put: () => new Promise(() => {}) };
    const t0 = Date.now(); const q = quiet(); const b = ev();
    const r = await handleWebhook(b, await sign(b), "evt_slow", env(hang), { now: NOW, retry: fast, deadlineMs: 500, log: q.log as any });
    expect(r.status).toBe(503); expect(r.retryAfter).toBe(60); expect(r.errorId).toMatch(/^[0-9a-f]{12}$/);
    expect(Date.now() - t0).toBeLessThan(1500);
    expect(q.lines.at(-1)).toMatchObject({ level: "error", event: "webhook.failed" });
  });
  test("one transient KV error is retried and the order still goes through", async () => {
    const m = memoryStore(); let fails = 1;
    const flaky: Store = { get: async (k) => { if (fails-- > 0) throw new Error("kv 500"); return m.get(k); }, put: m.put };
    const b = ev(); expect((await handleWebhook(b, await sign(b), "evt_f", env(flaky), { now: NOW, retry: fast })).result).toBe("delivered");
  });
  test("whole-request deadline holds even when each call is just under its own timeout", async () => {
    const slow: Store = { get: () => new Promise((r) => setTimeout(() => r(null), 40)), put: () => new Promise((r) => setTimeout(r, 40)) };
    const b = ev(); const r = await handleWebhook(b, await sign(b), "evt_dl", env(slow), { now: NOW, retry: { ...fast, timeoutMs: 45 }, deadlineMs: 60, log: quiet().log as any });
    expect(r.status).toBe(503);
  });
});

describe("guards", () => {
  test("retry: exponential backoff with full jitter stays inside the cap", () => {
    expect(backoff(1, 100, 1000, () => 0.999)).toBeLessThan(100); expect(backoff(5, 100, 1000, () => 0.999)).toBeLessThan(1000);
    expect(backoff(3, 100, 1000, () => 0)).toBe(0);
  });
  test("retry: timeout error after the last try", async () => {
    await expect(retry(() => new Promise(() => {}), fast)).rejects.toBeInstanceOf(TimeoutError);
  });
  test("rate limiter: window resets, Retry-After counts down, memory is bounded", () => {
    const l = new RateLimiter(3);
    expect(l.take("a", 2, 1000, 0).ok).toBe(true); expect(l.take("a", 2, 1000, 1).ok).toBe(true);
    expect(l.take("a", 2, 1000, 2)).toEqual({ ok: false, retryAfter: 1 }); expect(l.take("a", 2, 1000, 1000).ok).toBe(true);
    for (const k of ["b", "c", "d", "e"]) l.take(k, 1, 1000, 1000);
    expect(l.size).toBeLessThanOrEqual(3);
  });
  test("logs mask email and phone, and drop secrets/signatures/bodies", () => {
    expect(maskEmail("asha@example.com")).toBe("a***@example.com"); expect(maskPhone("+91 98000 00001")).toBe("******01");
    const c = clean({ email: "x@y.in", phone: "+919800000001", signature: "abc", RAZORPAY_WEBHOOK_SECRET: "s", body: "{}", note: "mail ravi@example.com or +91 9800000001" });
    expect(c).toEqual({ email: "x***@y.in", phone: "******01", note: "mail r***@example.com or ******01" });
  });
  test("signed links: valid, tampered, other payment, expired, too-long-lived", async () => {
    const e = { RAZORPAY_WEBHOOK_SECRET: SECRET };
    const u = new URL("https://x" + (await signLink("/api/kit-guide", "pay_TESTlink00001", e, NOW))!);
    const [p, exp, sig] = ["p", "exp", "sig"].map((k) => u.searchParams.get(k)!);
    expect(await checkLink("/api/kit-guide", p, exp, sig, e, NOW)).toBe("ok");
    expect(await checkLink("/api/kit-guide", "pay_TESTother0001", exp, sig, e, NOW)).toBe("bad");
    expect(await checkLink("/api/kit-guide", p, String(Number(exp) + 1), sig, e, NOW)).toBe("bad");
    expect(await checkLink("/api/kit-guide", p, exp, sig, e, NOW + 16 * 60_000)).toBe("expired");
    expect(await checkLink("/api/kit-guide", p, exp, sig, { RAZORPAY_WEBHOOK_SECRET: "another_secret_x" }, NOW)).toBe("bad");
    // the link key is not the webhook key: a webhook-style HMAC of the link text does not verify
    const naive = await sign(`/api/kit-guide|${p}|${exp}`);
    expect(await checkLink("/api/kit-guide", p, exp, naive, e, NOW)).toBe("bad");
  });
});
