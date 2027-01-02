// GET /map-story/api/load: a count of open paid video orders for sizing the customer-order reserve (2 Jan 2027). No network.
import test from "node:test";
import assert from "node:assert/strict";
import { openLoad, _resetLoad } from "../netlify/functions/_mapstory/core.mjs";

const NOW = Date.parse("2027-01-02T00:00:00Z");
let n = 0;
const ip = () => `10.8.0.${++n}`;
function book(rows) {
  return {
    async list({ prefix }) { return { blobs: Object.keys(rows).filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }; },
    async getWithMetadata(key) { return rows[key] ? { data: structuredClone(rows[key]), etag: "1" } : null; },
  };
}
const KEY = "k".repeat(32), ENV = { MS_LOAD_KEY: KEY };
const ask = async (store, now = NOW, hdr = { "x-kalpa-key": KEY }, env = ENV) => {
  const r = await openLoad(new Request("https://kalpa.test/map-story/api/load", { headers: hdr }), { store, ip: ip(), now, env });
  return { code: r.status, cache: r.headers.get("cache-control"), ...await r.json() };
};

test("counts only orders still waiting or being made, and shows nothing else", async () => {
  _resetLoad();
  const s = await ask(book({ "order:pay_A": { state: "queued", brief: { topic: "secret" } }, "order:pay_B": { state: "rendering" },
    "order:pay_C": { state: "ready" }, "order:pay_D": { state: "revise" }, "order:pay_E": { state: "needs_help" }, "brief:x": { state: "unpaid" } }));
  assert.equal(s.code, 200);
  assert.equal(s.open, 3);
  assert.deepEqual(Object.keys(s).sort(), ["at", "cache", "code", "open"]);
  assert.equal(s.cache, "private, no-store");
});

test("cached for a minute, then read again", async () => {
  _resetLoad();
  assert.equal((await ask(book({ "order:pay_A": { state: "queued" } }))).open, 1);
  assert.equal((await ask(book({}), NOW + 30_000)).open, 1);
  assert.equal((await ask(book({}), NOW + 61_000)).open, 0);
});

test("storage down: 503, never a false 0", async () => {
  _resetLoad();
  const s = await ask({ async list() { throw new Error("down"); } });
  assert.equal(s.code, 503);
});

test("private: no key, a wrong key, or no key set on the site gives 404 and no count", async () => {
  _resetLoad();
  const b = book({ "order:pay_A": { state: "queued" } });
  for (const [hdr, env] of [[{}, ENV], [{ "x-kalpa-key": "k".repeat(31) + "x" }, ENV], [{ "x-kalpa-key": KEY }, {}], [{ "x-kalpa-key": "" }, { MS_LOAD_KEY: "" }]]) {
    const s = await ask(b, NOW, hdr, env);
    assert.equal(s.code, 404);
    assert.equal(s.open, undefined);
  }
});

test("counts past 500 orders", async () => {
  _resetLoad();
  const rows = {};
  for (let i = 0; i < 1200; i++) rows[`order:pay_${String(i).padStart(5, "0")}`] = { state: i % 2 ? "queued" : "ready" };
  assert.equal((await ask(book(rows))).open, 600);
});
