// PinVeil v2 business API + browser routes: the three entry modes decode the right PIN, wrong PIN, lockout timings and
// hard lock, replayed last tap, reused pair code, read-once verify and project isolation, CORS, no clear keys in the
// store, webhook signatures and retries, plan limits (402), rate limits, demo enrol and /health.
// node --test 00-hq/site/tests/pinveil-v2-api.test.mjs   (in-memory store, fake clock, no network)
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { _reset, LIMITS } from "../netlify/functions/_pinveil/v2.mjs";
import { verifySignature, processQueue, RETRY_S } from "../netlify/functions/_pinveil/webhooks.mjs";
import { seal, newWhsec } from "../netlify/functions/_pinveil/projects.mjs";
import { deriveKeys, month } from "../netlify/functions/_pinveil/common.mjs";
import { weakPin } from "../netlify/functions/_pinveil/pin.mjs";
import { SECRET, HOST, T0, call, makeEnv, seedProject, readPad, setPin, startSession, enterPin, pairPhone, enterVeil, verify, freshIp } from "./pinveil-v2-helpers.mjs";

beforeEach(() => _reset());
const keysK = deriveKeys(SECRET);

test("health: says ok only with a store and a 32+ character secret, and never shows the secret", async () => {
  const env = makeEnv();
  const ok = await call(env, "GET", "health");
  assert.equal(ok.status, 200);
  const { store_ms, ...rest } = ok.data; assert.ok(Number.isInteger(store_ms) && store_ms >= 0);
  assert.deepEqual(rest, { ok: true, status: "operational", version: "2.1.0", checked_at: new Date(T0).toISOString(), checks: { store: "ok", secret: "ok", webhooks: "ok" } });
  assert.ok(!ok.text.includes(SECRET));
  const none = await call(env, "GET", "health", { secret: null });
  assert.equal(none.status, 503); assert.equal(none.data.checks.secret, "missing");
  const short = await call(env, "GET", "health", { secret: "too-short" });
  assert.equal(short.data.checks.secret, "missing");
  const broken = await call({ ...env, store: { get: async () => { throw new Error("blobs down"); } } }, "GET", "health");
  assert.equal(broken.status, 503); assert.equal(broken.data.checks.store, "error"); assert.ok(!broken.text.includes("blobs down"));
  assert.equal((await call(env, "GET", "accounts", { secret: null })).status, 503);
  assert.equal(ok.headers.get("cache-control"), "no-store");
});

test("accounts: weak PINs refused, bad users refused, set / delete / unlock", async () => {
  const env = makeEnv(), p = await seedProject(env);
  for (const pin of ["0000", "1234", "4321", "7890", "1212", "1111", "123123", "12341234", "2580", "1004"]) {
    const r = await setPin(env, p, "u1", pin);
    assert.equal(r.status, 400, pin); assert.equal(r.data.error.code, "weak_pin");
  }
  assert.equal(weakPin("4821"), false);
  for (const pin of ["123", "123456789", 4821, "48a1", ""]) assert.equal((await setPin(env, p, "u1", pin)).data.error.code, "invalid_pin");
  for (const user of ["", "a b", "x".repeat(65), "ü", "a/b"]) assert.equal((await setPin(env, p, user, "4821")).data.error.code, "invalid_user");
  const ok = await setPin(env, p, "cust_42", "4821");
  assert.equal(ok.status, 200); assert.deepEqual(ok.data, { user: "cust_42", length: 4 });
  assert.equal((await call(env, "POST", "accounts/nobody/unlock", { headers: p.auth, body: {} })).status, 404);
  assert.deepEqual((await call(env, "POST", "accounts/cust_42/unlock", { headers: p.auth, body: {} })).data, { user: "cust_42", fails: 0 });
  assert.equal((await call(env, "DELETE", "accounts/cust_42", { headers: p.auth })).status, 204);
  assert.equal((await startSession(env, p, "cust_42")).status, 404);
  assert.equal((await call(env, "POST", "accounts", { body: { user: "a", pin: "4821" } })).status, 401);
  assert.equal((await call(env, "POST", "accounts", { headers: { authorization: "Bearer pv_secret_test_" + "A".repeat(43) }, body: { user: "a", pin: "4821" } })).status, 401);
});

test("shuffle: a fresh layout every step, no digits outside the picture, the right PIN matches", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "cust_42", "4821");
  const s = (await startSession(env, p, "cust_42", "shuffle", { metadata: { order: "A-17" } })).data;
  assert.equal(s.length, 4); assert.equal(s.mode, "shuffle"); assert.ok(s.session.startsWith("ses_")); assert.equal(s.pair_url, undefined);
  const st = await call(env, "GET", `step?s=${s.session}&t=${s.token}`);
  assert.deepEqual(st.data, { i: 0, length: 4, mode: "shuffle" });
  const pads = [];
  for (let i = 0; i < 4; i++) {
    const pad = await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=${i}`);
    assert.equal(pad.headers.get("content-type"), "image/svg+xml");
    assert.match(pad.headers.get("content-security-policy"), /default-src 'none'/);
    const lay = readPad(pad.text); pads.push(lay.join(""));
    assert.deepEqual([...lay].sort(), ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]);
    const r = await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: lay.indexOf("4821"[i]) } });
    assert.deepEqual(r.data, { i: i + 1, done: i === 3 });
  }
  for (let i = 1; i < 4; i++) assert.notEqual(pads[i], pads[i - 1]);
  const v = await verify(env, p, s.session);
  assert.equal(v.status, 200);
  assert.equal(v.data.result, "match"); assert.equal(v.data.user, "cust_42"); assert.equal(v.data.attempts_left, 10); assert.equal(v.data.mode, "shuffle");
});

test("shift (Earphone Shift): the page shows k, the key shown is digit + k, the PIN still matches", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "905173");
  const s = (await startSession(env, p, "u", "shift")).data;
  const st = await call(env, "GET", `step?s=${s.session}&t=${s.token}`);
  assert.ok(Number.isInteger(st.data.k) && st.data.k >= 0 && st.data.k <= 9);   // 0-9 uniform since the 22 Dec pen test (F3); see pinveil-v2-security
  assert.equal((await enterPin(env, s, "905173")).data.done, true);
  assert.equal((await verify(env, p, s.session)).data.result, "match");
});

test("veil: no picture on the shared screen; pair, confirm the code, the phone's layouts enter the PIN", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u", "veil")).data;
  assert.match(s.pair_url, new RegExp("^" + HOST + "/pinveil/phone#s=ses_[^&]+&p=[A-Za-z0-9_-]+$"));
  assert.equal((await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=0`)).status, 409);
  assert.equal((await call(env, "GET", `step?s=${s.session}&t=${s.token}`)).data.pairing, "waiting");
  const pr = await pairPhone(env, s);
  assert.equal(pr.status, 200); assert.match(pr.data.sas, /^\d{4}$/); assert.equal(pr.data.length, 4); assert.equal(pr.data.merchant, "Test shop");
  const st = await call(env, "GET", `step?s=${s.session}&t=${s.token}`);
  assert.equal(st.data.pairing, "claimed"); assert.equal(st.data.sas, pr.data.sas);
  assert.equal((await call(env, "GET", `phone?s=${s.session}&q=${pr.data.phone}`, { headers: { origin: HOST } })).data.layout, undefined);
  assert.equal((await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 0 } })).data.error.code, "pair_first");
  assert.deepEqual((await call(env, "POST", "confirm", { body: { s: s.session, t: s.token, match: true } })).data, { ok: true });
  assert.equal((await call(env, "GET", `step?s=${s.session}&t=${s.token}`)).data.sas, undefined);
  assert.equal((await enterVeil(env, s, pr.data.phone, "4821")).data.done, true);
  assert.deepEqual((await call(env, "GET", `phone?s=${s.session}&q=${pr.data.phone}`, { headers: { origin: HOST } })).data, { done: true });
  assert.equal((await verify(env, p, s.session)).data.result, "match");
});

test("veil: 'codes don't match' closes the pad and logs pairing.rejected", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u", "veil")).data;
  await pairPhone(env, s);
  const c = await call(env, "POST", "confirm", { body: { s: s.session, t: s.token, match: false } });
  assert.equal(c.data.ok, false); assert.equal(c.data.error.code, "pairing_rejected");
  assert.equal((await call(env, "GET", `step?s=${s.session}&t=${s.token}`)).status, 410);
  const ev = await call(env, "GET", "events", { headers: p.auth });
  assert.equal(ev.data.data[0].type, "pairing.rejected");
});

test("reused pair code: the second scan kills the session (409 pair_reused) and nothing can be verified", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u", "veil")).data;
  assert.equal((await pairPhone(env, s)).status, 200);
  const again = await pairPhone(env, s);
  assert.equal(again.status, 409); assert.equal(again.data.error.code, "pair_reused");
  assert.equal((await call(env, "GET", `step?s=${s.session}&t=${s.token}`)).status, 410);
  assert.equal((await pairPhone(env, s)).status, 410);
  assert.equal((await verify(env, p, s.session)).status, 404);
  // An unclaimed pair code expires after 60 s.
  const s2 = (await startSession(env, p, "u", "veil")).data;
  assert.equal((await pairPhone({ ...env, now: env.now + 61_000 }, s2)).data.error.code, "pair_expired");
});

test("wrong PIN: no_match, one try fewer, a pin.failed event without PIN, taps or layout", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data;
  await enterPin(env, s, "4822");
  const v = (await verify(env, p, s.session)).data;
  assert.equal(v.result, "no_match"); assert.equal(v.attempts_left, 9); assert.equal(v.retry_after_s, 0);
  const ev = (await call(env, "GET", "events", { headers: p.auth })).data.data[0];
  assert.equal(ev.type, "pin.failed");
  assert.deepEqual(Object.keys(ev.data).sort(), ["attempts_left", "mode", "session", "user"]);
  assert.ok(!JSON.stringify(ev).includes("4822") && !JSON.stringify(ev).includes("4821"));
});

test("lockout: 5 free tries, then 30 s, 5 min, 1 h waits, hard lock at 10, a right PIN resets, unlock reopens", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  let now = T0;
  const attempt = async (pin) => {
    const s = await startSession({ ...env, now }, p, "u");
    if (s.status !== 200) return s;
    await enterPin({ ...env, now }, s.data, pin);
    return verify({ ...env, now }, p, s.data.session);
  };
  // A right PIN after some misses resets the count.
  for (let i = 0; i < 3; i++) await attempt("1357");
  assert.equal((await attempt("4821")).data.attempts_left, 10);
  for (let i = 1; i <= 5; i++) { const v = (await attempt("1357")).data; assert.equal(v.retry_after_s, 0); assert.equal(v.attempts_left, 10 - i); }
  const waits = [30, 300, 3600, 3600];
  for (let i = 0; i < 4; i++) {
    const v = (await attempt("1357")).data;
    assert.equal(v.result, "no_match"); assert.equal(v.retry_after_s, waits[i]);
    const blocked = await startSession({ ...env, now: now + (waits[i] - 1) * 1000 }, p, "u");
    assert.equal(blocked.status, 423); assert.equal(blocked.data.error.code, "locked"); assert.ok(blocked.data.error.retry_after_s >= 1);
    now += waits[i] * 1000;
  }
  const tenth = (await attempt("1357")).data;
  assert.equal(tenth.result, "locked"); assert.equal(tenth.retry_after_s, null); assert.equal(tenth.attempts_left, 0);
  now += 30 * 86_400_000;
  const hard = await startSession({ ...env, now }, p, "u");
  assert.equal(hard.status, 423); assert.equal(hard.data.error.retry_after_s, null);
  await call({ ...env, now }, "POST", "accounts/u/unlock", { headers: p.auth, body: {} });
  assert.equal((await attempt("4821")).data.result, "match");
  const types = (await call({ ...env, now }, "GET", "events?limit=100", { headers: p.auth })).data.data.map((e) => e.type);
  assert.ok(types.includes("pin.locked") && types.includes("account.unlocked"));
});

test("a lock reached in another session while this pad is open answers 'locked' at the end", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const open = (await startSession(env, p, "u")).data;
  for (let i = 0; i < 10; i++) { const s = (await startSession(env, p, "u")).data; await enterPin(env, s, "1357"); }
  await enterPin(env, open, "4821");
  assert.equal((await verify(env, p, open.session)).data.result, "locked");
});

test("replayed last tap: 410, the result stays as it was, and it is read only once", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data;
  const st = await call(env, "GET", `step?s=${s.session}&t=${s.token}`);
  assert.equal(st.status, 200);
  await enterPin(env, s, "4821");
  const replay = await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 3 } });
  assert.equal(replay.status, 410);
  assert.equal((await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=3`)).status, 410);
  assert.equal((await verify(env, p, s.session)).data.result, "match");
  assert.equal((await verify(env, p, s.session)).status, 404);
  // Session layouts and taps are gone once the entry ends.
  assert.equal(await env.store.get("ses/" + s.session), null);
});

test("taps: wrong token, expired session, old pad step and bad slots", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data;
  assert.equal((await call(env, "POST", "tap", { body: { s: s.session, t: "A".repeat(32), slot: 1 } })).status, 410);
  for (const slot of [-1, 10, 1.5, "1", null]) assert.equal((await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot } })).data.error.code, "invalid_slot");
  assert.equal((await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=1`)).status, 409);
  await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 1 } });
  assert.equal((await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=0`)).data.error.code, "wrong_step");
  assert.equal((await call({ ...env, now: env.now + LIMITS.SESSION_MS + 1 }, "GET", `step?s=${s.session}&t=${s.token}`)).status, 410);
});

test("the last tap answers no faster than 700 ms, right PIN or wrong", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data;
  for (let i = 0; i < 3; i++) await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: i } });
  LIMITS.MIN_REPLY_MS = 700;
  try {
    const t = Date.now();
    await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 0 } });
    assert.ok(Date.now() - t >= 690, "last tap took " + (Date.now() - t) + " ms");
  } finally { LIMITS.MIN_REPLY_MS = 0; }
});

test("verify: read once, only by the project and key mode that made the session, only when finished", async () => {
  const env = makeEnv(), a = await seedProject(env), b = await seedProject(env);
  await setPin(env, a, "u", "4821"); await setPin(env, b, "u", "4821");
  const s = (await startSession(env, a, "u")).data;
  assert.equal((await verify(env, a, s.session)).status, 404);                 // not finished yet
  await enterPin(env, s, "4821");
  const other = await verify(env, b, s.session);
  assert.equal(other.status, 404); assert.equal(other.data.error.code, "not_found");
  assert.equal((await verify(env, a, s.session)).data.result, "match");         // the other project didn't use it up
  assert.equal((await verify(env, a, s.session)).status, 404);
  // Same user name in two projects = two different accounts.
  await setPin(env, b, "u", "9753");
  const sb = (await startSession(env, b, "u")).data;
  await enterPin(env, sb, "4821");
  assert.equal((await verify(env, b, sb.session)).data.result, "no_match");
  // A finished result unread for 10 minutes is gone.
  const s2 = (await startSession(env, a, "u")).data; await enterPin(env, s2, "4821");
  assert.equal((await verify({ ...env, now: env.now + LIMITS.RESULT_MS + 1 }, a, s2.session)).status, 404);
});

test("CORS: preflight only for browser routes and allowed origins; Vary: Origin; localhost only with test keys", async () => {
  const env = makeEnv(), shop = "https://shop.example.com";
  const t = await seedProject(env, { origins: [shop] }), l = await seedProject(env, { mode: "live", origins: [shop], plan: "starter" });
  const pre = await call(env, "OPTIONS", "tap", { headers: { origin: shop, "access-control-request-method": "POST" } });
  assert.equal(pre.status, 204); assert.equal(pre.headers.get("access-control-allow-origin"), shop); assert.equal(pre.headers.get("vary"), "Origin");
  assert.equal((await call(env, "OPTIONS", "tap", { headers: { origin: "https://evil.example" } })).status, 403);
  assert.equal((await call(env, "OPTIONS", "tap", { headers: { origin: shop + "/" } })).status, 403);
  assert.equal((await call(env, "OPTIONS", "sessions", { headers: { origin: shop } })).status, 403);
  assert.equal((await call(env, "OPTIONS", "verify", { headers: { origin: shop } })).status, 403);
  assert.equal((await call(env, "OPTIONS", "step", { headers: { origin: "http://localhost:5173" } })).status, 204);
  for (const p of [t, l]) await setPin(env, p, "u", "4821");
  const st = (await startSession(env, t, "u")).data, sl = (await startSession(env, l, "u")).data;
  const ok = await call(env, "GET", `step?s=${st.session}&t=${st.token}`, { headers: { origin: shop } });
  assert.equal(ok.status, 200); assert.equal(ok.headers.get("access-control-allow-origin"), shop); assert.equal(ok.headers.get("vary"), "Origin");
  const evil = await call(env, "GET", `step?s=${st.session}&t=${st.token}`, { headers: { origin: "https://evil.example" } });
  assert.equal(evil.status, 403); assert.equal(evil.headers.get("access-control-allow-origin"), null); assert.equal(evil.headers.get("vary"), "Origin");
  assert.equal((await call(env, "GET", `step?s=${st.session}&t=${st.token}`, { headers: { origin: "http://localhost:3000" } })).status, 200);
  assert.equal((await call(env, "GET", `step?s=${sl.session}&t=${sl.token}`, { headers: { origin: "http://localhost:3000" } })).status, 403);
  assert.equal((await call(env, "POST", "tap", { headers: { origin: "https://evil.example" }, body: { s: st.session, t: st.token, slot: 1 } })).status, 403);
  // The pad picture never gets CORS (an <img> can show it; page scripts can't read it).
  assert.equal((await call(env, "GET", `pad?s=${st.session}&t=${st.token}&i=0`, { headers: { origin: shop } })).headers.get("access-control-allow-origin"), null);
  // Business routes never answer CORS.
  const biz = await call(env, "GET", "events", { headers: { ...t.auth, origin: shop } });
  assert.equal(biz.status, 200); assert.equal(biz.headers.get("access-control-allow-origin"), null);
});

test("store scan: no PIN, secret key, publishable key, webhook secret or env secret is stored in the clear", async () => {
  const env = makeEnv(), whsec = newWhsec();
  const p = await seedProject(env, { webhook: { url: "https://hooks.example.com/pv", sec: seal(keysK.whenc, whsec) } });
  await setPin(env, p, "cust_42", "4821");
  const s = (await startSession(env, p, "cust_42")).data; await enterPin(env, s, "4821");
  const v = (await startSession(env, p, "cust_42", "veil")).data; const pr = await pairPhone(env, v);
  await call(env, "POST", "confirm", { body: { s: v.session, t: v.token, match: true } }); await enterVeil(env, v, pr.data.phone, "4821");
  const demo = await call(env, "POST", "demo/enrol", { body: { pin: "9731" } });
  const dump = env.store.dump();
  for (const secret of [p.sk, p.pk, whsec, SECRET, demo.data.secret_key, s.token, v.token, pr.data.phone, "4821", "9731"])
    assert.ok(!dump.includes(secret), "found in store: " + secret.slice(0, 12));
  assert.ok(![...env.store.m.keys()].some((k) => k.startsWith("ses/")), "finished sessions leave no layouts or taps behind");
  // The end user's id is only in results and events (the contract returns it); account records are keyed by an HMAC.
  for (const [k, { raw }] of env.store.m) if (raw.includes("cust_42") || k.includes("cust_42")) assert.match(k, /^(res|evt)\//);
});

test("webhooks: signed with t and v1 = HMAC-SHA256(whsec, t.body); stale, tampered or wrong-secret checks fail", async () => {
  const env = makeEnv(), whsec = newWhsec();
  const p = await seedProject(env, { webhook: { url: "https://hooks.example.com/pv", sec: seal(keysK.whenc, whsec) } });
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data; await enterPin(env, s, "4821");
  assert.equal(env.world.sent.length, 1);
  const { url, headers, body } = env.world.sent[0];
  assert.equal(url, "https://hooks.example.com/pv");
  const sig = headers["pinveil-signature"];
  assert.match(sig, /^t=\d+,v1=[0-9a-f]{64}$/);
  const ev = JSON.parse(body);
  assert.equal(ev.type, "pin.verified"); assert.equal(ev.data.session, s.session);
  assert.ok(!body.includes("4821") && !body.includes("lays") && !body.includes("taps"));
  const t = Number(sig.slice(2, sig.indexOf(","))) * 1000;
  assert.equal(verifySignature(sig, body, whsec, { now: t }), true);
  assert.equal(verifySignature(sig, body, whsec, { now: t + 299_000 }), true);
  assert.equal(verifySignature(sig, body, whsec, { now: t + 301_000 }), false);          // stale
  assert.equal(verifySignature(sig, body.replace("pin.verified", "pin.failed"), whsec, { now: t }), false);
  assert.equal(verifySignature(sig, body, newWhsec(), { now: t }), false);
  assert.equal(verifySignature("t=abc,v1=00", body, whsec, { now: t }), false);
  const flipped = sig.slice(0, -1) + (sig.endsWith("0") ? "1" : "0");
  assert.equal(verifySignature(flipped, body, whsec, { now: t }), false);
});

test("webhooks: a failed delivery is queued and retried (1 min, 10 min, 1 h, 6 h, 24 h, +-10% jitter), then dropped; private hosts never called", async () => {
  const env = makeEnv(), whsec = newWhsec();
  const p = await seedProject(env, { webhook: { url: "https://hooks.example.com/pv", sec: seal(keysK.whenc, whsec) } });
  await setPin(env, p, "u", "4821");
  env.world.setReply(500);
  const s = (await startSession(env, p, "u")).data; await enterPin(env, s, "4821");
  const queued = () => [...env.store.m.keys()].filter((k) => k.startsWith("whq/"));
  assert.equal(queued().length, 1);
  const ctx = (now) => ({ store: env.store, now, k: keysK, fetch: env.world.fetch, lookup: env.world.lookup });
  assert.equal(await processQueue(ctx(T0 + 53_000)), 0); assert.equal(env.world.sent.length, 1);   // not due (60 s - 10%)
  let now = T0;
  for (const wait of RETRY_S) { now += wait * 1100; await processQueue(ctx(now)); }
  assert.equal(env.world.sent.length, 1 + RETRY_S.length); assert.equal(queued().length, 0);     // 1 + 5 retries, then dropped
  env.world.setReply(200);
  const s2 = (await startSession(env, p, "u")).data; env.world.setReply("throw"); await enterPin(env, s2, "4821");
  env.world.setReply(200);
  assert.equal(await processQueue(ctx(T0 + 67_000)), 1); assert.equal(queued().length, 0);
  // The SSRF guard: a host that resolves inside a private network is never POSTed to.
  const q = await seedProject(env, { webhook: { url: "https://private.example.com/x", sec: seal(keysK.whenc, whsec) } });
  await setPin(env, q, "u", "4821");
  const before = env.world.sent.length, s3 = (await startSession(env, q, "u")).data; await enterPin(env, s3, "4821");
  assert.equal(env.world.sent.length, before);
});

test("plan limits: 402 when the month's live sessions are used up, for modes the plan lacks, and for test keys' own cap", async () => {
  const env = makeEnv(), m = month(T0);
  const free = await seedProject(env, { mode: "live" });
  await setPin(env, free, "u", "4821");
  assert.equal((await startSession(env, free, "u", "veil")).data.error.code, "plan_feature");
  await env.store.setJSON(`use/${free.pid}/${m}`, { live: 999, test: 0 });
  const s = (await startSession(env, free, "u")).data; await enterPin(env, s, "4821");
  const over = await startSession(env, free, "u");
  assert.equal(over.status, 402); assert.equal(over.data.error.code, "plan_limit");
  assert.equal((await startSession({ ...env, now: Date.UTC(2027, 0, 1) }, free, "u")).status, 200);     // new month
  const t = await seedProject(env);
  await setPin(env, t, "u", "4821");
  await env.store.setJSON(`use/${t.pid}/${m}`, { live: 0, test: 10_000 });
  assert.equal((await startSession(env, t, "u")).status, 402);
});

test("usage: each finished session counts once, live and test apart", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  for (const pin of ["4821", "1357"]) { const s = (await startSession(env, p, "u")).data; await enterPin(env, s, pin); }
  await startSession(env, p, "u");                                     // started but not finished: not counted
  assert.deepEqual(await env.store.get(`use/${p.pid}/${month(T0)}`, { type: "json" }).then((u) => [u.live, u.test]), [0, 2]);
});

test("rate limits: 240 requests a minute per IP, 60 sessions a minute per project, 20 demo pads an hour per IP", async () => {
  const env = makeEnv();
  let last;
  for (let i = 0; i < LIMITS.IP_PER_MIN + 1; i++) last = await call(env, "GET", "step?s=x&t=y");
  assert.equal(last.status, 429); assert.equal(last.data.error.code, "rate_limited");
  assert.notEqual((await call(env, "GET", "step?s=x&t=y", { now: T0 + 60_001 })).status, 429);
  _reset();
  const p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  for (let i = 0; i < LIMITS.SESSIONS_PER_MIN; i++) assert.equal((await startSession({ ...env, ip: freshIp() }, p, "u")).status, 200);
  assert.equal((await startSession({ ...env, ip: freshIp() }, p, "u")).status, 429);
  assert.equal((await startSession({ ...env, ip: freshIp(), now: T0 + 60_000 }, p, "u")).status, 200);
  const ip = freshIp();
  for (let i = 0; i < LIMITS.ENROL_PER_HOUR; i++) assert.equal((await call({ ...env, ip }, "POST", "demo/enrol", { body: { pin: "9731" } })).status, 200);
  assert.equal((await call({ ...env, ip }, "POST", "demo/enrol", { body: { pin: "9731" } })).status, 429);
});

test("demo enrol: a throwaway test project that works for an hour, then its key is refused", async () => {
  const env = makeEnv();
  assert.equal((await call(env, "POST", "demo/enrol", { body: { pin: "1111" } })).data.error.code, "weak_pin");
  const d = await call(env, "POST", "demo/enrol", { body: { pin: "9731" } });
  assert.equal(d.status, 200); assert.match(d.data.secret_key, /^pv_secret_test_/); assert.equal(d.data.user, "demo");
  assert.equal(Date.parse(d.data.expires_at), T0 + LIMITS.DEMO_MS);
  const p = { auth: { authorization: "Bearer " + d.data.secret_key } };
  const s = (await startSession(env, p, "demo", "veil")).data;
  const pr = await pairPhone(env, s);
  await call(env, "POST", "confirm", { body: { s: s.session, t: s.token, match: true } });
  await enterVeil(env, s, pr.data.phone, "9731");
  assert.equal((await verify(env, p, s.session)).data.result, "match");
  assert.equal((await startSession({ ...env, now: T0 + LIMITS.DEMO_MS + 1 }, p, "demo")).status, 401);
});

test("sessions: bad mode, bad metadata, missing PIN, sizes", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  assert.equal((await startSession(env, p, "u", "pinpad")).data.error.code, "invalid_mode");
  for (const metadata of [[], "x", Object.fromEntries(Array.from({ length: 11 }, (_, i) => ["k" + i, "v"])), { k: 1 }, { "bad key": "v" }, { k: "x".repeat(201) }])
    assert.equal((await startSession(env, p, "u", "shuffle", { metadata })).data.error.code, "invalid_metadata");
  assert.equal((await startSession(env, p, "u", "shuffle", { metadata: JSON.parse('{"__proto__":"x"}') })).data.error.code, "invalid_metadata");
  assert.equal((await startSession(env, p, "nobody")).status, 404);
  const s = await startSession(env, p, "u");
  assert.equal(Date.parse(s.data.expires_at), T0 + LIMITS.SESSION_MS);
});
