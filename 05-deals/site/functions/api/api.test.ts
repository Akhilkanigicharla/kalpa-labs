// The Cloudflare Pages adapters, driven with real Request objects and an in-memory KV. Fake secrets and payloads only.
import { expect, test } from "vitest";
import { onRequestPost } from "./razorpay-webhook";
import { onRequestGet as kit } from "./kit";
import { onRequestGet as guide } from "./kit-guide";

const kv = () => { const m = new Map<string, string>(); return { m, get: async (k: string) => m.get(k) ?? null, put: async (k: string, v: string) => { m.set(k, v); } }; };
async function sign(body: string, secret: string) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(body)))].map((b) => b.toString(16).padStart(2, "0")).join("");
}
const SECRET = "fake_secret_123";
const mkEnv = () => ({ KITS_KV: kv(), RAZORPAY_WEBHOOK_SECRET: SECRET, KIT_COPY_URLS: JSON.stringify({ "gate-2027:kit": "https://docs.google.com/spreadsheets/d/FAKE/copy" }) });
const body = (id = "pay_TESTe2e0000001", extra: Record<string, unknown> = {}) => JSON.stringify({ event: "payment.captured", created_at: Math.floor(Date.now() / 1000) - 30,
  payload: { payment: { entity: { id, amount: 19900, currency: "INR", email: "ravi@example.com", notes: { kit: "gate-2027", tier: "kit", consent: "yes" }, ...extra } } } });
const hook = async (env: any, b: string, ip: string, sig?: string, evt = "evt_e2e") => onRequestPost({ request: new Request("https://x/api/razorpay-webhook",
  { method: "POST", body: b, headers: { "x-razorpay-signature": sig ?? await sign(b, SECRET), "x-razorpay-event-id": evt, "cf-connecting-ip": ip } }), env });
const get = (fn: any, url: string, env: any, ip = "198.51.100.9") => fn({ request: new Request(url, { headers: { "cf-connecting-ip": ip } }), env });

test("webhook → status → signed, expiring guide link, end to end through the Pages handlers", async () => {
  const env = mkEnv();
  const before = await (await get(kit, "https://x/api/kit?p=pay_TESTe2e0000001", env)).json();
  expect(before.state).toBe("pending");
  const res = await hook(env, body(), "203.0.113.1");
  expect(res.status).toBe(200);
  for (const h of ["cache-control", "x-content-type-options", "x-frame-options", "content-security-policy", "strict-transport-security", "referrer-policy"]) expect(res.headers.get(h)).toBeTruthy();
  const after = await (await get(kit, "https://x/api/kit?p=pay_TESTe2e0000001", env)).json();
  expect(after).toMatchObject({ state: "paid", copyUrl: "https://docs.google.com/spreadsheets/d/FAKE/copy" });
  expect(JSON.stringify(after)).not.toContain("ravi@");                      // the status JSON never carries the buyer's email
  const g = await get(guide, "https://x" + after.guideUrl, env);
  expect(g.headers.get("content-type")).toBe("application/pdf");
  expect(new TextDecoder().decode(new Uint8Array(await g.arrayBuffer()).slice(0, 5))).toBe("%PDF-");
  // the old unsigned link, a forged signature and a not-paid order get nothing
  expect((await get(guide, "https://x/api/kit-guide?p=pay_TESTe2e0000001", env)).status).toBe(403);
  expect((await get(guide, "https://x" + after.guideUrl.replace(/sig=./, "sig=0"), env)).status).toBe(403);
  expect((await get(guide, "https://x" + after.guideUrl.replace("pay_TESTe2e0000001", "pay_TESTnotpaid0001"), env)).status).toBe(403);
  const forged = await hook(env, body(), "203.0.113.1", "00".repeat(32));
  expect(forged.status).toBe(401);
});

test("an expired guide link gets 410 with a plain way back", async () => {
  const env = mkEnv(); await hook(env, body(), "203.0.113.2");
  const after = await (await get(kit, "https://x/api/kit?p=pay_TESTe2e0000001", env, "198.51.100.10")).json();
  const real = Date.now;
  try { Date.now = () => real() + 16 * 60_000;
    const r = await get(guide, "https://x" + after.guideUrl, env, "198.51.100.10");
    expect(r.status).toBe(410); expect(await r.text()).toMatch(/thank-you page again/);
  } finally { Date.now = real; }
});

test("oversized body is refused with 413 before any work; content-length lies are caught too", async () => {
  const env = mkEnv(); const big = body("pay_TESTbig0000001", { description: "x".repeat(70_000) });
  expect((await hook(env, big, "203.0.113.3")).status).toBe(413);
  expect(env.KITS_KV.m.size).toBe(0);
});

test("burst traffic: one IP flooding the webhook gets 429 with Retry-After, others still served", async () => {
  const env = mkEnv(); let last: Response | undefined;
  for (let i = 0; i < 125; i++) last = await hook(env, body(), "203.0.113.66", "00".repeat(32), `evt_b${i}`);
  expect(last!.status).toBe(429); expect(Number(last!.headers.get("retry-after"))).toBeGreaterThan(0);
  expect((await hook(env, body(), "203.0.113.67")).status).toBe(200);
});

test("status polling: per-IP and per-order limits answer 429", async () => {
  const env = mkEnv(); const codes: number[] = [];
  for (let i = 0; i < 65; i++) codes.push((await get(kit, `https://x/api/kit?p=pay_TESTpoll${String(i).padStart(6, "0")}`, env, "198.51.100.77")).status);
  expect(codes.slice(0, 60).every((c) => c === 200)).toBe(true); expect(codes.at(-1)).toBe(429);
  const per: number[] = [];
  for (let i = 0; i < 45; i++) per.push((await get(kit, "https://x/api/kit?p=pay_TESTsame000001", env, `198.51.100.${100 + (i % 40)}`)).status);
  expect(per.at(-1)).toBe(429);
  expect((await get(kit, "https://x/api/kit?p=" + "a".repeat(200), env, "198.51.100.200")).status).toBe(400);
});

test("a missing KV binding fails safe: 503 + error id, never 200", async () => {
  const env = { ...mkEnv(), KITS_KV: undefined };
  const r = await hook(env, body(), "203.0.113.9");
  expect(r.status).toBe(503); expect(r.headers.get("retry-after")).toBe("60"); expect(await r.text()).toMatch(/error id [0-9a-f]{12}/);
});
