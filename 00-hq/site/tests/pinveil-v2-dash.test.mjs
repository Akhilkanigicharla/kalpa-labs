// PinVeil v2 dashboard backend (/pinveil/api/v1/dash/*): passkey sign-up and sign-in, the signed session cookie
// (tamper, expiry, sign-out), CSRF header, projects, keys (shown once, roll, revoke), origins, webhook, usage, events,
// plan, and that one owner can never reach another owner's project.
// node --test 00-hq/site/tests/pinveil-v2-dash.test.mjs   (in-memory store, fake clock, no network)
//
// WHAT IS STUBBED: only the four @simplewebauthn/server functions (generateRegistrationOptions,
// verifyRegistrationResponse, generateAuthenticationOptions, verifyAuthenticationResponse), passed in through
// handle()'s deps.webauthn. They stand for a real authenticator's signature maths, which needs a browser or a device.
// The stub still checks what the real library checks for us: the challenge we issued, our origin and RP ID, user
// verification, the credential's public key and a rising counter. Everything around it is the real code: challenge
// storage and single use, the signed cookies, the credential index, owner records, counters and every route.
// The last test calls the REAL library's option generators (they run offline) to check our passkey settings.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { _reset } from "../netlify/functions/_pinveil/v2.mjs";
import { verifySignature } from "../netlify/functions/_pinveil/webhooks.mjs";
import * as passkeys from "../netlify/functions/_pinveil/passkeys.mjs";
import { HOST, T0, call, makeEnv, freshIp, setPin, startSession, enterPin } from "./pinveil-v2-helpers.mjs";

beforeEach(() => _reset());

// --- Fake authenticator + library stub ---------------------------------------------------------------------------
const pub = (id) => Buffer.from("pub:" + id);
let chalN = 0;
const stub = {
  async generateRegistrationOptions(o) { return { challenge: "regchal" + (++chalN), rp: { id: o.rpID, name: o.rpName }, user: { name: o.userName }, excludeCredentials: o.excludeCredentials }; },
  async verifyRegistrationResponse({ response: r, expectedChallenge, expectedOrigin, expectedRPID, requireUserVerification }) {
    const ok = r && r.challenge === expectedChallenge && r.origin === expectedOrigin && r.rpID === expectedRPID && (r.uv || !requireUserVerification);
    return ok ? { verified: true, registrationInfo: { credential: { id: r.id, publicKey: new Uint8Array(pub(r.id)), counter: 0, transports: ["internal"] } } } : { verified: false };
  },
  async generateAuthenticationOptions(o) { return { challenge: "authchal" + (++chalN), rpId: o.rpID, userVerification: o.userVerification }; },
  async verifyAuthenticationResponse({ response: r, expectedChallenge, expectedOrigin, expectedRPID, requireUserVerification, credential }) {
    const ok = r.challenge === expectedChallenge && r.origin === expectedOrigin && r.rpID === expectedRPID && (r.uv || !requireUserVerification) &&
      r.id === credential.id && r.sig === "signed-by:" + Buffer.from(credential.publicKey).toString() && r.counter > credential.counter;
    if (!ok) throw new Error("Signature did not verify");
    return { verified: true, authenticationInfo: { newCounter: r.counter } };
  },
};
const authenticator = (id) => ({
  register: (challenge, over = {}) => ({ id, challenge, origin: HOST, rpID: new URL(HOST).hostname, uv: true, ...over }),
  sign: (challenge, counter, over = {}) => ({ id, challenge, origin: HOST, rpID: new URL(HOST).hostname, uv: true, counter, sig: "signed-by:" + pub(id).toString(), ...over }),
});
const credId = () => "cred" + Math.random().toString(36).slice(2).padEnd(14, "x") + "AAAA";

// --- Cookie jar helpers ------------------------------------------------------------------------------------------
const CSRF = { "x-pinveil-csrf": "1" };
function jar(res, into = {}) {
  for (const line of res.headers.getSetCookie()) { const [nv] = line.split(";"); const i = nv.indexOf("="); into[nv.slice(0, i)] = nv.slice(i + 1); }
  for (const k of Object.keys(into)) if (!into[k]) delete into[k];
  return into;
}
const cookieHdr = (j) => ({ cookie: Object.entries(j).map(([k, v]) => `${k}=${v}`).join("; ") });
const env0 = () => { const e = makeEnv(); e.deps.webauthn = stub; return e; };
const dash = (env, j, method, path, opt = {}) =>
  call(env, method, "dash/" + path, { ...opt, headers: { ...(method === "GET" ? {} : CSRF), ...cookieHdr(j), ...(opt.headers || {}) } });

async function signUp(env, name = "Asha's Café", id = credId()) {
  const j = {}, ip = freshIp();
  const o = await dash({ ...env, ip }, j, "POST", "register/options", { body: { name } });
  assert.equal(o.status, 200, JSON.stringify(o.data)); jar(o, j);
  const v = await dash({ ...env, ip }, j, "POST", "register/verify", { body: { response: authenticator(id).register(o.data.challenge) } });
  assert.equal(v.status, 200, JSON.stringify(v.data)); jar(v, j);
  return { j, id, owner: v.data.owner };
}
async function newProject(env, j, name = "Main shop") {
  const r = await dash(env, j, "POST", "projects", { body: { name } });
  assert.equal(r.status, 201, JSON.stringify(r.data));
  return r.data.id;
}

// --- Tests -------------------------------------------------------------------------------------------------------
test("sign-up with a passkey: one-time challenge, secure cookies, 12 h session", async () => {
  const env = env0(), j = {}, a = authenticator(credId());
  assert.equal((await call(env, "POST", "dash/register/options", { body: { name: "Shop" } })).data.error.code, "csrf_failed");
  assert.equal((await dash(env, j, "POST", "register/options", { body: { name: "  " } })).data.error.code, "invalid_name");
  const o = await dash(env, j, "POST", "register/options", { body: { name: "Shop\u202e" } });
  assert.equal(o.data.user.name, "Shop");                                  // bidi / control characters stripped
  const chal = o.headers.getSetCookie()[0];
  assert.match(chal, /^__Host-pv_chal=[^;]+; Path=\/; HttpOnly; Secure; SameSite=Strict; Max-Age=300$/);
  jar(o, j);
  const bad = await dash(env, j, "POST", "register/verify", { body: { response: a.register("not-the-challenge") } });
  assert.equal(bad.data.error.code, "passkey_failed");
  // The failed try used the challenge up: start again.
  assert.equal((await dash(env, j, "POST", "register/verify", { body: { response: a.register(o.data.challenge) } })).data.error.code, "challenge_missing");
  const o2 = await dash(env, j, "POST", "register/options", { body: { name: "Shop" } }); jar(o2, j);
  assert.equal((await dash(env, j, "POST", "register/verify", { body: { response: a.register(o2.data.challenge, { origin: "https://evil.example" }) } })).data.error.code, "passkey_failed");
  const o3 = await dash(env, j, "POST", "register/options", { body: { name: "Shop" } }); jar(o3, j);
  assert.equal((await dash(env, j, "POST", "register/verify", { body: { response: a.register(o3.data.challenge, { uv: false }) } })).data.error.code, "passkey_failed");
  const o4 = await dash(env, j, "POST", "register/options", { body: { name: "Shop" } }); jar(o4, j);
  const v = await dash(env, j, "POST", "register/verify", { body: { response: a.register(o4.data.challenge) } });
  assert.equal(v.status, 200);
  const sess = v.headers.getSetCookie().find((l) => l.startsWith("__Host-pv_dash="));
  assert.match(sess, /; Path=\/; HttpOnly; Secure; SameSite=Strict; Max-Age=43200$/);
  jar(v, j);
  const me = await dash(env, j, "GET", "me");
  assert.equal(me.status, 200); assert.equal(me.data.plan, "free"); assert.equal(me.data.passkeys.length, 1);
  assert.ok(!JSON.stringify(me.data).includes(a.register("").id), "full credential id isn't echoed");
  assert.equal((await dash({ ...env, now: T0 + 12 * 3600_000 + 1 }, j, "GET", "me")).status, 401);
  // The same passkey can't make a second account.
  const o5 = await dash(env, {}, "POST", "register/options", { body: { name: "Other" } });
  const j5 = jar(o5);
  assert.equal((await dash(env, j5, "POST", "register/verify", { body: { response: a.register(o5.data.challenge) } })).status, 409);
});

test("sign-in with a passkey: counter must rise, unknown or wrongly signed passkeys refused, challenge used once", async () => {
  const env = env0(), { id } = await signUp(env), a = authenticator(id);
  const j = {}, o = await dash(env, j, "POST", "login/options", { body: {} }); jar(o, j);
  const ok = await dash(env, j, "POST", "login/verify", { body: { response: a.sign(o.data.challenge, 1) } });
  assert.equal(ok.status, 200); jar(ok, j);
  assert.equal((await dash(env, j, "GET", "me")).data.passkeys[0].last_used, new Date(T0).toISOString());
  assert.equal((await dash(env, j, "POST", "login/verify", { body: { response: a.sign(o.data.challenge, 2) } })).data.error.code, "challenge_missing");
  const tries = [a.sign("x", 2), a.sign(null, 1), authenticator(credId()).sign(null, 5), a.sign(null, 2, { sig: "forged" }), a.sign(null, 2, { origin: "https://evil.example" }), { id: "!!" }];
  for (const r of tries) {
    const jj = {}, oo = await dash(env, jj, "POST", "login/options", { body: {} }); jar(oo, jj);
    const resp = r.challenge === null ? { ...r, challenge: oo.data.challenge } : r;
    const res = await dash(env, jj, "POST", "login/verify", { body: { response: resp } });
    assert.equal(res.status, 401, JSON.stringify(resp)); assert.equal(res.data.error.code, "passkey_failed");
  }
  const jj = {}, oo = await dash(env, jj, "POST", "login/options", { body: {} }); jar(oo, jj);
  assert.equal((await dash(env, jj, "POST", "login/verify", { body: { response: a.sign(oo.data.challenge, 1) } })).status, 401);   // counter didn't rise: cloned key
  assert.equal((await dash(env, {}, "POST", "login/verify", { body: { response: a.sign("x", 9) } })).data.error.code, "challenge_missing");
});

test("cookie: tampered, forged with another key, or signed out = signed out", async () => {
  const env = env0(), { j } = await signUp(env);
  const raw = j["__Host-pv_dash"], [sid, exp, mac] = raw.split(".");
  const flip = (s) => s.slice(0, -1) + (s.endsWith("A") ? "B" : "A");
  for (const v of [flip(raw), `${sid}.${Number(exp) + 999999}.${mac}`, `${flip(sid)}.${exp}.${mac}`, "", "a.b", "x".repeat(300),
    `${sid}.${exp}.` + createHmac("sha256", "another-key").update(`${sid}.${exp}`).digest("base64url")]) {
    const r = await dash(env, { "__Host-pv_dash": v }, "GET", "me");
    assert.equal(r.status, 401, v); assert.equal(r.data.error.code, "signed_out");
  }
  assert.equal((await dash(env, j, "GET", "me")).status, 200);
  const out = await dash(env, j, "POST", "logout");
  assert.equal(out.status, 204); assert.match(out.headers.getSetCookie()[0], /^__Host-pv_dash=; .*Max-Age=0$/);
  assert.equal((await dash(env, j, "GET", "me")).status, 401);        // the old cookie still has a good MAC, but the session is gone
});

test("CSRF: every state-changing dashboard route needs X-PinVeil-CSRF: 1 and (if sent) our own Origin", async () => {
  const env = env0(), { j } = await signUp(env), pid = await newProject(env, j);
  const routes = [["POST", "projects", { name: "x" }], ["PATCH", "projects/" + pid, { name: "y" }], ["POST", `projects/${pid}/keys`, { mode: "test" }],
    ["PUT", `projects/${pid}/origins`, { origins: [] }], ["PUT", `projects/${pid}/webhook`, { mode: "test", url: null }],
    ["DELETE", `projects/${pid}/keys/test`], ["POST", "logout"], ["POST", "login/options", {}], ["POST", "register/options", { name: "x" }]];
  for (const [m, path, body] of routes) {
    const noHdr = await call(env, m, "dash/" + path, { headers: cookieHdr(j), body });
    assert.equal(noHdr.status, 403, m + " " + path); assert.equal(noHdr.data.error.code, "csrf_failed");
    const wrong = await call(env, m, "dash/" + path, { headers: { ...cookieHdr(j), "x-pinveil-csrf": "yes" }, body });
    assert.equal(wrong.status, 403);
    const cross = await call(env, m, "dash/" + path, { headers: { ...cookieHdr(j), ...CSRF, origin: "https://evil.example" }, body });
    assert.equal(cross.status, 403);
  }
  assert.equal((await dash(env, j, "GET", "projects", { headers: { origin: HOST } })).status, 200);
  assert.equal((await dash(env, j, "PATCH", "projects/" + pid, { body: { name: "Renamed" }, headers: { origin: HOST } })).data.name, "Renamed");
});

test("projects: create, list, rename; the Free plan holds one project", async () => {
  const env = env0(), { j } = await signUp(env);
  assert.equal((await dash(env, {}, "GET", "projects")).status, 401);
  const pid = await newProject(env, j, "Main shop");
  assert.match(pid, /^prj_[A-Za-z0-9_-]{22}$/);
  const second = await dash(env, j, "POST", "projects", { body: { name: "Second" } });
  assert.equal(second.status, 402); assert.equal(second.data.error.code, "plan_limit");
  const list = await dash(env, j, "GET", "projects");
  assert.deepEqual(list.data.data.map((p) => p.name), ["Main shop"]);
  assert.equal((await dash(env, j, "PATCH", "projects/" + pid, { body: { name: "x".repeat(61) } })).data.error.code, "invalid_name");
  assert.equal((await dash(env, j, "PATCH", "projects/" + pid, { body: { name: "Shop ✨ ünïcode" } })).data.name, "Shop ✨ ünïcode");
  const plan = await dash(env, j, "GET", "plan");
  assert.equal(plan.data.billing, "off"); assert.equal(plan.data.plan, "free"); assert.equal(plan.data.monthly, 1000);
});

test("keys: secret shown once, only hints afterwards, roll cuts the old key off, revoke cuts both", async () => {
  const env = env0(), { j } = await signUp(env), pid = await newProject(env, j);
  assert.equal((await dash(env, j, "POST", `projects/${pid}/keys`, { body: { mode: "prod" } })).data.error.code, "invalid_mode");
  const k = (await dash(env, j, "POST", `projects/${pid}/keys`, { body: { mode: "test" } })).data;
  assert.match(k.secret_key, /^pv_secret_test_[A-Za-z0-9_-]{43}$/); assert.match(k.publishable_key, /^pv_pub_test_/);
  assert.equal((await dash(env, j, "POST", `projects/${pid}/keys`, { body: { mode: "test" } })).status, 409);
  const shown = JSON.stringify((await dash(env, j, "GET", "projects/" + pid)).data) + JSON.stringify((await dash(env, j, "GET", "projects")).data);
  assert.ok(!shown.includes(k.secret_key) && !shown.includes(k.publishable_key));
  assert.ok(shown.includes(k.secret_key.slice(0, 8) + "…" + k.secret_key.slice(-4)));
  const p = { auth: { authorization: "Bearer " + k.secret_key } };
  assert.equal((await setPin(env, p, "u", "4821")).status, 200);
  const rolled = (await dash(env, j, "POST", `projects/${pid}/keys/test/roll`)).data;
  assert.notEqual(rolled.secret_key, k.secret_key);
  assert.equal((await setPin(env, p, "u", "4821")).status, 401);
  const p2 = { auth: { authorization: "Bearer " + rolled.secret_key } };
  assert.equal((await setPin(env, p2, "u", "4821")).status, 200);
  assert.equal((await dash(env, j, "POST", `projects/${pid}/keys/live/roll`)).status, 404);
  assert.equal((await dash(env, j, "DELETE", `projects/${pid}/keys/test`)).status, 204);
  assert.equal((await setPin(env, p2, "u", "4821")).status, 401);
  const live = (await dash(env, j, "POST", `projects/${pid}/keys`, { body: { mode: "live" } })).data;
  assert.match(live.secret_key, /^pv_secret_live_/);
});

test("origins: exact https origins only; the preflight index follows the list", async () => {
  const env = env0(), { j } = await signUp(env), pid = await newProject(env, j);
  for (const bad of ["http://shop.example.com", "https://shop.example.com/", "https://shop.example.com/pay", "https://*.example.com", "https://u:p@shop.example.com", "shop.example.com", "javascript:alert(1)"]) {
    const r = await dash(env, j, "PUT", `projects/${pid}/origins`, { body: { origins: [bad] } });
    assert.equal(r.status, 400, bad); assert.equal(r.data.error.code, "invalid_origins");
  }
  assert.equal((await dash(env, j, "PUT", `projects/${pid}/origins`, { body: { origins: Array.from({ length: 21 }, (_, i) => `https://s${i}.example.com`) } })).status, 400);
  const set = await dash(env, j, "PUT", `projects/${pid}/origins`, { body: { origins: ["https://shop.example.com", "https://pay.example.com:8443", "https://shop.example.com"] } });
  assert.deepEqual(set.data.origins, ["https://shop.example.com", "https://pay.example.com:8443"]);
  assert.equal((await call(env, "OPTIONS", "tap", { headers: { origin: "https://shop.example.com" } })).status, 204);
  await dash(env, j, "PUT", `projects/${pid}/origins`, { body: { origins: ["https://pay.example.com:8443"] } });
  assert.equal((await call(env, "OPTIONS", "tap", { headers: { origin: "https://shop.example.com" } })).status, 403);
  assert.equal((await call(env, "OPTIONS", "tap", { headers: { origin: "https://pay.example.com:8443" } })).status, 204);
});

test("webhook: public https only, secret shown once, signed test event, roll, remove; live webhooks need a paid plan", async () => {
  const env = env0(), { j } = await signUp(env), pid = await newProject(env, j);
  for (const url of ["http://hooks.example.com/x", "https://127.0.0.1/x", "https://10.1.2.3/x", "https://[::1]/x", "https://localhost/x", "https://box.internal/x", "https://u:p@hooks.example.com/x", "ftp://hooks.example.com"]) {
    const r = await dash(env, j, "PUT", `projects/${pid}/webhook`, { body: { mode: "test", url } });
    assert.equal(r.status, 400, url); assert.equal(r.data.error.code, "invalid_url");
  }
  assert.equal((await dash(env, j, "PUT", `projects/${pid}/webhook`, { body: { mode: "live", url: "https://hooks.example.com/pv" } })).data.error.code, "plan_feature");
  const set = (await dash(env, j, "PUT", `projects/${pid}/webhook`, { body: { mode: "test", url: "https://hooks.example.com/pv" } })).data;
  assert.match(set.secret, /^pv_hook_/);
  const again = (await dash(env, j, "PUT", `projects/${pid}/webhook`, { body: { mode: "test", url: "https://hooks.example.com/v2" } })).data;
  assert.equal(again.secret, undefined);                                    // changing the URL keeps the secret, and doesn't show it
  assert.ok(!JSON.stringify((await dash(env, j, "GET", "projects/" + pid)).data).includes(set.secret));
  const t = await dash(env, j, "POST", `projects/${pid}/webhook/test/test`);
  assert.equal(t.data.delivered, true);
  const sent = env.world.sent.at(-1);
  assert.equal(sent.url, "https://hooks.example.com/v2");
  assert.equal(verifySignature(sent.headers["pinveil-signature"], sent.body, set.secret, { now: T0 }), true);
  assert.equal(JSON.parse(sent.body).type, "webhook.test");
  const rolled = (await dash(env, j, "POST", `projects/${pid}/webhook/test/roll`)).data;
  await dash(env, j, "POST", `projects/${pid}/webhook/test/test`);
  const sent2 = env.world.sent.at(-1);
  assert.equal(verifySignature(sent2.headers["pinveil-signature"], sent2.body, rolled.secret, { now: T0 }), true);
  assert.equal(verifySignature(sent2.headers["pinveil-signature"], sent2.body, set.secret, { now: T0 }), false);
  env.world.setReply(500);
  assert.deepEqual((await dash(env, j, "POST", `projects/${pid}/webhook/test/test`)).data.delivered, false);
  assert.equal((await dash(env, j, "PUT", `projects/${pid}/webhook`, { body: { mode: "test", url: null } })).status, 200);
  assert.equal((await dash(env, j, "POST", `projects/${pid}/webhook/test/test`)).status, 404);
});

test("usage and events: this month + 6 before, and paged events", async () => {
  const env = env0(), { j } = await signUp(env), pid = await newProject(env, j);
  const k = (await dash(env, j, "POST", `projects/${pid}/keys`, { body: { mode: "test" } })).data;
  const p = { auth: { authorization: "Bearer " + k.secret_key } };
  await setPin(env, p, "u", "4821");
  const s = (await startSession(env, p, "u")).data; await enterPin(env, s, "4821");
  for (let i = 0; i < 2; i++) await call(env, "POST", "accounts/u/unlock", { headers: p.auth, body: {} });
  const u = (await dash(env, j, "GET", `projects/${pid}/usage`)).data;
  assert.equal(u.months.length, 7); assert.equal(u.months[0].month, "2026-12"); assert.equal(u.months[6].month, "2026-06");
  assert.equal(u.months[0].test, 1); assert.equal(u.months[0].live, 0); assert.equal(u.limit, 1000);
  const p1 = (await dash(env, j, "GET", `projects/${pid}/events?mode=test&limit=2`)).data;
  assert.equal(p1.data.length, 2); assert.equal(p1.has_more, true);
  const p2 = (await dash(env, j, "GET", `projects/${pid}/events?mode=test&limit=2&starting_after=${p1.data[1].id}`)).data;
  assert.equal(p2.data.length, 1); assert.equal(p2.has_more, false);
  assert.equal(new Set([...p1.data, ...p2.data].map((e) => e.id)).size, 3);
  assert.equal((await dash(env, j, "GET", `projects/${pid}/events?mode=live`)).data.data.length, 0);
  for (const q of ["limit=0", "limit=101", "limit=abc", "starting_after=evt_x", "mode=prod"])
    assert.equal((await dash(env, j, "GET", `projects/${pid}/events?${q}`)).status, 400, q);
});

test("ownership: another owner gets 404 on every project route, and never sees the project listed", async () => {
  const env = env0(), a = await signUp(env, "A"), b = await signUp(env, "B");
  const pid = await newProject(env, a.j);
  await dash(env, a.j, "POST", `projects/${pid}/keys`, { body: { mode: "test" } });
  await dash(env, a.j, "PUT", `projects/${pid}/webhook`, { body: { mode: "test", url: "https://hooks.example.com/pv" } });
  const tries = [["GET", "projects/" + pid], ["PATCH", "projects/" + pid, { name: "mine" }], ["POST", `projects/${pid}/keys`, { mode: "live" }],
    ["POST", `projects/${pid}/keys/test/roll`], ["DELETE", `projects/${pid}/keys/test`], ["PUT", `projects/${pid}/origins`, { origins: ["https://b.example.com"] }],
    ["PUT", `projects/${pid}/webhook`, { mode: "test", url: "https://b.example.com/x" }], ["POST", `projects/${pid}/webhook/test/roll`],
    ["POST", `projects/${pid}/webhook/test/test`], ["GET", `projects/${pid}/usage`], ["GET", `projects/${pid}/events?mode=test`]];
  for (const [m, path, body] of tries) {
    const r = await dash(env, b.j, m, path, { body });
    assert.equal(r.status, 404, m + " " + path); assert.equal(r.data.error.code, "not_found");
  }
  assert.deepEqual((await dash(env, b.j, "GET", "projects")).data.data, []);
  assert.equal((await dash(env, a.j, "GET", "projects/" + pid)).data.name, "Main shop");
  for (const bad of ["prj_x", "../owner", "prj_" + "A".repeat(22)]) assert.equal((await dash(env, a.j, "GET", "projects/" + bad)).status, 404);
});

test("passkeys: a signed-in owner can add another; sign-ups are limited per IP", async () => {
  const env = env0(), { j } = await signUp(env), id2 = credId();
  const o = await dash(env, j, "POST", "register/options", { body: {} }); jar(o, j);
  const v = await dash(env, j, "POST", "register/verify", { body: { response: authenticator(id2).register(o.data.challenge) } });
  assert.equal(v.status, 200); assert.equal(v.data.owner.passkeys.length, 2);
  const jj = {}, oo = await dash(env, jj, "POST", "login/options", { body: {} }); jar(oo, jj);
  assert.equal((await dash(env, jj, "POST", "login/verify", { body: { response: authenticator(id2).sign(oo.data.challenge, 1) } })).status, 200);
  const ip = freshIp();
  for (let i = 0; i < 10; i++) assert.equal((await dash({ ...env, ip }, {}, "POST", "register/options", { body: { name: "S" + i } })).status, 200);
  assert.equal((await dash({ ...env, ip }, {}, "POST", "register/options", { body: { name: "S11" } })).status, 429);
});

test("real @simplewebauthn/server options (offline): discoverable passkey, user verification required, no attestation", async () => {
  const rp = passkeys.rpFor(new Request(HOST + "/pinveil/api/v1/dash/register/options"));
  assert.deepEqual(rp, { rpID: "kalpalabs.dpdns.org", origin: HOST, rpName: "PinVeil" });
  const reg = await passkeys.registrationOptions(passkeys.webauthn, rp, { userName: "Shop", userID: new Uint8Array(16), exclude: [] });
  assert.equal(reg.rp.id, "kalpalabs.dpdns.org"); assert.equal(reg.attestation, "none");
  assert.equal(reg.authenticatorSelection.residentKey, "required"); assert.equal(reg.authenticatorSelection.userVerification, "required");
  assert.match(reg.challenge, /^[A-Za-z0-9_-]{32,}$/);
  const auth = await passkeys.authenticationOptions(passkeys.webauthn, rp);
  assert.equal(auth.rpId, "kalpalabs.dpdns.org"); assert.equal(auth.userVerification, "required");
  assert.notEqual(auth.challenge, reg.challenge);
  // A made-up response is refused by the real verifier (no stub here).
  assert.equal(await passkeys.checkRegistration(passkeys.webauthn, rp, { id: "x", rawId: "x", type: "public-key", response: {} }, reg.challenge).catch(() => null), null);
});
