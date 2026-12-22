// PinVeil Phone Veil relay: room/seq/ciphertext checks, replay order, expiry, limits. Blobs is an in-memory store; no network.
// node --test 00-hq/site/tests/pinveil-relay.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { relay, _reset, TTL_MS, LIMIT } from "../netlify/functions/_pinveil/relay.mjs";

function memStore() {
  const m = new Map();
  return { m, async get(k, o = {}) { return m.has(k) ? (o.type === "json" ? JSON.parse(m.get(k)) : m.get(k)) : null; },
    async setJSON(k, v) { m.set(k, JSON.stringify(v)); } };
}
const R = "a".repeat(32), C = "Q".repeat(40);
let n = 0; const ip = () => `10.9.0.${++n}`;
const post = (body, type = "application/json") => new Request("https://kalpalabs.dpdns.org/pinveil/api/relay",
  { method: "POST", headers: { "content-type": type }, body: typeof body === "string" ? body : JSON.stringify(body) });
const get = (q) => new Request("https://kalpalabs.dpdns.org/pinveil/api/relay?" + q);
beforeEach(() => _reset());

test("post then poll: newest message comes back once, then 204 until a newer one", async () => {
  const store = memStore(), me = ip();
  assert.equal((await relay(post({ r: R, s: 1, c: C }), { ip: me, store })).status, 204);
  const r1 = await relay(get(`r=${R}&after=-1`), { ip: me, store });
  assert.equal(r1.status, 200); assert.deepEqual(await r1.json(), { s: 1, c: C });
  assert.equal((await relay(get(`r=${R}&after=1`), { ip: me, store })).status, 204);
  assert.equal(r1.headers.get("cache-control"), "no-store");
});

test("sequence only goes up: replaying an old or equal message is refused", async () => {
  const store = memStore(), me = ip();
  await relay(post({ r: R, s: 5, c: C }), { ip: me, store });
  assert.equal((await relay(post({ r: R, s: 5, c: C }), { ip: me, store })).status, 409);
  assert.equal((await relay(post({ r: R, s: 4, c: C }), { ip: me, store })).status, 409);
  assert.equal((await relay(post({ r: R, s: 6, c: C }), { ip: me, store })).status, 204);
});

test("rooms expire after 10 minutes, and an expired room can start again", async () => {
  const store = memStore(), me = ip(), t0 = 1_800_000_000_000;
  await relay(post({ r: R, s: 9, c: C }), { ip: me, store, now: t0 });
  assert.equal((await relay(get(`r=${R}&after=-1`), { ip: me, store, now: t0 + TTL_MS + 1 })).status, 204);
  assert.equal((await relay(post({ r: R, s: 0, c: C }), { ip: me, store, now: t0 + TTL_MS + 1 })).status, 204);
});

test("bad input is refused before the store is touched", async () => {
  const store = memStore(), me = ip();
  const bad = [{ r: "abc", s: 1, c: C }, { r: R.toUpperCase(), s: 1, c: C }, { r: R, s: -1, c: C }, { r: R, s: 1.5, c: C },
    { r: R, s: 100001, c: C }, { r: R, s: 1, c: "short" }, { r: R, s: 1, c: "<script>alert(1)</script>xxxxxxxxxxxx" },
    { r: R, s: 1, c: 5 }, [1, 2], null, { r: R, s: "1", c: C }, { r: R + "0", s: 1, c: C }];
  for (const b of bad) assert.equal((await relay(post(b), { ip: me, store })).status, 400, JSON.stringify(b));
  assert.equal((await relay(post("{not json"), { ip: me, store })).status, 400);
  assert.equal((await relay(post({ r: R, s: 1, c: C }, "text/plain"), { ip: me, store })).status, 415);
  assert.equal((await relay(post(JSON.stringify({ r: R, s: 1, c: "A".repeat(1200) })), { ip: me, store })).status, 413);
  assert.equal((await relay(get("r=zz&after=0"), { ip: me, store })).status, 400);
  assert.equal((await relay(get(`r=${R}&after=1e9`), { ip: me, store })).status, 400);
  assert.equal((await relay(get(`r=${R}&after=` + "9".repeat(400)), { ip: me, store })).status, 414);
  assert.equal(store.m.size, 0);
});

test("other methods 405, no store 503, rate limit 429 after the cap", async () => {
  const store = memStore(), me = ip();
  assert.equal((await relay(new Request("https://x.test/pinveil/api/relay", { method: "DELETE" }), { ip: me, store })).status, 405);
  assert.equal((await relay(get(`r=${R}&after=0`), { ip: ip(), store: null })).status, 503);
  const spam = ip(); let last;
  for (let i = 0; i <= LIMIT; i++) last = await relay(get(`r=${R}&after=0`), { ip: spam, store });
  assert.equal(last.status, 429);
});
