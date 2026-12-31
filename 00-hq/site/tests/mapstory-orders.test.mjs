// A paid Map Story order when things go wrong: storage down, late, expired, two phones at once (check round of 25 Dec 2026).
import test from "node:test";
import assert from "node:assert/strict";
import { askChange, orderStatus, statusUrl, videoFile } from "../netlify/functions/_mapstory/core.mjs";

const env = { APP_UNLOCK_SECRET: "u".repeat(40) }, PID = "pay_MAPS0001", KEY = `order:${PID}`, NOW = Date.parse("2026-12-25T06:00:00Z"), HOUR = 3600e3;
const query = new URL(statusUrl(PID, env), "https://kalpa.test").search;
let n = 0;
const visitor = () => `10.9.0.${++n}`;

function book(order) {
  let row = { v: order, etag: "1" };
  return {
    now: () => row.v,
    async get() { return new Blob(["mp4"]).stream(); },
    async getWithMetadata(key) { return key === KEY && row.v ? { data: structuredClone(row.v), etag: row.etag } : null; },
    async setJSON(key, v, o = {}) { if (o.onlyIfMatch && o.onlyIfMatch !== row.etag) return { modified: false }; row = { v, etag: String(Number(row.etag) + 1) }; return { modified: true }; },
  };
}
const down = { async get() { throw new Error("down"); }, async getWithMetadata() { throw new Error("down"); } };
const order = (more) => ({ brief: { lang: "en", aspect: "9:16", topic: "Rivers" }, state: "queued", at: NOW - HOUR, revisions: 0, ...more });
const status = async (store, now = NOW, salesStore = null) => { const r = await orderStatus(new Request("https://kalpa.test/map-story/api/status" + query), { env, store, ip: visitor(), now, salesStore }); return { code: r.status, ...await r.json() }; };
const video = async (store, salesStore = null) => (await videoFile(new Request("https://kalpa.test/map-story/api/video" + query), { env, store, ip: visitor(), salesStore })).status;
const change = (store, salesStore = null) => askChange(new Request("https://kalpa.test/map-story/api/revise", { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ p: PID, k: new URLSearchParams(query).get("k"), change: "Use 1,465 km please" }) }), { env, store, ip: visitor(), now: NOW, salesStore });

test("storage down: the buyer hears 'try again', never 'no order found'", async () => {
  const s = await status(down);
  assert.equal(s.code, 503);
  assert.match(s.error, /safe/);
  assert.equal(await video(down), 503);
  assert.equal((await change(down)).status, 503);
});

test("an order that was deleted after 30 days says so", async () => {
  const s = await status(book({ state: "expired", at: NOW - 40 * 24 * HOUR, item: "mapstory-video" }));
  assert.equal(s.code, 200);
  assert.match(s.words, /deleted 30 days/);
  assert.equal(s.video, false);
});

test("after 24 hours the order page says the video is late and offers the refund", async () => {
  assert.equal((await status(book(order({ at: NOW - 23 * HOUR })))).late, false);
  const s = await status(book(order({ at: NOW - 25 * HOUR, state: "drafting" })));
  assert.equal(s.late, true);
  assert.match(s.words, /full refund/);
});

test("two phones ask for a change at the same moment: one gets it, the other is told", async () => {
  const store = book(order({ state: "ready", video_key: "video:x", ready_at: "2026-12-25T05:00:00Z" }));
  const codes = (await Promise.all([change(store), change(store)])).map((r) => r.status).sort();
  assert.deepEqual(codes, [200, 409]);
  assert.equal(store.now().revisions, 1);
});

test("a delivered video stays downloadable while its change is made or could not be made", async () => {
  for (const state of ["ready", "revise", "rendering", "needs_help"]) assert.equal(await video(book(order({ state, video_key: "video:x" }))), 200, state);
  assert.equal(await video(book(order({ state: "expired", video_key: "video:x" }))), 404);
  assert.equal(await video(book(order({ state: "rendering" }))), 404, "nothing delivered yet");
});

test("money that went back closes the order, whatever state the worker left it in", async () => {
  const sales = { async get(key) { return key === `sale:${PID}` ? JSON.stringify({ state: "refunded" }) : null; } };
  for (const state of ["queued", "ready", "needs_help"]) {
    const store = book(order({ state, video_key: "video:x" })), s = await status(store, NOW, sales);
    assert.deepEqual([s.state, s.video, s.late, s.changes_left], ["refunded", false, false, 0]);
    assert.equal(await video(store, sales), 404);
    const c = await change(store, sales);
    assert.equal(c.status, 409); assert.match((await c.json()).error, /went back to you/);
  }
});

test("a change asked before the first video says where the video is, not that the change is used", async () => {
  const c = await change(book(order({ state: "drafting" })));
  assert.equal(c.status, 409); assert.doesNotMatch((await c.json()).error, /is used/);
});
