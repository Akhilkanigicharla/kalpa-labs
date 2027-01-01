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
const ask = async (store, now = NOW) => { const r = await openLoad(new Request("https://kalpa.test/map-story/api/load"), { store, ip: ip(), now }); return { code: r.status, ...await r.json() }; };

test("counts only orders still waiting or being made, and shows nothing else", async () => {
  _resetLoad();
  const s = await ask(book({ "order:pay_A": { state: "queued", brief: { topic: "secret" } }, "order:pay_B": { state: "rendering" },
    "order:pay_C": { state: "ready" }, "order:pay_D": { state: "revise" }, "order:pay_E": { state: "needs_help" }, "brief:x": { state: "unpaid" } }));
  assert.equal(s.code, 200);
  assert.equal(s.open, 3);
  assert.deepEqual(Object.keys(s).sort(), ["at", "code", "open"]);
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
