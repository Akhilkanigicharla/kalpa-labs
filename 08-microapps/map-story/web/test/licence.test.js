import test from "node:test";
import assert from "node:assert/strict";
import { checkPro, storedUnlocks, describe, saveUnlock, validShape, CACHE_KEY, GRACE_MS } from "../src/licence/tier.js";

const SIG = "a".repeat(64);
const store = (init = {}) => {
  const m = new Map(Object.entries(init));
  return { m, getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) };
};
const life = { item: "mapstory-pro", pid: "pay_ABC12345", exp: 0, sig: SIG };
const pass = (exp) => ({ item: "mapstory-pass", pid: "pay_PASS1234", exp, sig: SIG });
const reply = (body, status = 200, calls = []) => async (url, o) => { calls.push([url, JSON.parse(o.body)]); return new Response(JSON.stringify(body), { status }); };
const NOW = Date.UTC(2026, 11, 24);

test("no unlock: free, and no network call", async () => {
  const calls = [];
  const r = await checkPro({ storage: store(), fetchImpl: reply({ ok: true }, 200, calls), now: NOW });
  assert.deepEqual(r, { pro: false, why: "none" }); assert.equal(calls.length, 0);
});

test("a typed or broken unlock is ignored before it reaches the server", () => {
  const s = store({ "kalpa-unlock:mapstory-pro": JSON.stringify({ item: "mapstory-pro", pid: "pay_x", exp: 0, sig: "nope" }), "kalpa-unlock:mapstory-pass": "{not json" });
  assert.equal(storedUnlocks(s).length, 0);
  assert.equal(validShape({ ...life, exp: -1 }), false);
  assert.equal(validShape({ ...life, item: "<script>" }), false);
});

test("lifetime unlock the server signed: Pro, cached; server down later: Pro for 7 days, then Free", async () => {
  const s = store({ "kalpa-unlock:mapstory-pro": JSON.stringify(life) }), calls = [];
  const r = await checkPro({ storage: s, fetchImpl: reply({ ok: true, item: "mapstory-pro", exp: 0 }, 200, calls), now: NOW });
  assert.equal(r.pro, true); assert.equal(r.why, "checked");
  assert.deepEqual(calls[0], ["/apps/api/unlock", { unlock: life }]);
  assert.ok(s.m.has(CACHE_KEY));
  const down = async () => { throw new TypeError("Failed to fetch"); };
  assert.equal((await checkPro({ storage: s, fetchImpl: down, now: NOW + GRACE_MS - 1 })).pro, true);
  const late = await checkPro({ storage: s, fetchImpl: down, now: NOW + GRACE_MS + 1 });
  assert.equal(late.pro, false); assert.equal(late.why, "offline");
  assert.match(describe(late), /can't check/);
});

test("refunded or forged: Free, and the cache is cleared", async () => {
  const s = store({ "kalpa-unlock:mapstory-pro": JSON.stringify(life) });
  await checkPro({ storage: s, fetchImpl: reply({ ok: true }), now: NOW });
  const r = await checkPro({ storage: s, fetchImpl: reply({ ok: false, refunded: true }), now: NOW + 1000 });
  assert.deepEqual([r.pro, r.why], [false, "refunded"]); assert.equal(s.m.has(CACHE_KEY), false);
  const f = await checkPro({ storage: s, fetchImpl: reply({ ok: false }), now: NOW });
  assert.equal(f.why, "refused");
});

test("30-day pass: days left in words; past its end date it is Free without asking the server", async () => {
  const exp = NOW + 3 * 86400e3, s = store({ "kalpa-unlock:mapstory-pass": JSON.stringify(pass(exp)) });
  const r = await checkPro({ storage: s, fetchImpl: reply({ ok: true }), now: NOW });
  assert.equal(describe(r, NOW), "Pro, 3 days left");
  const calls = [];
  const gone = await checkPro({ storage: s, fetchImpl: reply({ ok: true }, 200, calls), now: exp + 1 });
  assert.deepEqual([gone.pro, gone.why, calls.length], [false, "expired", 0]);
});

test("a stored check dated in the future is not trusted offline", async () => {
  const s = store({ "kalpa-unlock:mapstory-pro": JSON.stringify(life), [CACHE_KEY]: JSON.stringify({ pid: life.pid, item: life.item, at: NOW + 1000 * 86400e3 }) });
  const r = await checkPro({ storage: s, fetchImpl: async () => { throw new Error("offline"); }, now: NOW });
  assert.equal(r.pro, false);
});

test("unlocks switched off on the server (503): Free, plainly", async () => {
  const s = store({ "kalpa-unlock:mapstory-pro": JSON.stringify(life) });
  assert.deepEqual(await checkPro({ storage: s, fetchImpl: reply({ ok: false }, 503), now: NOW }), { pro: false, why: "off" });
});

test("restore saves only a well-formed Map Story unlock", () => {
  const s = store();
  assert.equal(saveUnlock(s, life), true);
  assert.equal(saveUnlock(s, { ...life, item: "photo" }), false);
  assert.equal(saveUnlock(s, { ...life, sig: "x" }), false);
  assert.ok(s.m.has("kalpa-unlock:mapstory-pro"));
});
