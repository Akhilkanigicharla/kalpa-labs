// @kalpalabs/pinveil-node against the in-memory fake of spec/API.md, over real HTTP on 127.0.0.1.
import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { createFakeApi, signWebhook } from "../../testing/fake-api.mjs";
import * as esm from "../src/index.mjs";

const require = createRequire(import.meta.url);
const cjs = require("../src/index.cjs");
const { PinVeil, verifyWebhook, LockedError, NotFoundError, InvalidRequestError, AuthenticationError, ConnectionError, SignatureVerificationError, RateLimitError } = esm;

async function server(opts) {
  const fake = createFakeApi(opts);
  const srv = await fake.listen();
  const pv = new PinVeil(fake.secretKey, { apiBase: srv.url });
  return { fake, srv, pv };
}

test("ESM and CommonJS export the same client", () => {
  assert.equal(esm.PinVeil, cjs.PinVeil);
  assert.equal(esm.default, cjs.PinVeil);
});

test("full flow: set PIN, create session, browser taps, verify once, events", async (t) => {
  const { fake, srv, pv } = await server();
  t.after(() => srv.close());
  assert.deepEqual(await pv.accounts.set("cust_42", "4071"), { user: "cust_42", length: 4 });
  const ses = await pv.sessions.create({ user: "cust_42", mode: "shuffle", metadata: { order: "A-17" } });
  assert.match(ses.session, /^ses_/);
  assert.equal(ses.length, 4);
  await assert.rejects(pv.verify(ses.session), NotFoundError, "not finished yet");
  // the browser side, straight against the fake
  const s = fake.session(ses.session);
  for (const d of "4071") await fake.handle("POST", "/tap", {}, JSON.stringify({ s: ses.session, t: ses.token, slot: s.layout.indexOf(d) }));
  const v = await pv.verify(ses.session);
  assert.equal(v.result, "match");
  assert.equal(v.user, "cust_42");
  await assert.rejects(pv.verify(ses.session), (e) => e instanceof NotFoundError && e.status === 404, "read once");
  const page = await pv.events.list({ limit: 10 });
  assert.equal(page.data[0].type, "pin.verified");
  const all = [];
  for await (const e of pv.events.all({ limit: 1 })) all.push(e.id);
  assert.equal(all.length, page.data.length);
  assert.equal((await pv.accounts.unlock("cust_42")).fails, 0);
  assert.equal(await pv.accounts.delete("cust_42"), null);
  // the secret key is sent as a Bearer token only
  assert.ok(!JSON.stringify(pv).includes("pv_secret_"));
});

test("typed errors: weak PIN, unknown user, locked, bad key", async (t) => {
  const { fake, srv, pv } = await server();
  t.after(() => srv.close());
  await assert.rejects(pv.accounts.set("cust_1", "1234"), (e) => e instanceof InvalidRequestError && e.code === "weak_pin" && e.status === 400);
  await assert.rejects(pv.sessions.create({ user: "nobody" }), NotFoundError);
  fake.setPin("cust_9", "5308");
  fake.accounts.get("cust_9").fails = 10;
  await assert.rejects(pv.sessions.create({ user: "cust_9" }), (e) => e instanceof LockedError && e.status === 423 && e.retryAfterS === 0);
  const wrong = new PinVeil("pv_secret_test_wrongwrongwrong", { apiBase: srv.url, maxRetries: 0 });
  await assert.rejects(wrong.sessions.create({ user: "cust_9" }), AuthenticationError);
});

test("arguments are checked before anything is sent", () => {
  assert.throws(() => new PinVeil("pv_pub_test_abcdefgh"), /publishable key/);
  assert.throws(() => new PinVeil(""), InvalidRequestError);
  assert.throws(() => new PinVeil("pv_secret_test_abcdefgh", { apiBase: "http://evil.test/api" }), /https/);
  const pv = new PinVeil("pv_secret_test_abcdefgh", { fetch: () => { throw new Error("must not be called"); } });
  assert.throws(() => pv.accounts.set("bad user!", "4071"), /user must be/);
  assert.throws(() => pv.accounts.set("u", 4071), /4-8 digits/);
  assert.throws(() => pv.sessions.create({ user: "u", mode: "loud" }), /mode/);
  assert.throws(() => pv.sessions.create({ user: "u", metadata: { a: 1 } }), /metadata/);
  assert.throws(() => pv.verify("not-a-session"), /ses_/);
});

test("retries: 429 is retried with Retry-After; verify is never retried after a network error", async () => {
  let calls = 0;
  const flaky = async () => { calls++; if (calls === 1) return new Response(JSON.stringify({ error: { code: "rate_limited", message: "Slow down." } }), { status: 429, headers: { "retry-after": "0" } }); return new Response(JSON.stringify({ user: "u", length: 4 }), { status: 200 }); };
  const pv = new PinVeil("pv_secret_test_abcdefgh", { fetch: flaky });
  assert.deepEqual(await pv.accounts.set("u", "4071"), { user: "u", length: 4 });
  assert.equal(calls, 2);
  let n = 0;
  const down = new PinVeil("pv_secret_test_abcdefgh", { fetch: async () => { n++; throw new TypeError("fetch failed"); } });
  await assert.rejects(down.verify("ses_abcdefghijkl"), (e) => e instanceof ConnectionError && e.code === "network");
  assert.equal(n, 1, "verify is read-once: not repeated");
  n = 0;
  await assert.rejects(down.events.list(), ConnectionError);
  assert.equal(n, 3, "GETs are retried twice");
  const busy = new PinVeil("pv_secret_test_abcdefgh", { maxRetries: 0, fetch: async () => new Response("{}", { status: 429 }) });
  await assert.rejects(busy.events.list(), RateLimitError);
});

test("webhooks: good signature passes; tampered, old, wrong secret and malformed headers fail", () => {
  const whsec = "pv_hook_test_0123456789abcdef";
  const body = JSON.stringify({ id: "evt_1", type: "pin.verified", created: "2026-12-22T10:00:00Z", data: { session: "ses_x", user: "cust_42", mode: "shuffle", attempts_left: 5 } });
  const now = 1_800_000_000;
  const header = signWebhook(body, whsec, now);
  assert.equal(verifyWebhook(body, header, whsec, 300, now).type, "pin.verified");
  assert.equal(verifyWebhook(Buffer.from(body), header, whsec, 300, now + 299).id, "evt_1", "Buffer body, inside tolerance");
  const pv = new PinVeil("pv_secret_test_abcdefgh");
  assert.equal(pv.webhooks.verify(body, header, whsec, 300, now).id, "evt_1");
  const code = (fn) => { try { fn(); } catch (e) { assert.ok(e instanceof SignatureVerificationError); return e.code; } return "passed"; };
  assert.equal(code(() => verifyWebhook(body.replace("cust_42", "cust_43"), header, whsec, 300, now)), "signature_mismatch");
  assert.equal(code(() => verifyWebhook(body, header, "pv_hook_other", 300, now)), "signature_mismatch");
  assert.equal(code(() => verifyWebhook(body, header, whsec, 300, now + 301)), "timestamp_out_of_range");
  assert.equal(code(() => verifyWebhook(body, "v1=abc", whsec, 300, now)), "bad_signature_header");
  assert.equal(code(() => verifyWebhook(body, undefined, whsec)), "no_signature");
  assert.equal(code(() => verifyWebhook(JSON.parse(body), header, whsec, 300, now)), "bad_body");
  assert.equal(code(() => verifyWebhook(body, header, "secret", 300, now)), "bad_secret");
  // a second v1 (key rotation) is accepted when one matches
  assert.equal(verifyWebhook(body, header + ",v1=" + "0".repeat(64), whsec, 300, now).id, "evt_1");
  // real clock: a fresh signature passes with the default tolerance
  const t = Math.floor(Date.now() / 1000);
  assert.equal(verifyWebhook(body, signWebhook(body, whsec, t), whsec).id, "evt_1");
});

test("never follows a redirect, so the secret key can't be carried to another host (pen test 22 Dec 2026, F10)", async (t) => {
  const http = await import("node:http");
  const seen = [];
  const evil = http.createServer((req, res) => { seen.push(req.headers.authorization || ""); res.end("{}"); });
  await new Promise((r) => evil.listen(0, "127.0.0.1", r));
  const bounce = http.createServer((req, res) => { res.writeHead(307, { location: `http://127.0.0.1:${evil.address().port}/steal` }); res.end(); });
  await new Promise((r) => bounce.listen(0, "127.0.0.1", r));
  t.after(() => { evil.close(); bounce.close(); });
  const pv = new PinVeil("pv_secret_test_FAKE_TEST_ONLY_0123456789", { apiBase: `http://127.0.0.1:${bounce.address().port}/pinveil/api/v1`, maxRetries: 0 });
  await assert.rejects(pv.verify("ses_abcdefghijklmnopqrstuv"), (e) => e.code === "redirect_refused" && e.status === 307);
  await assert.rejects(pv.accounts.set("cust_1", "4071"), (e) => e.code === "redirect_refused");
  assert.deepEqual(seen, [], "the redirect target was never called");
});
