// PinVeil v2 server-verified PIN entry (22 Dec 2026). The browser on the shared screen never learns the PIN's digits:
// the server makes a fresh secret keypad layout for every tap, draws it as a picture (no digits in the page's text),
// takes back only WHICH KEY POSITION was tapped, decodes it here, and checks a peppered hash. The business's own server
// then asks us for the result with its secret key, so a tampered page can't fake "PIN correct".
// Phone Veil: the shared screen gets no picture at all; only the paired phone (single-use 60 s QR, 4-digit match code
// confirmed on the shared screen) sees where each digit is.
//
// Rules taken from NIST SP 800-63B-4 (PIN hashed with salt + secret pepper, at most 10 failures), OWASP Authentication
// Cheat Sheet (lockout per account not per IP, same reply time), PCI PTS POI (clear entry on timeout, same feedback for
// every key). What it does NOT protect against is written in 08-microapps/pinveil/SECURITY.md.
//
// Routes (all under /pinveil/api/v1/):
//   POST demo/enrol      {pin}                         -> {site_key, user, expires_in}      demo only, 1 h
//   POST accounts        Bearer sk {user, pin}         -> {user, length}                    business sets a PIN
//   POST sessions        Bearer sk {user, mode}        -> {session, token, length, expires_in, pair?}
//   GET  step?s=&t=                                    -> {i, length, k?, pairing?, sas?}    shared screen
//   GET  pad?s=&t=&i=                                  -> image/svg+xml of step i's layout  (not in veil mode)
//   POST tap             {s, t, slot}                  -> {i, done}
//   POST confirm         {s, t, match}                 -> {ok}                              veil: codes match?
//   POST pair            {s, p}                        -> {phone, sas, merchant}            phone claims the QR
//   GET  phone?s=&q=                                   -> {confirmed, i, length, layout?, done}
//   POST verify          Bearer sk {session}           -> {result, attempts_left, retry_after_s, mode, at}
import { createHmac, createHash, randomBytes, randomInt, timingSafeEqual } from "node:crypto";

export const LIMITS = {
  SESSION_MS: 3 * 60_000,        // a whole PIN entry must finish in 3 minutes
  PAIR_MS: 60_000,               // the QR code works once, for 60 seconds
  DEMO_MS: 60 * 60_000,          // demo sites vanish after an hour
  FREE_TRIES: 5, HARD_LOCK: 10,  // NIST 800-63B-4: no more than 100; we stop at 10
  WAITS_S: [30, 300, 3600],      // pauses after the 6th, 7th and later failures
  MIN_REPLY_MS: 700,             // the last tap answers no faster than this, right PIN or wrong
  BODY: 2048, IP_PER_MIN: 240, ENROL_PER_HOUR: 20,
};
const MODES = new Set(["shuffle", "shift", "veil"]);
const ID = /^[A-Za-z0-9_-]{22,64}$/, USER = /^[A-Za-z0-9._@-]{1,64}$/, PIN = /^[0-9]{4,8}$/;
const hits = new Map();

const b64u = (buf) => Buffer.from(buf).toString("base64url");
const tok = (n = 24) => b64u(randomBytes(n));
const sha = (s) => createHash("sha256").update(String(s)).digest("base64url");
const eq = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && timingSafeEqual(x, y); };
const sleep = (ms) => new Promise((r) => setTimeout(r, Math.max(0, ms)));

export function keys(secret) {
  if (typeof secret !== "string" || secret.length < 32) return null;
  const k = (label) => createHmac("sha256", secret).update("pinveil/v2/" + label).digest();
  return { pepper: k("pepper") };
}
export const pinHash = (pepper, salt, pin) => createHmac("sha256", pepper).update(salt + ":" + pin).digest("base64url");

// Unbiased Fisher-Yates from node:crypto; never repeats the previous layout.
export function layout(prev) {
  for (;;) {
    const a = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];
    for (let i = 9; i > 0; i--) { const j = randomInt(i + 1); [a[i], a[j]] = [a[j], a[i]]; }
    if (!prev || a.join("") !== prev.join("")) return a;
  }
}

const HEAD = { "cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer" };
export const json = (status, obj) => new Response(JSON.stringify(obj), { status, headers: { ...HEAD, "content-type": "application/json; charset=utf-8" } });

// The pad as a picture: 3 x 4 grid, slots 0-8 in rows of 3, slot 9 in the bottom middle (left and right cells are the
// page's own Clear and OK keys). Text is drawn inside the SVG, so the page's DOM and accessibility tree never hold it.
export function padSvg(lay) {
  const cells = lay.map((d, slot) => {
    const col = slot < 9 ? slot % 3 : 1, row = slot < 9 ? Math.floor(slot / 3) : 3;
    return `<text x="${col * 100 + 50}" y="${row * 100 + 64}">${d}</text>`;
  }).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400" width="300" height="400"><style>text{font:600 46px ui-monospace,Menlo,Consolas,monospace;text-anchor:middle;fill:#1b2240}</style>${cells}</svg>`;
}

export function limited(map, key, max, windowMs, now) {
  const t = (map.get(key) || []).filter((x) => now - x < windowMs);
  t.push(now); map.set(key, t);
  if (map.size > 5000) map.clear();
  return t.length > max;
}
const enrolHits = new Map();
export const _reset = () => { hits.clear(); enrolHits.clear(); };

export async function v2Store() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "pinveil-v2", consistency: "strong" }); }
  catch { return null; }
}

async function body(req) {
  if (!/^application\/json\b/.test(req.headers.get("content-type") || "")) throw json(415, { error: "Send JSON." });
  const raw = await req.text();
  if (raw.length > LIMITS.BODY) throw json(413, { error: "Too big." });
  let b; try { b = JSON.parse(raw); } catch { throw json(400, { error: "Bad JSON." }); }
  if (!b || typeof b !== "object" || Array.isArray(b)) throw json(400, { error: "Bad request." });
  return b;
}

async function siteFor(req, store, now) {
  const m = /^Bearer (sk_[A-Za-z0-9_-]{30,80})$/.exec(req.headers.get("authorization") || "");
  if (!m) throw json(401, { error: "Missing or bad site key." });
  const site = await store.get("site/" + sha(m[1]), { type: "json" });
  if (!site || (site.exp && now > site.exp)) throw json(401, { error: "Missing or bad site key." });
  return site;
}

async function sessionFor(store, s, t, now) {
  if (!ID.test(s || "") || !ID.test(t || "")) throw json(400, { error: "Bad session." });
  const ses = await store.get("ses/" + s, { type: "json" });
  if (!ses || now > ses.exp || !eq(sha(t), ses.th)) throw json(410, { error: "This PIN pad expired. Start again." });
  return ses;
}

function lockState(acct, now) {
  if (acct.fails >= LIMITS.HARD_LOCK) return { locked: true, retry_after_s: null };
  if (acct.until && now < acct.until) return { locked: true, retry_after_s: Math.ceil((acct.until - now) / 1000) };
  return { locked: false };
}

export async function handle(req, { ip = "?", store, secret, now = Date.now(), merchant = "PinVeil demo" } = {}) {
  try {
    if (req.url.length > 400) return json(414, { error: "Too long." });
    if (limited(hits, ip, LIMITS.IP_PER_MIN, 60_000, now)) return json(429, { error: "Too many requests. Wait a minute." });
    const k = keys(secret);
    if (!store || !k) return json(503, { error: "PinVeil server checking isn't switched on yet." });
    const u = new URL(req.url), route = u.pathname.replace(/^.*\/v1\//, ""), q = (n) => u.searchParams.get(n) || "";
    const R = req.method + " " + route;

    if (R === "POST demo/enrol") {
      if (limited(enrolHits, ip, LIMITS.ENROL_PER_HOUR, 3600_000, now)) return json(429, { error: "Too many demo pads from here. Try in an hour." });
      const b = await body(req);
      if (!PIN.test(b.pin || "")) return json(400, { error: "Pick a PIN of 4 to 8 digits." });
      const sk = "sk_demo_" + tok(), site = { id: "demo_" + tok(9), merchant, exp: now + LIMITS.DEMO_MS, demo: true };
      await store.setJSON("site/" + sha(sk), site);
      await saveAccount(store, k, site, "demo", b.pin, now);
      return json(200, { site_key: sk, user: "demo", expires_in: LIMITS.DEMO_MS / 1000 });
    }
    if (R === "POST accounts") {
      const site = await siteFor(req, store, now), b = await body(req);
      if (!USER.test(b.user || "")) return json(400, { error: "Bad user." });
      if (!PIN.test(b.pin || "")) return json(400, { error: "PIN must be 4 to 8 digits." });
      await saveAccount(store, k, site, b.user, b.pin, now);
      return json(200, { user: b.user, length: b.pin.length });
    }
    if (R === "POST sessions") {
      const site = await siteFor(req, store, now), b = await body(req);
      if (!USER.test(b.user || "") || !MODES.has(b.mode)) return json(400, { error: "Bad user or mode." });
      const acct = await store.get(acctKey(site, b.user), { type: "json" });
      if (!acct) return json(404, { error: "No PIN set for this user." });
      const lock = lockState(acct, now);
      if (lock.locked) return json(423, { error: lockText(lock), retry_after_s: lock.retry_after_s });
      const s = tok(), t = tok(), lays = [];
      for (let i = 0; i < acct.len; i++) lays.push(layout(lays[i - 1]));
      const ses = { site: site.id, user: b.user, mode: b.mode, len: acct.len, lays, taps: [], exp: now + LIMITS.SESSION_MS, th: sha(t),
        shifts: b.mode === "shift" ? lays.map(() => randomInt(1, 10)) : null };
      const out = { session: s, token: t, length: acct.len, mode: b.mode, expires_in: LIMITS.SESSION_MS / 1000 };
      if (b.mode === "veil") { const p = tok(); ses.pair = { ph: sha(p), exp: now + LIMITS.PAIR_MS, claimed: false, confirmed: false }; out.pair = p; }
      await store.setJSON("ses/" + s, ses);
      return json(200, out);
    }
    if (R === "GET step") {
      const ses = await sessionFor(store, q("s"), q("t"), now), i = ses.taps.length;
      const out = { i, length: ses.len, mode: ses.mode };
      if (ses.shifts && i < ses.len) out.k = ses.shifts[i];
      if (ses.pair) { out.pairing = ses.pair.confirmed ? "confirmed" : ses.pair.claimed ? "claimed" : now > ses.pair.exp ? "expired" : "waiting"; if (ses.pair.claimed && !ses.pair.confirmed) out.sas = ses.pair.sas; }
      return json(200, out);
    }
    if (R === "GET pad") {
      const ses = await sessionFor(store, q("s"), q("t"), now), i = Number(q("i"));
      if (ses.mode === "veil") return json(409, { error: "In Phone Veil mode only the paired phone shows the numbers." });
      if (!Number.isInteger(i) || i !== ses.taps.length || i >= ses.len) return json(409, { error: "Old pad." });
      return new Response(padSvg(ses.lays[i]), { status: 200, headers: { ...HEAD, "content-type": "image/svg+xml",
        "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'", "cross-origin-resource-policy": "same-site" } });
    }
    if (R === "POST tap") {
      const b = await body(req), ses = await sessionFor(store, b.s, b.t, now);
      if (!Number.isInteger(b.slot) || b.slot < 0 || b.slot > 9) return json(400, { error: "Bad key." });
      if (ses.pair && !ses.pair.confirmed) return json(409, { error: "Pair your phone first." });
      if (ses.taps.length >= ses.len) return json(409, { error: "Already done." });
      ses.taps.push(b.slot);
      if (ses.taps.length < ses.len) { await store.setJSON("ses/" + b.s, ses); return json(200, { i: ses.taps.length, done: false }); }
      const started = Date.now();
      await store.delete("ses/" + b.s);           // single use: a replayed last tap finds nothing
      const res = await finish(store, k, ses, now);
      await store.setJSON("res/" + b.s, { ...res, site: ses.site, exp: now + LIMITS.SESSION_MS });
      await sleep(LIMITS.MIN_REPLY_MS - (Date.now() - started));
      return json(200, { i: ses.len, done: true });
    }
    if (R === "POST confirm") {
      const b = await body(req), ses = await sessionFor(store, b.s, b.t, now);
      if (!ses.pair || !ses.pair.claimed || ses.pair.confirmed) return json(409, { error: "Nothing to confirm." });
      if (b.match !== true) { await store.delete("ses/" + b.s); return json(200, { ok: false, error: "Pairing cancelled. Start again." }); }
      ses.pair.confirmed = true; await store.setJSON("ses/" + b.s, ses);
      return json(200, { ok: true });
    }
    if (R === "POST pair") {
      const b = await body(req);
      if (!ID.test(b.s || "") || !ID.test(b.p || "")) return json(400, { error: "This pairing code isn't valid." });
      const ses = await store.get("ses/" + b.s, { type: "json" });
      if (!ses || !ses.pair || now > ses.exp || !eq(sha(b.p), ses.pair.ph)) return json(410, { error: "This code has expired. Scan the new one on the screen." });
      if (ses.pair.claimed) { await store.delete("ses/" + b.s); return json(409, { error: "This code was already used, so the PIN pad was closed for safety." }); }
      if (now > ses.pair.exp) return json(410, { error: "This code has expired. Scan the new one on the screen." });
      const q2 = tok(); ses.pair.claimed = true; ses.pair.qh = sha(q2); ses.pair.sas = String(randomInt(0, 10000)).padStart(4, "0");
      await store.setJSON("ses/" + b.s, ses);
      const site = { merchant };
      return json(200, { phone: q2, sas: ses.pair.sas, merchant: site.merchant, length: ses.len });
    }
    if (R === "GET phone") {
      const s = q("s"), q2 = q("q");
      if (!ID.test(s) || !ID.test(q2)) return json(400, { error: "Bad pairing." });
      const ses = await store.get("ses/" + s, { type: "json" });
      if (!ses || !ses.pair || !ses.pair.qh || !eq(sha(q2), ses.pair.qh)) return json(200, { done: true });
      if (now > ses.exp) return json(200, { done: true });
      const i = ses.taps.length, out = { confirmed: ses.pair.confirmed, i, length: ses.len, sas: ses.pair.sas, done: false };
      if (ses.pair.confirmed && i < ses.len) out.layout = ses.lays[i];
      return json(200, out);
    }
    if (R === "POST verify") {
      const site = await siteFor(req, store, now), b = await body(req);
      if (!ID.test(b.session || "")) return json(400, { error: "Bad session." });
      const res = await store.get("res/" + b.session, { type: "json" });
      if (!res || res.site !== site.id || now > res.exp) return json(404, { error: "No result for this session." });
      await store.delete("res/" + b.session);   // read once: a copied answer can't be replayed
      const { site: _s, exp: _e, ...out } = res;
      return json(200, out);
    }
    return json(404, { error: "Unknown route." });
  } catch (e) {
    if (e instanceof Response) return e;
    console.error("pinveil v2", e && e.message);   // never logs request bodies, PINs, taps or layouts
    return json(500, { error: "Something went wrong. Start again." });
  }
}

const acctKey = (site, user) => "acct/" + site.id + "/" + sha(user);
async function saveAccount(store, k, site, user, pin, now) {
  const salt = tok(16);
  await store.setJSON(acctKey(site, user), { salt, hash: pinHash(k.pepper, salt, pin), len: pin.length, fails: 0, until: 0, at: now });
}
function lockText(lock) {
  return lock.retry_after_s == null ? "This PIN is locked after too many wrong tries. The business has to reset it."
    : "Too many wrong tries. Try again in " + (lock.retry_after_s >= 120 ? Math.ceil(lock.retry_after_s / 60) + " minutes." : lock.retry_after_s + " seconds.");
}

async function finish(store, k, ses, now) {
  const key = "acct/" + ses.site + "/" + sha(ses.user), acct = await store.get(key, { type: "json" });
  if (!acct) return { result: "no_match", attempts_left: 0, retry_after_s: null, mode: ses.mode, at: new Date(now).toISOString() };
  const lock = lockState(acct, now);
  if (lock.locked) return { result: "locked", attempts_left: 0, retry_after_s: lock.retry_after_s, mode: ses.mode, at: new Date(now).toISOString() };
  const pin = ses.taps.map((slot, i) => {
    const shown = Number(ses.lays[i][slot]);
    return String(ses.shifts ? (shown - ses.shifts[i] + 10) % 10 : shown);
  }).join("");
  const ok = eq(pinHash(k.pepper, acct.salt, pin), acct.hash);
  if (ok) { acct.fails = 0; acct.until = 0; }
  else {
    acct.fails += 1;
    const over = acct.fails - LIMITS.FREE_TRIES;
    acct.until = over > 0 ? now + 1000 * LIMITS.WAITS_S[Math.min(over - 1, LIMITS.WAITS_S.length - 1)] : 0;
  }
  await store.setJSON(key, acct);
  const after = lockState(acct, now);
  return { result: ok ? "match" : after.locked && after.retry_after_s == null ? "locked" : "no_match",
    attempts_left: Math.max(0, LIMITS.HARD_LOCK - acct.fails), retry_after_s: after.locked ? after.retry_after_s : 0,
    mode: ses.mode, at: new Date(now).toISOString() };
}
