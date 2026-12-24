// node 01-botbhai/botbhai/webhook-door/test.mjs : forged signatures, floods, closed door, big bodies, forwarding (no network).
import assert from "node:assert/strict";
import { handle, hmacHex, makeLimiter, safeEqual, MAX_BODY, makeSeen, messageIds, consume } from "./worker.js";

const env = { DOOR_OPEN: "true", META_APP_SECRET: "app-secret", META_VERIFY_TOKEN: "verify-me", TELEGRAM_SECRET: "tg-secret_1", HF_TOKEN: "hf_x", FORWARD_URL: "https://kalpa-flows.hf.space/" };
const sent = [];
const fwd = async (url, opt) => { sent.push({ url, opt }); return { ok: true, status: 200 }; };
const yes = async () => true;
const deps = { fetch: fwd, limit: yes };
const B = "https://door.example.workers.dev";
const body = JSON.stringify({ object: "whatsapp_business_account", entry: [{ changes: [{ value: { messages: [{ text: { body: "నమస్తే 🙏 slot kavali" } }] } }] }] });
const sig = "sha256=" + (await hmacHex("app-secret", new TextEncoder().encode(body)));
const meta = (h = {}, b = body) => new Request(`${B}/meta`, { method: "POST", headers: { "content-type": "application/json", "cf-connecting-ip": "1.2.3.4", ...h }, body: b });
let n = 0; const check = async (label, req, status, d = deps, e = env) => { const r = await handle(req, e, d); assert.equal(r.status, status, label); n++; return r; };

// valid Meta event is forwarded with the HF token, raw body untouched
await check("valid meta", meta({ "x-hub-signature-256": sig }), 200);
assert.equal(sent.length, 1); assert.equal(sent[0].url, "https://kalpa-flows.hf.space/meta");
assert.equal(sent[0].opt.headers.Authorization, "Bearer hf_x");
assert.equal(new TextDecoder().decode(sent[0].opt.body), body); n++;
// forged / missing / malformed / uppercase-valid signatures
await check("forged sig", meta({ "x-hub-signature-256": "sha256=" + "0".repeat(64) }), 401);
await check("missing sig", meta(), 401);
await check("sha1 sig", meta({ "x-hub-signature-256": "sha1=abc" }), 401);
await check("tampered body", meta({ "x-hub-signature-256": sig }, body.replace("slot", "free")), 401);
await check("upper-case hex ok", meta({ "x-hub-signature-256": sig.toUpperCase().replace("SHA256=", "sha256=") }), 200);
await check("other secret", meta({ "x-hub-signature-256": "sha256=" + (await hmacHex("wrong", new TextEncoder().encode(body))) }), 401);
assert.equal(sent.length, 2, "only the 2 valid requests forwarded"); n++;
// Meta handshake
await check("handshake ok", new Request(`${B}/meta?hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=1158201444`), 200)
  .then(async (r) => assert.equal(await r.text(), "1158201444"));
await check("handshake bad token", new Request(`${B}/meta?hub.mode=subscribe&hub.verify_token=nope&hub.challenge=1`), 403);
await check("handshake script challenge", new Request(`${B}/meta?hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=<script>`), 403);
// Telegram secret token
const tg = (h = {}) => new Request(`${B}/telegram`, { method: "POST", headers: { "content-type": "application/json", ...h }, body: '{"update_id":1}' });
await check("telegram ok", tg({ "x-telegram-bot-api-secret-token": "tg-secret_1" }), 200);
assert.equal(sent.at(-1).url, "https://kalpa-flows.hf.space/telegram"); n++;
await check("telegram forged", tg({ "x-telegram-bot-api-secret-token": "tg-secret_2" }), 401);
await check("telegram missing", tg(), 401);
// rate limit: 3 per minute per IP, 4th refused, other IP fine, next minute fine
let t = 0; const lim = makeLimiter(3, () => t);
const ld = { fetch: fwd, limit: lim };
for (let i = 0; i < 3; i++) await check(`within limit ${i}`, meta({ "x-hub-signature-256": sig }), 200, ld);
await check("over limit", meta({ "x-hub-signature-256": sig }), 429, ld);
await check("other ip", meta({ "x-hub-signature-256": sig, "cf-connecting-ip": "5.6.7.8" }), 200, ld);
t = 61000; await check("next minute", meta({ "x-hub-signature-256": sig }), 200, ld);
// over-limit forged call never reaches the signature check or the Space
const before = sent.length; await check("flood of forged", meta({ "x-hub-signature-256": "sha256=" + "f".repeat(64) }), 401, ld);
assert.equal(sent.length, before); n++;
// LIMITER binding path
await check("binding refuses", meta({ "x-hub-signature-256": sig }), 429, { fetch: fwd }, { ...env, LIMITER: { limit: async () => ({ success: false }) } });
// closed door, wrong path/method, missing config, size cap, upstream failures
await check("closed", meta({ "x-hub-signature-256": sig }), 503, deps, { ...env, DOOR_OPEN: "false" });
await check("closed unset", meta({ "x-hub-signature-256": sig }), 503, deps, { ...env, DOOR_OPEN: undefined });
await check("404", new Request(`${B}/admin`, { method: "POST", body: "x" }), 404);
await check("405", new Request(`${B}/telegram`), 405);
await check("no secret", meta({ "x-hub-signature-256": sig }), 500, deps, { ...env, META_APP_SECRET: "" });
await check("http forward refused", meta({ "x-hub-signature-256": sig }), 500, deps, { ...env, FORWARD_URL: "http://evil" });
await check("too large", meta({ "x-hub-signature-256": sig }, "x".repeat(MAX_BODY + 1)), 413);
await check("upstream 500", meta({ "x-hub-signature-256": sig }), 502, { fetch: async () => ({ ok: false, status: 500 }), limit: yes });
await check("upstream timeout", meta({ "x-hub-signature-256": sig }), 502, { fetch: async () => { throw Object.assign(new Error("t"), { name: "TimeoutError" }); }, limit: yes });
const r = await check("headers", tg({ "x-telegram-bot-api-secret-token": "tg-secret_1" }), 200);
assert.equal(r.headers.get("x-content-type-options"), "nosniff"); assert.equal(r.headers.get("cache-control"), "no-store"); n++;
assert.equal(safeEqual("abc", "abd"), false); assert.equal(safeEqual("abc", "abc"), true); assert.equal(safeEqual("a", undefined), false); n++;
// ---- salon booking hardening: idempotency on message id, queue mode (fast 200), queue consumer retries
const evBody = (id) => JSON.stringify({ entry: [{ changes: [{ value: { messages: [{ id, from: "9198", type: "text", text: { body: "repu 5 ki haircut" } }] } }] }] });
const signed = async (b) => meta({ "x-hub-signature-256": "sha256=" + (await hmacHex("app-secret", new TextEncoder().encode(b))) }, b);
assert.deepEqual(messageIds(new TextEncoder().encode(evBody("wamid.A"))), ["wamid.A"]); n++;
assert.deepEqual(messageIds(new TextEncoder().encode('{"entry":[{"changes":[{"value":{"statuses":[{"id":"w1","status":"read"}]}}]}]}')), [], "statuses always go through"); n++;
assert.deepEqual(messageIds(new TextEncoder().encode("not json")), []); n++;
let clock = 0; const seenT = makeSeen(1000, () => clock);
const sd = { fetch: fwd, limit: yes, seen: seenT }; const s0 = sent.length;
await check("first delivery", await signed(evBody("wamid.A")), 200, sd);
await check("Meta retry, same id", await signed(evBody("wamid.A")), 200, sd);
assert.equal(sent.length, s0 + 1, "a retried message id is acknowledged but forwarded once"); n++;
assert.equal(sent.at(-1).opt.headers["X-Hub-Signature-256"].slice(0, 7), "sha256=", "Meta's signature goes along for a second check"); n++;
clock = 2000; await check("after the window", await signed(evBody("wamid.A")), 200, sd);
assert.equal(sent.length, s0 + 2); n++;
const failOnce = { fetch: async () => ({ ok: false, status: 503 }), limit: yes, seen: makeSeen() };
await check("upstream down", await signed(evBody("wamid.B")), 502, failOnce);
failOnce.fetch = fwd; await check("Meta's retry after a failure is forwarded", await signed(evBody("wamid.B")), 200, failOnce);
// queue mode: 200 straight away, nothing forwarded inline; a broken queue falls back to forwarding now
const q = []; const qenv = { ...env, QUEUE: { send: async (m) => { q.push(m); } } }; const s1 = sent.length;
await check("queued", await signed(evBody("wamid.Q")), 200, { fetch: fwd, limit: yes, seen: makeSeen() }, qenv);
assert.equal(q.length, 1); assert.equal(sent.length, s1, "queue mode answers before forwarding"); assert.equal(q[0].route, "meta"); n++;
await check("queue down → inline", await signed(evBody("wamid.R")), 200, { fetch: fwd, limit: yes, seen: makeSeen() }, { ...env, QUEUE: { send: async () => { throw new Error("q"); } } });
assert.equal(sent.length, s1 + 1); n++;
// consumer: ack on success, retry with growing delay on failure, drop malformed messages
const mk = (body, attempts = 1) => ({ body, attempts, acked: false, retried: null, ack() { this.acked = true; }, retry(o) { this.retried = o; } });
const good = mk(q[0]), bad = mk({ route: "admin", body: "x" });
await consume({ messages: [good, bad] }, env, fwd);
assert.ok(good.acked && bad.acked && !good.retried); assert.equal(sent.at(-1).url, "https://kalpa-flows.hf.space/meta"); n++;
const down = async () => ({ ok: false, status: 500 }); const m1 = mk(q[0], 1), m4 = mk(q[0], 4), m20 = mk(q[0], 20);
await consume({ messages: [m1, m4, m20] }, env, down);
assert.deepEqual([m1.retried.delaySeconds, m4.retried.delaySeconds, m20.retried.delaySeconds], [5, 40, 300]); assert.ok(!m1.acked); n++;
const thrown = mk(q[0]); await consume({ messages: [thrown] }, env, async () => { throw Object.assign(new Error("t"), { name: "TimeoutError" }); });
assert.equal(thrown.retried.delaySeconds, 5); n++;
console.log(`PASS webhook-door: ${n} checks`);
