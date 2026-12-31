// Real-time pieces (23 Dec 2026): webhook delivery log, Standard Webhooks id/timestamp headers, jittered retries, 410 Gone,
// resend + test with a per-owner limit, ETag/304 on the routes the dashboard polls, Retry-After on every 429.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { _reset } from "../netlify/functions/_pinveil/v2.mjs";
import { processQueue, retryDelayMs, RETRY_S } from "../netlify/functions/_pinveil/webhooks.mjs";
import { RESEND_PER_MIN } from "../netlify/functions/_pinveil/dash-hooks.mjs";
import { deriveKeys } from "../netlify/functions/_pinveil/common.mjs";
import { T0, SECRET, call, setPin, startSession, enterPin } from "./pinveil-v2-helpers.mjs";
import { dash, env0, newProject, signUp } from "./pinveil-v2-dash-helpers.mjs";

beforeEach(() => _reset());
const keysK = deriveKeys(SECRET);

// A signed-in owner with a test-mode project, keys and a test webhook. Returns what the tests need.
async function ownerWithHook(url = "https://hooks.example.com/pv") {
  const env = env0(), { j } = await signUp(env), pid = await newProject(env, j);
  const keys = (await dash(env, j, "POST", `projects/${pid}/keys`, { body: { mode: "test" } })).data;
  const hook = (await dash(env, j, "PUT", `projects/${pid}/webhook`, { body: { mode: "test", url } })).data;
  const p = { pid, auth: { authorization: "Bearer " + keys.secret_key } };
  return { env, j, pid, p, hook };
}
const deliveries = async (t, headers) => dash(t.env, t.j, "GET", `projects/${t.pid}/deliveries?mode=test`, { headers });
const qctx = (t, now) => ({ store: t.env.store, now, k: keysK, fetch: t.env.world.fetch, lookup: t.env.world.lookup });

test("retry delays: +-10% jitter around 1 min, 10 min, 1 h, 6 h, 24 h", () => {
  assert.deepEqual(RETRY_S, [60, 600, 3600, 21600, 86400]);
  for (let n = 1; n <= RETRY_S.length; n++) for (let i = 0; i < 200; i++) {
    const ms = retryDelayMs(n);
    assert.ok(ms >= RETRY_S[n - 1] * 900 && ms <= RETRY_S[n - 1] * 1100, `retry ${n}: ${ms}`);
  }
  const spread = new Set(Array.from({ length: 50 }, () => retryDelayMs(1)));
  assert.ok(spread.size > 10, "jitter actually varies");
});

test("delivery log: each attempt is logged (status, attempt, next retry); success ends it; Standard Webhooks headers", async () => {
  const t = await ownerWithHook();
  await setPin(t.env, t.p, "cust_1", "4821");
  t.env.world.setReply(503);
  const s = (await startSession(t.env, t.p, "cust_1")).data; await enterPin(t.env, s, "4821");
  let log = (await deliveries(t)).data.data;
  assert.equal(log.length, 1);
  assert.equal(log[0].ok, false); assert.equal(log[0].status, 503); assert.equal(log[0].attempt, 1); assert.equal(log[0].how, "auto");
  assert.ok(Date.parse(log[0].next_retry_at) >= T0 + 54_000);
  const sent = t.env.world.sent.at(-1), ev = JSON.parse(sent.body);
  assert.equal(sent.headers["webhook-id"], ev.id, "webhook-id is the event id (dedupe key)");
  assert.match(sent.headers["webhook-timestamp"], /^\d{10}$/);
  assert.equal(log[0].event, ev.id); assert.equal(log[0].type, "pin.verified");
  for (const row of log) assert.ok(!JSON.stringify(row).match(/4821|hooks\.example|pv_hook_/), "no PIN, URL or secret in the log");
  t.env.world.setReply(200);
  await processQueue(qctx(t, T0 + 67_000));
  log = (await deliveries(t)).data.data;
  assert.equal(log.length, 2);
  assert.equal(log[0].ok, true); assert.equal(log[0].attempt, 2); assert.equal(log[0].next_retry_at, null); assert.equal(log[0].gave_up, false);
  assert.equal(t.env.world.sent.at(-1).headers["webhook-id"], ev.id, "same webhook-id on the retry");
});

test("410 Gone stops retries at once and the log says it gave up", async () => {
  const t = await ownerWithHook();
  await setPin(t.env, t.p, "cust_1", "4821");
  t.env.world.setReply(410);
  const s = (await startSession(t.env, t.p, "cust_1")).data; await enterPin(t.env, s, "4821");
  assert.equal([...t.env.store.m.keys()].filter((k) => k.startsWith("whq/")).length, 0);
  const row = (await deliveries(t)).data.data[0];
  assert.equal(row.status, 410); assert.equal(row.gave_up, true); assert.equal(row.next_retry_at, null);
});

test("ETag: a repeat poll with If-None-Match gets a bodiless 304 until something changes", async () => {
  const t = await ownerWithHook();
  for (const path of [`projects/${t.pid}/deliveries?mode=test`, `projects/${t.pid}/events?mode=test`, `projects/${t.pid}/usage`]) {
    const a = await dash(t.env, t.j, "GET", path);
    assert.equal(a.status, 200);
    const tag = a.headers.get("etag");
    assert.match(tag, /^W\/"[A-Za-z0-9_-]{27}"$/, path);
    const b = await dash(t.env, t.j, "GET", path, { headers: { "if-none-match": tag } });
    assert.equal(b.status, 304, path); assert.equal(b.text, ""); assert.equal(b.headers.get("etag"), tag);
    assert.equal(b.headers.get("cache-control"), "no-store");
  }
  const before = (await deliveries(t)).headers.get("etag");
  await dash(t.env, t.j, "POST", `projects/${t.pid}/webhook/test/test`);
  const after = await deliveries(t, { "if-none-match": before });
  assert.equal(after.status, 200, "a new delivery changes the tag");
  assert.equal(after.data.data[0].how, "test");
});

test("resend: sends a logged event again, logs it, and is owner-checked, validated and rate-limited", async () => {
  const t = await ownerWithHook();
  await setPin(t.env, t.p, "cust_1", "4821");
  const s = (await startSession(t.env, t.p, "cust_1")).data; await enterPin(t.env, s, "4821");
  const evId = JSON.parse(t.env.world.sent.at(-1).body).id;
  const r = await dash(t.env, t.j, "POST", `projects/${t.pid}/events/${evId}/resend`, { body: { mode: "test" } });
  assert.equal(r.status, 200, JSON.stringify(r.data));
  assert.equal(r.data.delivered, true); assert.equal(r.data.event, evId); assert.equal(r.data.delivery.how, "resend");
  assert.equal(JSON.parse(t.env.world.sent.at(-1).body).id, evId);
  assert.equal((await dash(t.env, t.j, "POST", `projects/${t.pid}/events/evt_nope/resend`, { body: { mode: "test" } })).data.error.code, "invalid_event");
  assert.equal((await dash(t.env, t.j, "POST", `projects/${t.pid}/events/evt_000000000AAAAAAAAAAAAAAAA/resend`, { body: { mode: "test" } })).status, 404);
  const other = await signUp(t.env);
  assert.equal((await dash(t.env, other.j, "POST", `projects/${t.pid}/events/${evId}/resend`, { body: { mode: "test" } })).status, 404, "not your project");
  assert.equal((await call(t.env, "POST", `dash/projects/${t.pid}/events/${evId}/resend`, { body: { mode: "test" } })).data.error.code, "csrf_failed");
  let last;
  for (let i = 0; i < RESEND_PER_MIN + 1; i++) last = await dash(t.env, t.j, "POST", `projects/${t.pid}/events/${evId}/resend`, { body: { mode: "test" } });
  assert.equal(last.status, 429);
  assert.equal(last.headers.get("retry-after"), "60"); assert.equal(last.data.error.retry_after_s, 60);
  assert.equal((await dash(t.env, t.j, "GET", `projects/${t.pid}/deliveries?mode=test&starting_after=bad`)).data.error.code, "invalid_cursor");
});

test("every 429 says when to come back (Retry-After header + retry_after_s)", async () => {
  const t = await ownerWithHook();
  let r;
  for (let i = 0; i < 260; i++) { r = await call(t.env, "GET", "health", { ip: "198.51.100.7" }); if (r.status === 429) break; }
  assert.equal(r.status, 429);
  assert.equal(r.headers.get("retry-after"), "60");
  assert.equal(r.data.error.retry_after_s, 60);
});

test("health: a webhook retry backlog shows as degraded (200), PIN entry keeps running", async () => {
  const t = await ownerWithHook();
  for (let i = 0; i < 25; i++) await t.env.store.setJSON(`whq/${String(T0 - 3_600_000).padStart(15, "0")}_evt_${i}`, { attempt: 1 });
  const r = await call(t.env, "GET", "health");
  assert.equal(r.status, 200);
  assert.equal(r.data.status, "degraded"); assert.equal(r.data.checks.webhooks, "backlog");
});

test("blocklist covers about a tenth of 4- and 6-digit PINs (Markert et al. 2020), dates and years included", async () => {
  const { weakPin } = await import("../netlify/functions/_pinveil/pin.mjs");
  for (const L of [4, 6]) {
    let n = 0; const N = 10 ** L;
    for (let i = 0; i < N; i++) if (weakPin(String(i).padStart(L, "0"))) n++;
    assert.ok(n / N > 0.07 && n / N < 0.12, `${L} digits: ${(100 * n / N).toFixed(1)}%`);
  }
  for (const p of ["1205", "0412", "1994", "250690", "19940820", "1234", "0000"]) assert.equal(weakPin(p), true, p);
  for (const p of ["9731", "4821", "4071", "2468", "905173", "73915"]) assert.equal(weakPin(p), false, p);
});
