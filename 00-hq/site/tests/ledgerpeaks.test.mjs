// Ledger Peaks server functions (netlify/functions/_ledgerpeaks/core.mjs): the live price table and the paid audit pack.
// Run: node --test 00-hq/site/tests/ledgerpeaks.test.mjs   (no network: price sources and Razorpay are faked)
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { prices, packFor, CACHE_MS, MAX_BODY } from "../netlify/functions/_ledgerpeaks/core.mjs";
import { product, unlockSig } from "../netlify/functions/_apps/pay-core.mjs";
import { endSale } from "../netlify/functions/_apps/sales.mjs";
import { pack, NOTICE, CONTROLS } from "../../../06-finops/src/pack/content.mjs";

const UK = "k".repeat(40);
const env = { APP_UNLOCK_SECRET: UK, RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret" };
let n = 0;
const ip = () => `10.9.0.${++n}`;
const FX = (p) => readFileSync(new URL(`../../../06-finops/tests/fixtures/feed/${p}`, import.meta.url), "utf8");
const noNet = async () => new Response("{}", { status: 503 });

function memStore() {
  const m = new Map();
  return { m, get: async (k, o) => (m.has(k) ? (o && o.type === "json" ? JSON.parse(m.get(k)) : m.get(k)) : null),
    setJSON: async (k, v) => { m.set(k, JSON.stringify(v)); }, set: async (k, v) => { m.set(k, String(v)); } };
}
function sources({ litellm = FX("litellm_min.json"), openrouter = FX("openrouter_min.json") } = {}) {
  const f = async (url) => {
    f.calls++;
    const body = url.includes("litellm") ? litellm : openrouter;
    return body === null ? new Response("down", { status: 502 }) : new Response(body, { status: 200 });
  };
  f.calls = 0;
  return f;
}
const get = () => new Request("https://x/ledger-peaks/api/prices");
const postPack = (body, headers = {}) => new Request("https://x/ledger-peaks/api/pack", { method: "POST",
  headers: { "content-type": "application/json", ...headers }, body: typeof body === "string" ? body : JSON.stringify(body) });
const unlock = (item = "ledgerpeaks", pid = "pay_LP12345678") => { const u = { item, pid, exp: 0 }; return { ...u, sig: unlockSig(u, UK) }; };

test("catalog: ₹4,999 and $299 audit pack, off sale until Akhil's go, one unlock for both", () => {
  const a = product("ledgerpeaks-in"), b = product("ledgerpeaks-intl");
  assert.equal(a.amount, 499900); assert.equal(a.currency, "INR"); assert.equal(a.on_sale, false, "off sale until a test order works (Akhil, 31 Dec 2026)");
  assert.equal(b.amount, 29900); assert.equal(b.currency, "USD"); assert.equal(b.on_sale, false);
  assert.equal(a.unlocks, "ledgerpeaks"); assert.equal(b.unlocks, "ledgerpeaks");
  assert.equal(a.days, 0);
  for (const p of [a, b]) {
    assert.match(p.what, /not a certification/);
    assert.doesNotMatch(p.what, /\bcompliant\b|\bcertified\b/i);
  }
});

test("prices: builds from both live sources, dated, cached in Blobs; second call reads the cache", async () => {
  const store = memStore(), f = sources(), now = Date.parse("2026-12-24T06:00:00Z");
  const r = await prices(get(), { ip: ip(), store, fetchImpl: f, now });
  assert.equal(r.status, 200);
  assert.match(r.headers.get("cache-control"), /max-age=900/);
  const t = await r.json();
  assert.equal(t.as_of, "2026-12-24T06:00:00.000Z");
  assert.ok(t.m["gpt-4o"] && t.m["openrouter|claude-3-5-haiku"]);
  assert.equal(f.calls, 2);
  const again = await prices(get(), { ip: ip(), store, fetchImpl: f, now: now + 60_000 });
  assert.equal(again.status, 200);
  assert.equal(f.calls, 2, "fresh cache: no new fetch");
  await prices(get(), { ip: ip(), store, fetchImpl: f, now: now + CACHE_MS + 1 });
  assert.equal(f.calls, 4, "stale after 12 h: refetched");
});

test("prices: both sources down with a cached table serves the cache; with none, a clear 503", async () => {
  const store = memStore(), now = Date.parse("2026-12-24T06:00:00Z");
  await prices(get(), { ip: ip(), store, fetchImpl: sources(), now });
  const r = await prices(get(), { ip: ip(), store, fetchImpl: sources({ litellm: null, openrouter: null }), now: now + CACHE_MS + 1 });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).as_of, "2026-12-24T06:00:00.000Z");
  const none = await prices(get(), { ip: ip(), store: memStore(), fetchImpl: sources({ litellm: null, openrouter: null }), now });
  assert.equal(none.status, 503);
  assert.match((await none.json()).error, /dated copy/);
});

test("prices: a source that suddenly lists under half the models never replaces a good table", async () => {
  const store = memStore(), now = Date.parse("2026-12-24T06:00:00Z");
  await prices(get(), { ip: ip(), store, fetchImpl: sources(), now });
  const before = Object.keys(JSON.parse(store.m.get("prices:v1")).m).length;
  const r = await prices(get(), { ip: ip(), store, fetchImpl: sources({ litellm: "{}", openrouter: '{"data":[]}' }), now: now + CACHE_MS + 1 });
  assert.equal(Object.keys((await r.json()).m).length, before);
});

test("prices: GET only, junk JSON from a source is ignored, rate limit answers 429", async () => {
  assert.equal((await prices(new Request("https://x/", { method: "POST" }), { ip: ip() })).status, 405);
  const r = await prices(get(), { ip: ip(), store: memStore(), fetchImpl: sources({ litellm: "not json", openrouter: FX("openrouter_min.json") }) });
  assert.equal(r.status, 200);
  const one = ip();
  let last;
  for (let i = 0; i < 70; i++) last = await prices(get(), { ip: one, store: memStore(), fetchImpl: sources() });
  assert.equal(last.status, 429);
  assert.equal(last.headers.get("retry-after"), "60");
});

test("pack: a valid ledgerpeaks unlock gets the pack; its wording never claims compliance", async () => {
  const r = await packFor(postPack({ unlock: unlock() }), { env, ip: ip(), store: null, fetchImpl: noNet });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.ok, true);
  assert.equal(j.pack.notice, NOTICE);
  assert.ok(j.pack.controls.length >= 16);
  const text = JSON.stringify(j.pack);
  assert.doesNotMatch(text, /\bcompliant\b|\bcertified\b|guarantee/i);
  assert.match(NOTICE, /not a certification/);
});

test("pack: refused for another app's unlock, a forged signature, bad JSON, big bodies, GET", async () => {
  const o = { env, ip: ip(), store: null, fetchImpl: noNet };
  assert.equal((await packFor(postPack({ unlock: unlock("photo") }), o)).status, 403);
  assert.equal((await packFor(postPack({ unlock: { ...unlock(), sig: "a".repeat(64) } }), o)).status, 403);
  assert.equal((await packFor(postPack("{nope"), o)).status, 400);
  assert.equal((await packFor(postPack({ unlock: "x".repeat(MAX_BODY) }), o)).status, 400);
  assert.equal((await packFor(postPack({ unlock: unlock() }, { "content-type": "text/plain" }), o)).status, 400);
  assert.equal((await packFor(new Request("https://x/", { method: "GET" }), o)).status, 405);
});

test("pack: a refunded payment closes the pack; the off switch and missing keys answer 503", async () => {
  await endSale({ pid: "pay_REFUNDED1", state: "refunded", provider: "razorpay", item: "ledgerpeaks-in" }, { store: null, env: {}, fetchImpl: noNet });
  const r = await packFor(postPack({ unlock: unlock("ledgerpeaks", "pay_REFUNDED1") }), { env, ip: ip(), store: null, fetchImpl: noNet });
  assert.equal(r.status, 403);
  assert.equal((await r.json()).refunded, true);
  assert.equal((await packFor(postPack({ unlock: unlock() }), { env: { ...env, LP_PACK_ON: "no" }, ip: ip(), fetchImpl: noNet })).status, 503);
  assert.equal((await packFor(postPack({ unlock: unlock() }), { env: {}, ip: ip(), fetchImpl: noNet })).status, 503);
});

test("pack content: every control has a framework, id, words and an evidence source", () => {
  for (const c of CONTROLS) {
    assert.ok(["NIST AI RMF", "ISO/IEC 42001"].includes(c.framework));
    assert.ok(c.ref && c.title.length > 10 && c.evidence);
  }
  const p = pack();
  assert.ok(p.policies.length >= 5);
  assert.ok(p.ai_act.length >= 3);
  assert.ok(p.monitoring.length >= 3);
});
