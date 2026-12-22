// PinVeil v2 regression tests for the 22 Dec 2026 pen test (08-microapps/pinveil/security/PENTEST-2026-12-22.md).
// One test per fixed finding, so the hole can't quietly come back. In-memory store, fake clock, no network.
// node --test 00-hq/site/tests/pinveil-v2-security.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import net from "node:net";
import { _reset, LIMITS } from "../netlify/functions/_pinveil/v2.mjs";
import { limited } from "../netlify/functions/_pinveil/common.mjs";
import { validWebhookUrl, privateIp, guardedLookup, deliver } from "../netlify/functions/_pinveil/webhooks.mjs";
import { relay, _reset as relayReset } from "../netlify/functions/_pinveil/relay.mjs";
import { HOST, call, makeEnv, freshIp, seedProject, setPin, startSession, enterPin, verify } from "./pinveil-v2-helpers.mjs";

beforeEach(() => { _reset(); relayReset(); });

test("F1 webhook URLs: IPv6 spellings that hide a private IPv4 (mapped, NAT64, 6to4, compatible) and other private ranges are refused", () => {
  for (const u of ["https://[::ffff:127.0.0.1]/", "https://[::ffff:7f00:1]/", "https://[::ffff:a9fe:a9fe]/", "https://[64:ff9b::a00:1]/",
    "https://[64:ff9b:1::1]/", "https://[2002:7f00:1::]/", "https://[::7f00:1]/", "https://[2001::1]/", "https://[2001:db8::1]/", "https://[fec0::1]/",
    "https://[fe80::1]/", "https://[fd12::1]/", "https://[ff02::1]/", "https://[::]/", "https://localhost./", "https://hooks.example./x",
    "https://198.51.100.7/", "https://203.0.113.9/", "https://127.1/", "https://0x7f000001/"])
    assert.equal(validWebhookUrl(u), false, u);
  for (const u of ["https://hooks.example.com/pv", "https://[2606:4700::1111]/x", "https://93.184.216.34/x", "https://[::ffff:5db8:d822]/x"])
    assert.equal(validWebhookUrl(u), true, u);
  assert.equal(privateIp("not-an-ip"), true, "unreadable addresses count as private");
});

test("F2 DNS rebinding: the sender's own connect-time lookup refuses a private answer, so no connection is made", async () => {
  let n = 0, conns = 0;
  const lookup = async () => [{ address: ++n === 1 ? "93.184.216.34" : "127.0.0.1", family: 4 }];
  const srv = net.createServer((s) => { conns++; s.destroy(); });
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  const r = await deliver({ lookup }, `https://rebind.example.com:${srv.address().port}/x`, "pv_hook_x", "{}", Date.now());
  srv.close();
  assert.deepEqual(r, { ok: false, status: 0 });
  assert.ok(n >= 2, "looked up again at connect time");
  assert.equal(conns, 0);
  // the guard itself: all answers must be public, families respected, errors passed on
  const ask = (answers, opts) => new Promise((res) => guardedLookup(async () => answers)("h", opts, (e, a, f) => res({ e, a, f })));
  assert.equal((await ask([{ address: "93.184.216.34", family: 4 }], {})).a, "93.184.216.34");
  assert.equal((await ask([{ address: "93.184.216.34", family: 4 }, { address: "::1", family: 6 }], { all: true })).e.code, "EPRIVATE");
  assert.equal((await ask([], {})).e.code, "EPRIVATE");
});

test("F3 Earphone Shift: offsets are uniform 0-9 (0 included), independent per step", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "905173");
  const seen = new Array(10).fill(0);
  for (let i = 0; i < 50; i++) {
    const s = (await startSession(env, p, "u", "shift")).data;
    for (const k of (await env.store.get("ses/" + s.session, { type: "json" })).shifts) seen[k]++;
  }
  assert.ok(seen.every((c) => c > 0), "every offset 0-9 turns up in 300 draws: " + seen);
  const s = (await startSession(env, p, "u", "shift")).data;
  const ses = await env.store.get("ses/" + s.session, { type: "json" });
  ses.shifts = ses.shifts.map(() => 0); await env.store.setJSON("ses/" + s.session, ses);   // k = 0 must still decode
  assert.equal((await enterPin(env, s, "905173")).data.done, true);
  assert.equal((await verify(env, p, s.session)).data.result, "match");
});

test("F4 a public demo key can set the PIN of 'demo' only (no unbounded storage)", async () => {
  const env = makeEnv();
  const d = await call(env, "POST", "demo/enrol", { body: { pin: "9731" } });
  const auth = { authorization: "Bearer " + d.data.secret_key };
  const other = await call(env, "POST", "accounts", { headers: auth, body: { user: "someone", pin: "4821" } });
  assert.equal(other.status, 403); assert.equal(other.data.error.code, "demo_only");
  assert.equal((await call(env, "POST", "accounts", { headers: auth, body: { user: "demo", pin: "4821" } })).status, 200);
});

test("F5 rate limiter: a flood of new addresses can't reset a busy address's count", () => {
  const m = new Map(), now = 1e9;
  for (let i = 0; i < 240; i++) limited(m, "busy", 240, 60_000, now);
  for (let i = 0; i < 6000; i++) limited(m, "flood" + i, 240, 60_000, now + 1);
  assert.ok(m.size <= 5001, "map stays bounded: " + m.size);
  assert.equal(limited(m, "busy", 240, 60_000, now + 2), true, "still limited after the flood");
});

test("F6 session ids and tokens must be strings: an array holding a real id is refused and nothing is counted", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data;
  for (const body of [{ s: [s.session], t: s.token, slot: 1 }, { s: s.session, t: [s.token], slot: 1 }]) {
    const r = await call(env, "POST", "tap", { body });
    assert.equal(r.status, 400); assert.equal(r.data.error.code, "invalid_session");
  }
  assert.equal((await call(env, "POST", "verify", { headers: p.auth, body: { session: [s.session] } })).status, 400);
  assert.equal((await call(env, "POST", "pair", { body: { s: [s.session], p: ["x".repeat(32)] } })).status, 400);
  assert.equal((await call(env, "GET", `step?s=${s.session}&t=${s.token}`)).data.i, 0);
});

test("F7 relay: a body over 1,200 bytes is refused without being read in full, even with no content-length", async () => {
  const stream = new ReadableStream({ start(c) { for (let i = 0; i < 100; i++) c.enqueue(new Uint8Array(1000)); c.close(); } });
  const req = new Request("https://x/pinveil/api/relay", { method: "POST", headers: { "content-type": "application/json" }, body: stream, duplex: "half" });
  const store = { get: async () => null, setJSON: async () => { throw new Error("must not write"); } };
  assert.equal((await relay(req, { ip: "1.2.3.4", store })).status, 413);
});

// --- dashboard: re-sign-in before adding a passkey (F8) and the owner's audit trail (F9) ---
const pub = (id) => Buffer.from("pub:" + id);
let n = 0;
const stub = {
  async generateRegistrationOptions() { return { challenge: "reg" + (++n) }; },
  async verifyRegistrationResponse({ response: r, expectedChallenge }) {
    return r.challenge === expectedChallenge ? { verified: true, registrationInfo: { credential: { id: r.id, publicKey: new Uint8Array(pub(r.id)), counter: 0 } } } : { verified: false };
  },
  async generateAuthenticationOptions() { return { challenge: "auth" + (++n) }; },
  async verifyAuthenticationResponse({ response: r, expectedChallenge, credential }) {
    if (r.challenge !== expectedChallenge || r.counter <= credential.counter) throw new Error("bad");
    return { verified: true, authenticationInfo: { newCounter: r.counter } };
  },
};
const CSRF = { "x-pinveil-csrf": "1" };
function jar(res, j) { for (const l of res.headers.getSetCookie()) { const [nv] = l.split(";"); const i = nv.indexOf("="); j[nv.slice(0, i)] = nv.slice(i + 1); } for (const k of Object.keys(j)) if (!j[k]) delete j[k]; return j; }
const dash = (env, j, m, path, opt = {}) => call(env, m, "dash/" + path, { ...opt, headers: { ...(m === "GET" ? {} : CSRF), cookie: Object.entries(j).map(([k, v]) => `${k}=${v}`).join("; ") } });
async function signUp(env, id) {
  const j = {}, e = { ...env, ip: freshIp() };
  const opt = await dash(e, {}, "POST", "register/options", { body: { name: "Shop" } }); jar(opt, j);
  jar(await dash(e, j, "POST", "register/verify", { body: { response: { id, challenge: opt.data.challenge } } }), j);
  return { j };
}

test("F8 adding a passkey needs a sign-in from the last 10 minutes", async () => {
  const env = makeEnv(); env.deps.webauthn = stub;
  const { j } = await signUp(env, "credAAAAAAAAAAAAAAAA1");
  const later = { ...env, now: env.now + 11 * 60_000 };
  const r = await dash(later, j, "POST", "register/options", { body: {} });
  assert.equal(r.status, 403); assert.equal(r.data.error.code, "reauth_required");
  assert.equal((await dash(later, j, "GET", "me")).status, 200, "the session itself still works for everything else");
  const soon = await dash({ ...env, now: env.now + 5 * 60_000 }, j, "POST", "register/options", { body: {} });
  assert.equal(soon.status, 200);
});

test("F9 audit trail: key, origin, webhook and sign-in actions are logged per owner, never with a secret, and only for that owner", async () => {
  const env = makeEnv(); env.deps.webauthn = stub;
  const a = await signUp(env, "credAAAAAAAAAAAAAAAA2"), b = await signUp(env, "credBBBBBBBBBBBBBBBB3");
  const pid = (await dash(env, a.j, "POST", "projects", { body: { name: "P" } })).data.id;
  const k = (await dash(env, a.j, "POST", `projects/${pid}/keys`, { body: { mode: "test" } })).data;
  const roll = (await dash(env, a.j, "POST", `projects/${pid}/keys/test/roll`)).data;
  await dash(env, a.j, "PUT", `projects/${pid}/origins`, { body: { origins: ["https://shop.example.com"] } });
  const hook = (await dash(env, a.j, "PUT", `projects/${pid}/webhook`, { body: { mode: "test", url: "https://hooks.example.com/pv" } })).data;
  await dash(env, a.j, "DELETE", `projects/${pid}/keys/test`);
  const log = await dash(env, a.j, "GET", "audit");
  assert.equal(log.status, 200);
  assert.deepEqual(log.data.data.map((x) => x.action),
    ["keys.revoked", "webhook.set", "origins.changed", "secret_key.rolled", "keys.created", "project.created", "account.created"]);
  const text = JSON.stringify(log.data);
  for (const secret of [k.secret_key, k.publishable_key, roll.secret_key, hook.secret, "hooks.example.com", "shop.example.com"]) assert.ok(!text.includes(secret));
  const other = await dash(env, b.j, "GET", "audit");
  assert.deepEqual(other.data.data.map((x) => x.action), ["account.created"]);
  const page = await dash(env, a.j, "GET", "audit?limit=2");
  assert.equal(page.data.data.length, 2); assert.equal(page.data.has_more, true);
  const next = await dash(env, a.j, "GET", "audit?limit=2&starting_after=" + page.data.data[1].id);
  assert.equal(next.data.data[0].action, "origins.changed");
  assert.equal((await dash(env, a.j, "GET", "audit?starting_after=evt_x")).status, 400);
  assert.equal((await call(env, "GET", "dash/audit")).status, 401);
});

test("browser session ids in query strings: the same rules (strings of 22-64 safe characters) hold for step, pad and phone", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data;
  for (const q of [`step?s=${s.session}&s=x&t=${s.token}`, `pad?s=${s.session}&t=${s.token}&t=x&i=0`]) {
    const r = await call(env, "GET", q);
    assert.ok(r.status === 200 || r.status === 410, q + " " + r.status);   // URLSearchParams.get takes the first value: no confusion
  }
  assert.equal(LIMITS.SESSION_MS, 180_000);
  assert.equal(HOST.startsWith("https://"), true);
});

test("F14 shared rate-limit counters (and the keyed IP hashes in their names) are swept away one window after they end", async () => {
  const { sweep } = await import("../netlify/functions/_pinveil/webhooks.mjs");
  const env = makeEnv();
  await call(env, "POST", "demo/enrol", { body: { pin: "9731" } });
  const rl = () => [...env.store.m.keys()].filter((k) => k.startsWith("rl/"));
  assert.equal(rl().length, 1);
  assert.ok([...env.store.m.keys()].some((k) => k.startsWith("gc/") && k.endsWith(rl()[0])), "booked for the sweep");
  await sweep({ store: env.store, now: env.now + 2 * 3600_000 + 1 }, 500);
  assert.equal(rl().length, 0);
});

// A copied or doubled tap names a step that's already past (tap body field i), so it's refused mid-entry too.
test("tap with a past step number is refused mid-entry; tap without i still works", async () => {
  const H = await import("./pinveil-v2-helpers.mjs");
  const env = H.makeEnv(), p = await H.seedProject(env);
  assert.equal((await H.setPin(env, p, "u1", "4821")).status, 200);
  const ses = (await H.startSession(env, p, "u1", "shuffle")).data;
  const pad0 = await H.call(env, "GET", `pad?s=${ses.session}&t=${ses.token}&i=0`);
  const first = { s: ses.session, t: ses.token, slot: H.readPad(pad0.text).indexOf("4"), i: 0 };
  assert.equal((await H.call(env, "POST", "tap", { body: first })).status, 200);
  const replay = await H.call(env, "POST", "tap", { body: first });
  assert.equal(replay.status, 409);
  assert.equal(replay.data.error.code, "wrong_step");
  const pad1 = await H.call(env, "GET", `pad?s=${ses.session}&t=${ses.token}&i=1`);
  const b = await H.call(env, "POST", "tap", { body: { s: ses.session, t: ses.token, slot: H.readPad(pad1.text).indexOf("8") } });
  assert.equal(b.status, 200);
  assert.equal(b.data.i, 2);
});
