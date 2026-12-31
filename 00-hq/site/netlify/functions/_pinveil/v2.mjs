// PinVeil v2 server-verified PIN entry (22 Dec 2026). The browser on the shared screen never learns the PIN's digits:
// the server makes a fresh secret keypad layout for every tap, draws it as a picture (no digits in the page's text),
// takes back only WHICH KEY POSITION was tapped, decodes it here, and checks a peppered hash. The business's own server
// then asks us for the result with its secret key, so a tampered page can't fake "PIN correct".
// Phone Veil: the shared screen gets no picture at all; only the paired phone (single-use 60 s QR, 4-digit match code
// confirmed on the shared screen) sees where each digit is.
//
// The contract is 08-microapps/pinveil/spec/API.md; data model, limits and atomicity are in spec/SERVER.md. What it does
// NOT protect against is written in 08-microapps/pinveil/SECURITY.md. Modules: common (HTTP, crypto, compare-and-swap,
// limits), pin (layouts, lockout), projects (keys, origins, CORS), usage (plans), webhooks (events, delivery, cleanup),
// dash + passkeys (owner dashboard).
import { randomInt } from "node:crypto";
import { cas, deriveKeys, eq, err, fail, hmac, iso, json, limited, readBody, sha, sharedLimited, sleep, tok, HEAD, RX } from "./common.mjs";
import { LIMITS, MODES, afterFail, decode, layout, lockState, lockText, padSvg, pinHash, weakPin } from "./pin.mjs";
import { authSecret, corsHeaders, envOf, newKeys, originAllowed, preflightAllowed, storeKeys } from "./projects.mjs";
import { checkPlan, countCompleted } from "./usage.mjs";
import { emit, gcKey, listEvents, maintain } from "./webhooks.mjs";
import { dash, EVT_ID } from "./dash.mjs";
import { health } from "./health.mjs";
import { admin, needOn, recordError } from "./admin.mjs";

export { LIMITS, layout, padSvg, pinHash };
export const VERSION = "2.1.0";
const BROWSER = new Set(["step", "pad", "tap", "confirm", "pair", "phone"]);
const hits = new Map();
let lastChores = 0;
export const _reset = () => { hits.clear(); lastChores = 0; };

export async function apiStore() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "pinveil-v2", consistency: "strong" }); }
  catch { return null; }
}

const acctKey = (ctx, env, user) => `acct/${env}/${hmac(ctx.k.ids, env + ":" + user)}`;
const needUser = (u) => { if (typeof u !== "string" || !RX.USER.test(u)) fail(400, "invalid_user", "user must be 1-64 characters of A-Z, a-z, 0-9 and . _ @ -"); return u; };
function needPin(pin) {
  if (typeof pin !== "string" || !RX.PIN.test(pin)) fail(400, "invalid_pin", "The PIN must be 4 to 8 digits, sent as a string.");
  if (weakPin(pin)) fail(400, "weak_pin", "That PIN is too easy to guess (a run, a repeat or a very common PIN). Pick another.");
  return pin;
}
function needMeta(m) {
  if (m === undefined) return {};
  if (!m || typeof m !== "object" || Array.isArray(m)) fail(400, "invalid_metadata", "metadata must be an object.");
  const ks = Object.keys(m), out = {};
  if (ks.length > 10) fail(400, "invalid_metadata", "metadata holds up to 10 pairs.");
  for (const k of ks) {
    if (!/^[A-Za-z0-9_.-]{1,40}$/.test(k) || k === "__proto__" || typeof m[k] !== "string" || m[k].length > 200)
      fail(400, "invalid_metadata", "metadata keys are 1-40 of A-Z a-z 0-9 _ . - and values are strings up to 200 characters.");
    out[k] = m[k];
  }
  return out;
}

// Checks a session token and the calling page's Origin. Gone, expired, wrong token or closed all read the same: 410.
function liveSession(ctx, ses, t, route) {
  if (!RX.ID.test(t || "") || !ses || ses.dead || ctx.now > ses.exp || !eq(sha(t), ses.th)) fail(410, "expired", "This PIN pad expired. Start again.");
  if (!originAllowed({ origins: ses.org, demo: ses.demo }, ses.km, ctx.origin, ctx.own, route)) fail(403, "origin_not_allowed", "This website isn't on the project's allowed list.");
  if (ctx.origin && route !== "pad") ctx.cors = corsHeaders(ctx.origin, true);
  return ses;
}
const isId = (x) => typeof x === "string" && RX.ID.test(x);   // strings only: ["ses_…"] would otherwise pass as "ses_…" (pen test F6)
const ids = (s, t) => { if (!isId(s) || !isId(t)) fail(400, "invalid_session", "Bad session or token."); };
const sesKey = (s) => { if (!RX.ID.test(s || "")) fail(400, "invalid_session", "Bad session or token."); return "ses/" + s; };

// Decides the result of a finished entry and updates the lockout counter in one atomic step.
function finish(ctx, ses) {
  return cas(ctx.store, acctKey(ctx, ses.env, ses.user), (acct) => {
    if (!acct) return { out: { result: "no_match", attempts_left: 0, retry_after_s: 0 } };
    const lock = lockState(acct, ctx.now);
    if (lock.locked) return { out: { result: "locked", attempts_left: Math.max(0, LIMITS.HARD_LOCK - acct.fails), retry_after_s: lock.retry_after_s } };
    const ok = eq(pinHash(ctx.k.pepper, acct.salt, decode(ses)), acct.hash);
    const next = ok ? { ...acct, fails: 0, until: 0 } : afterFail(acct, ctx.now), after = lockState(next, ctx.now);
    return { value: next, out: { result: ok ? "match" : after.retry_after_s == null ? "locked" : "no_match",
      attempts_left: LIMITS.HARD_LOCK - next.fails, retry_after_s: ok ? 0 : after.retry_after_s } };
  });
}
const EVENT_FOR = { match: "pin.verified", no_match: "pin.failed", locked: "pin.locked" };

async function api(ctx, req, route, q) {
  const { store, now } = ctx, R = req.method + " " + route.replace(/^accounts\/[^/]+/, "accounts/:user");

  if (R === "POST demo/enrol") {
    await needOn(ctx, "demo");
    if (await sharedLimited(store, "enrol/" + hmac(ctx.k.ip, ctx.ip), LIMITS.ENROL_PER_HOUR, 3600_000, now))
      fail(429, "rate_limited", "Too many demo pads from here. Try again in an hour.", { retry_after_s: 3600 });
    const pin = needPin((await readBody(req)).pin), pid = "prj_" + tok(16), exp = now + LIMITS.DEMO_MS, keys = newKeys("test");
    const rec = await storeKeys(store, pid, "test", keys, now, exp);
    await store.setJSON("proj/" + pid, { id: pid, demo: true, name: "PinVeil demo", created: iso(now), exp, origins: [], keys: { test: rec } });
    const ak = acctKey(ctx, envOf(pid, "test"), "demo");
    await saveAccount(ctx, ak, pin);
    for (const k of ["proj/" + pid, "key/" + rec.sk, "key/" + rec.pk, ak]) await store.setJSON(gcKey(exp, k), {});
    return json(200, { secret_key: keys.sk, user: "demo", mode: "test", expires_at: iso(exp) });
  }
  if (R === "POST accounts") {
    const a = await authSecret(req, store, now), b = await readBody(req), user = needUser(b.user), pin = needPin(b.pin);
    // A demo key is public (the landing page hands it out), so its project holds only the one "demo" user that is cleaned
    // up with it; anything else would be storage nobody ever deletes (pen test F4).
    if (a.project.demo && user !== "demo") fail(403, "demo_only", "A demo key can only set the PIN of the user \"demo\".");
    await saveAccount(ctx, acctKey(ctx, a.env, user), pin);
    return json(200, { user, length: pin.length });
  }
  if (R === "DELETE accounts/:user") {
    const a = await authSecret(req, store, now), user = needUser(safeDecode(route.slice(9)));
    await store.delete(acctKey(ctx, a.env, user));
    return json(204, null);
  }
  if (R === "POST accounts/:user/unlock") {
    const a = await authSecret(req, store, now), user = needUser(safeDecode(route.slice(9, -7)));
    await cas(store, acctKey(ctx, a.env, user), (acct) => {
      if (!acct) fail(404, "not_found", "No PIN is set for this user.");
      return { value: { ...acct, fails: 0, until: 0 }, out: 1 };
    });
    await emit(ctx, a.project, a.mode, "account.unlocked", { session: null, user, mode: null, attempts_left: LIMITS.HARD_LOCK });
    return json(200, { user, fails: 0 });
  }
  if (R === "POST sessions") {
    const a = await authSecret(req, store, now), p = a.project;
    ctx.who = p.owner || null;
    await needOn(ctx, "sessions");
    if (await sharedLimited(store, "ses/" + p.id, LIMITS.SESSIONS_PER_MIN, 60_000, now)) fail(429, "rate_limited", "Too many PIN sessions this minute for this project.", { retry_after_s: 60 });
    const b = await readBody(req), user = needUser(b.user), meta = needMeta(b.metadata);
    if (!MODES.has(b.mode)) fail(400, "invalid_mode", "mode must be shuffle, shift or veil.");
    const acct = await store.get(acctKey(ctx, a.env, user), { type: "json" });
    if (!acct) fail(404, "not_found", "No PIN is set for this user.");
    const lock = lockState(acct, now);
    if (lock.locked) fail(423, "locked", lockText(lock), { retry_after_s: lock.retry_after_s });
    await checkPlan(store, p, p.owner ? await store.get("owner/" + p.owner, { type: "json" }) : null, a.mode, b.mode, now);
    const sid = "ses_" + tok(24), t = tok(24), lays = [];
    for (let i = 0; i < acct.len; i++) lays.push(layout(lays[i - 1]));
    const ses = { pid: p.id, km: a.mode, env: a.env, demo: !!p.demo, org: p.origins || [], merchant: p.name, user, mode: b.mode, meta,
      len: acct.len, lays, taps: [], exp: now + LIMITS.SESSION_MS, th: sha(t), shifts: b.mode === "shift" ? lays.map(() => randomInt(0, 10)) : null };   // uniform 0-9: a one-time pad per digit (pen test F3)
    const out = { session: sid, token: t, length: acct.len, mode: b.mode, expires_at: iso(ses.exp) };
    if (b.mode === "veil") {
      const pc = tok(24);
      ses.pair = { ph: sha(pc), exp: now + LIMITS.PAIR_MS, claimed: false, confirmed: false };
      out.pair_url = `${ctx.own}/pinveil/phone#s=${sid}&p=${pc}`;
    }
    await store.setJSON("ses/" + sid, ses, { onlyIfNew: true });
    await store.setJSON(gcKey(ses.exp, "ses/" + sid), {});
    return json(200, out);
  }
  if (R === "POST verify") {
    const a = await authSecret(req, store, now), b = await readBody(req);
    if (!isId(b.session)) fail(400, "invalid_session", "Bad session id.");
    const res = await cas(store, "res/" + b.session, (r) =>
      !r || r.read || r.pid !== a.project.id || r.km !== a.mode || now > r.exp ? { out: null } : { value: { ...r, read: true }, out: r });
    if (!res) fail(404, "not_found", "No result for this session: not finished, already read, or not this project's.");
    await store.delete("res/" + b.session);         // read once: a copied answer can't be replayed
    const { session, user, result, attempts_left, retry_after_s, mode, completed_at } = res;
    return json(200, { session, user, result, attempts_left, retry_after_s, mode, completed_at });
  }
  if (R === "GET events") {
    const a = await authSecret(req, store, now), limit = Number(q("limit") || 50), after = q("starting_after");
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) fail(400, "invalid_limit", "limit must be 1 to 100.");
    if (after && !EVT_ID.test(after)) fail(400, "invalid_cursor", "starting_after must be an event id.");
    return json(200, await listEvents(store, a.env, { limit, starting_after: after || null }));
  }

  // ---- Browser routes (session token; CORS) ----
  if (R === "GET step") {
    const ses = liveSession(ctx, await store.get(sesKey(q("s")), { type: "json" }), q("t"), "step"), i = ses.taps.length;
    const out = { i, length: ses.len, mode: ses.mode };
    if (ses.shifts && i < ses.len) out.k = ses.shifts[i];
    if (ses.pair) {
      out.pairing = ses.pair.confirmed ? "confirmed" : ses.pair.claimed ? "claimed" : now > ses.pair.exp ? "expired" : "waiting";
      if (ses.pair.claimed && !ses.pair.confirmed) out.sas = ses.pair.sas;
    }
    return json(200, out);
  }
  if (R === "GET pad") {
    const ses = liveSession(ctx, await store.get(sesKey(q("s")), { type: "json" }), q("t"), "pad"), i = Number(q("i"));
    if (ses.mode === "veil") fail(409, "veil_mode", "In Phone Veil mode only the paired phone shows the numbers.");
    if (!/^\d{1,2}$/.test(q("i")) || i !== ses.taps.length || i >= ses.len || ses.done) fail(409, "wrong_step", "That pad is old. Ask for the current step.");
    // No CORS on purpose: an <img> can show it, but page scripts can't read its pixels.
    return new Response(padSvg(ses.lays[i]), { status: 200, headers: { ...HEAD, "content-type": "image/svg+xml",
      "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'", "cross-origin-resource-policy": "cross-origin" } });
  }
  if (R === "POST tap") {
    const b = await readBody(req); ids(b.s, b.t);
    if (!Number.isInteger(b.slot) || b.slot < 0 || b.slot > 9) fail(400, "invalid_slot", "slot must be a whole number 0 to 9.");
    if (b.i !== undefined && (!Number.isInteger(b.i) || b.i < 0 || b.i > 7)) fail(400, "invalid_step", "i must be the step number 0 to 7.");
    const started = Date.now();
    const step = await cas(store, "ses/" + b.s, (ses) => {
      liveSession(ctx, ses, b.t, "tap");
      if (ses.done) fail(409, "already_done", "This PIN was already entered.");
      if (ses.pair && !ses.pair.confirmed) fail(409, "pair_first", "Pair the phone and confirm the codes first.");
      // i is the step this tap was made on. A copied or doubled tap names a step that's already past, so it's refused.
      if (b.i !== undefined && b.i !== ses.taps.length) fail(409, "wrong_step", "That tap was for an earlier step.");
      const taps = [...ses.taps, b.slot], done = taps.length >= ses.len;
      return { value: { ...ses, taps, done }, out: { ses: { ...ses, taps }, done } };
    });
    if (!step.done) return json(200, { i: step.ses.taps.length, done: false });
    const ses = step.ses, r = await finish(ctx, ses);
    const res = { session: b.s, user: ses.user, result: r.result, attempts_left: r.attempts_left, retry_after_s: r.retry_after_s,
      mode: ses.mode, completed_at: iso(now), pid: ses.pid, km: ses.km, exp: now + LIMITS.RESULT_MS };
    await store.setJSON("res/" + b.s, res, { onlyIfNew: true });
    await store.setJSON(gcKey(res.exp, "res/" + b.s), {});
    await store.delete("ses/" + b.s);               // layouts and taps are gone the moment the entry ends
    if (!ses.demo) await countCompleted(store, ses.pid, ses.km, now);
    const project = ses.demo ? null : await store.get("proj/" + ses.pid, { type: "json" });
    if (project) await emit(ctx, project, ses.km, EVENT_FOR[r.result], { session: b.s, user: ses.user, mode: ses.mode, attempts_left: r.attempts_left });
    await sleep(LIMITS.MIN_REPLY_MS - (Date.now() - started));
    return json(200, { i: ses.len, done: true });
  }
  if (R === "POST confirm") {
    const b = await readBody(req); ids(b.s, b.t);
    if (typeof b.match !== "boolean") fail(400, "invalid_match", "match must be true or false.");
    const ses = await cas(store, "ses/" + b.s, (s) => {
      liveSession(ctx, s, b.t, "confirm");
      if (!s.pair || !s.pair.claimed || s.pair.confirmed) fail(409, "nothing_to_confirm", "There is no phone pairing waiting to be confirmed.");
      return { value: b.match ? { ...s, pair: { ...s.pair, confirmed: true } } : { ...s, dead: true }, out: s };
    });
    if (b.match) return json(200, { ok: true });
    await rejectPairing(ctx, b.s, ses);
    return json(200, { ok: false, error: { code: "pairing_rejected", message: "The codes didn't match, so the PIN pad was closed. Start again." } });
  }
  if (R === "POST pair") {
    const b = await readBody(req);
    if (!isId(b.s) || !isId(b.p)) fail(400, "invalid_pairing", "This pairing code isn't valid.");
    const gone = () => fail(410, "pair_expired", "This code has expired. Scan the new one on the screen.");
    const r = await cas(store, "ses/" + b.s, (s) => {
      if (!s || s.dead || s.done || !s.pair || now > s.exp || !eq(sha(b.p), s.pair.ph)) gone();
      if (!originAllowed({ origins: s.org, demo: s.demo }, s.km, ctx.origin, ctx.own, "pair")) fail(403, "origin_not_allowed", "This page may not pair.");
      if (s.pair.claimed) return { value: { ...s, dead: true }, out: { reused: true, s } };
      if (now > s.pair.exp) gone();
      const qtok = tok(24), sas = String(randomInt(0, 10000)).padStart(4, "0");
      return { value: { ...s, pair: { ...s.pair, claimed: true, qh: sha(qtok), sas } }, out: { qtok, sas, s } };
    });
    if (r.reused) {
      await rejectPairing(ctx, b.s, r.s);
      fail(409, "pair_reused", "This code was already used, so the PIN pad was closed for safety.");
    }
    return json(200, { phone: r.qtok, sas: r.sas, merchant: r.s.merchant, length: r.s.len });
  }
  if (R === "GET phone") {
    const s = q("s"), qt = q("q");
    if (!RX.ID.test(s) || !RX.ID.test(qt)) fail(400, "invalid_pairing", "Bad pairing.");
    const ses = await store.get("ses/" + s, { type: "json" });
    if (!ses || ses.dead || ses.done || !ses.pair || !ses.pair.qh || !eq(sha(qt), ses.pair.qh) || now > ses.exp) return json(200, { done: true });
    if (!originAllowed({ origins: ses.org, demo: ses.demo }, ses.km, ctx.origin, ctx.own, "phone")) fail(403, "origin_not_allowed", "This page may not read the pairing.");
    const i = ses.taps.length, out = { confirmed: ses.pair.confirmed, i, length: ses.len, done: false };
    if (ses.pair.confirmed && i < ses.len) out.layout = ses.lays[i];
    return json(200, out);
  }
  fail(404, "not_found", "Unknown route.");
}

function safeDecode(s) { try { return decodeURIComponent(s); } catch { return ""; } }
async function saveAccount(ctx, key, pin) {
  const salt = tok(16);
  await cas(ctx.store, key, () => ({ value: { salt, hash: pinHash(ctx.k.pepper, salt, pin), len: pin.length, fails: 0, until: 0, at: ctx.now }, out: 1 }));
}
async function rejectPairing(ctx, sid, ses) {
  await ctx.store.delete("ses/" + sid);
  if (ses.demo) return;
  const project = await ctx.store.get("proj/" + ses.pid, { type: "json" });
  if (project) await emit(ctx, project, ses.km, "pairing.rejected", { session: sid, user: ses.user, mode: ses.mode, attempts_left: null });
}

// Entry point for /pinveil/api/v1/*. `waitUntil` (Netlify's context.waitUntil) lets webhooks and cleanup run after the reply.
export async function handle(req, { ip = "?", store, secret, adminToken = "", now = Date.now(), waitUntil, deps = {} } = {}) {
  const later = [];
  const ctx = { store, now, ip, deps, fetch: deps.fetch, lookup: deps.lookup, cors: null, adminToken: deps.adminToken || adminToken, who: null,
    defer: (p) => { const c = Promise.resolve(p).catch((e) => console.error("pinveil later", e && e.message)); if (waitUntil) waitUntil(c); else later.push(c); } };
  let res, route = "";
  try {
    if (req.url.length > 1000) fail(414, "uri_too_long", "The address is too long.");
    if (limited(hits, ip, LIMITS.IP_PER_MIN, 60_000, now)) fail(429, "rate_limited", "Too many requests. Wait a minute.");
    ctx.k = deriveKeys(secret);
    const u = new URL(req.url);
    route = u.pathname.replace(/^.*?\/pinveil\/api\/v1\//, "").replace(/\/+$/, "");   // redos: ok, the URL is capped at 1,000 characters above
    if (route === "health") return await health(req, store, !!ctx.k, now, VERSION);
    if (!store || !ctx.k) fail(503, "not_configured", "PinVeil server checking isn't switched on yet.");
    ctx.own = u.origin; ctx.origin = req.headers.get("origin") || "";
    if (BROWSER.has(route)) ctx.cors = { vary: "Origin" };
    if (req.method === "OPTIONS") {
      if (!BROWSER.has(route) || !(await preflightAllowed(store, ctx.origin, ctx.own))) fail(403, "cors_refused", "This origin may not call this route from a browser.");
      res = json(204, null, { vary: "Origin", "access-control-allow-origin": ctx.origin, "access-control-allow-methods": "GET, POST",
        "access-control-allow-headers": "content-type", "access-control-max-age": "600" });
    } else {
      if (waitUntil && now - lastChores > 30_000) { lastChores = now; ctx.defer(maintain(ctx)); }
      res = route.startsWith("dash/") ? await dash(ctx, req, route) : route.startsWith("admin/") ? await admin(ctx, req, route)
        : await api(ctx, req, route, (n) => u.searchParams.get(n) || "");
    }
  } catch (e) {
    if (e instanceof Response) res = e;
    else {   // never logs bodies, PINs, taps, layouts, tokens or end-user ids: the route pattern and a short error text only (pen test F12)
      console.error("pinveil v2", route.replace(/^accounts\/[^/]+/, "accounts/:user").replace(/^dash\/projects\/[^/]+/, "dash/projects/:pid").slice(0, 80),
        String((e && e.message) || "").slice(0, 200));
      res = err(500, "server_error", "Something went wrong. Start again.");
      const pattern = route.replace(/^accounts\/[^/]+/, "accounts/:user").replace(/^(dash|admin)\/(projects|owners)\/[^/]+/, "$1/$2/:id");
      ctx.defer(recordError(ctx, pattern, (e && e.message) || "error"));   // admin page item 10: which customer hit which error
    }
  }
  if (ctx.cors && req.method !== "OPTIONS") for (const [k, v] of Object.entries(ctx.cors)) res.headers.set(k, v);
  if (later.length) await Promise.all(later);
  return res;
}
