// PinVeil dashboard backend, /pinveil/api/v1/dash/*. Business owners sign up and sign in with passkeys only (no password,
// no email). The sign-in cookie is HttpOnly, Secure, SameSite=Strict, HMAC-signed with a key derived from PINVEIL_SECRET,
// lives 12 h and is also backed by a server record so "sign out" really ends it. Every state-changing route needs the
// header "X-PinVeil-CSRF: 1" (a cross-site form can't send it) and, when the browser sends Origin, our own origin.
// Every project route checks that the signed-in owner owns the project; someone else's project answers 404.
import { cas, eq, fail, hmac, iso, json, readBody, sha, tok, sharedLimited, RX } from "./common.mjs";
import { LIMITS } from "./pin.mjs";
import { cleanName, envOf, hint, newKeys, newWhsec, seal, unseal, setOrigins, storeKeys, validPid, MODES_KEY } from "./projects.mjs";
import { PLANS, planOf, lastMonths, monthUsage } from "./usage.mjs";
import { deliver, gcKey, listEvents, newEvent, validWebhookUrl } from "./webhooks.mjs";
import * as pk from "./passkeys.mjs";

export const SESSION_S = 12 * 3600, CHAL_S = 300, MAX_PASSKEYS = 10, PASSKEY_BODY = 16_384;
// Adding a passkey needs a sign-in from the last 10 minutes, so a stolen or left-open session can't quietly plant the
// attacker's own passkey (ASVS 5 re-authentication for new authenticators; pen test F8).
export const FRESH_MS = 10 * 60_000, AUDIT_DAYS = 90;
const COOKIE = "__Host-pv_dash", CHAL = "__Host-pv_chal";
const EVT_ID = /^evt_[0-9a-z]{9}[A-Za-z0-9_-]{16}$/, AUD_ID = /^aud_[0-9a-z]{13}[A-Za-z0-9_-]{12}$/, CRED_ID = /^[A-Za-z0-9_-]{16,1366}$/;

const cookieLine = (name, value, maxAge) => `${name}=${value}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=${maxAge}`;
function readCookie(req, name) {
  for (const part of (req.headers.get("cookie") || "").split(";")) {
    const i = part.indexOf("="); if (i < 0) continue;
    if (part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return "";
}
function withCookies(res, lines) {
  for (const l of lines) res.headers.append("set-cookie", l);   // eng-check: ok every line comes from cookieLine (HttpOnly; Secure; SameSite=Strict)
  return res;
}
const signed = (ctx, value) => value + "." + hmac(ctx.k.cookie, value);
function unsign(ctx, raw) {
  const i = raw.lastIndexOf(".");
  if (i < 1 || raw.length > 200) return null;
  const value = raw.slice(0, i);
  return eq(raw.slice(i + 1), hmac(ctx.k.cookie, value)) ? value : null;
}

// The signed-in owner, or null. Cookie = sid.exp.mac; the dses/<sid> record must still exist (sign out deletes it).
async function signedIn(ctx, req) {
  const v = unsign(ctx, readCookie(req, COOKIE));
  if (!v) return null;
  const [sid, exp] = v.split(".");
  if (!RX.ID.test(sid || "") || !(Number(exp) > ctx.now)) return null;
  const s = await ctx.store.get("dses/" + sid, { type: "json" });
  if (!s || s.exp <= ctx.now) return null;
  const owner = await ctx.store.get("owner/" + s.oid, { type: "json" });
  return owner ? { owner, sid, at: s.at || 0 } : null;
}
async function needOwner(ctx, req) {
  const s = await signedIn(ctx, req);
  if (!s) fail(401, "signed_out", "Please sign in again.");
  return s;
}
async function startSession(ctx, oid) {
  const sid = tok(24), exp = ctx.now + SESSION_S * 1000;
  await ctx.store.setJSON("dses/" + sid, { oid, exp, at: ctx.now });
  await ctx.store.setJSON(gcKey(exp, "dses/" + sid), {});
  return cookieLine(COOKIE, signed(ctx, `${sid}.${exp}`), SESSION_S);
}

// Audit trail of what an owner did in the dashboard (19 holes: "log admin actions"; ASVS 5 V16). One small record per
// action under aud/<owner>/<id>, kept 90 days, listed by GET /dash/audit. Never holds a key, secret, URL path or IP.
let audSeq = 0;
export async function audit(ctx, oid, action, more = {}) {
  const exp = ctx.now + AUDIT_DAYS * 86_400_000;          // id = time + a counter (order within one millisecond) + random
  const id = "aud_" + ctx.now.toString(36).padStart(9, "0") + (audSeq = (audSeq + 1) % 1_679_616).toString(36).padStart(4, "0") + tok(9);
  const rec = { id, at: iso(ctx.now), action, ...more };
  await ctx.store.setJSON(`aud/${oid}/${rec.id}`, rec);
  await ctx.store.setJSON(gcKey(exp, `aud/${oid}/${rec.id}`), {});
}

// One-time WebAuthn challenge: stored server-side, pointed to by a short signed cookie, used at most once.
async function saveChallenge(ctx, data) {
  const cid = tok(18), exp = ctx.now + CHAL_S * 1000;
  await ctx.store.setJSON("chal/" + cid, { ...data, exp });
  await ctx.store.setJSON(gcKey(exp, "chal/" + cid), {});
  return cookieLine(CHAL, signed(ctx, cid), CHAL_S);
}
async function takeChallenge(ctx, req, kind) {
  const cid = unsign(ctx, readCookie(req, CHAL));
  if (!cid || !RX.ID.test(cid)) fail(400, "challenge_missing", "Start the passkey step again.");
  const c = await cas(ctx.store, "chal/" + cid, (cur) => {
    if (!cur || cur.used || cur.kind !== kind || cur.exp <= ctx.now) return { out: null };
    return { value: { ...cur, used: true }, out: cur };
  });
  await ctx.store.delete("chal/" + cid);
  if (!c) fail(400, "challenge_missing", "Start the passkey step again.");
  return c;
}

const publicOwner = (o) => ({ id: o.id, name: o.name, plan: o.plan || "free", created: o.created, projects: (o.projects || []).length,
  passkeys: (o.creds || []).map((c) => ({ id: hint(c.id), created: c.created, last_used: c.last_used || null })) });
const publicProject = (p) => ({
  id: p.id, name: p.name, created: p.created, origins: p.origins || [],
  keys: Object.fromEntries(["test", "live"].map((m) => [m, p.keys && p.keys[m]
    ? { secret_key: p.keys[m].sk_hint, publishable_key: p.keys[m].pk_hint, created: p.keys[m].created } : null])),
  webhooks: Object.fromEntries(["test", "live"].map((m) => [m, p.webhooks && p.webhooks[m] ? { url: p.webhooks[m].url } : null])),
});

async function ownProject(ctx, owner, pid) {
  if (!validPid(pid) || !(owner.projects || []).includes(pid)) fail(404, "not_found", "No such project.");
  const p = await ctx.store.get("proj/" + pid, { type: "json" });
  if (!p || p.owner !== owner.id) fail(404, "not_found", "No such project.");
  return p;
}
// Changes a project the owner owns, atomically. `change(p)` returns the new project.
const editProject = (ctx, owner, pid, change) => cas(ctx.store, "proj/" + pid, (p) => {
  if (!p || p.owner !== owner.id) fail(404, "not_found", "No such project.");
  const next = change(p);
  return { value: next, out: next };
});
const keyMode = (m) => { if (!MODES_KEY.has(m)) fail(400, "invalid_mode", "Mode must be test or live."); return m; };

export async function dash(ctx, req, route) {
  const { store, now } = ctx, M = req.method, parts = route.split("/");   // route like "dash/projects/prj_x/keys"
  const lib = (ctx.deps && ctx.deps.webauthn) || pk.webauthn, rp = pk.rpFor(req);
  if (M !== "GET" && M !== "HEAD") {
    const o = req.headers.get("origin");
    if (req.headers.get("x-pinveil-csrf") !== "1" || (o && o !== ctx.own)) fail(403, "csrf_failed", "This request was refused for safety. Reload the dashboard and try again.");
  }
  const R = M + " " + parts.slice(1).map((p, i) => (i === 1 && parts[1] === "projects" ? ":pid" : i === 3 && parts[1] === "projects" && MODES_KEY.has(p) ? ":mode" : p)).join("/");

  if (R === "POST register/options") {
    const b = await readBody(req), me = await signedIn(ctx, req);
    let data;
    if (me) {                                      // signed in: add another passkey to this account
      if (now - me.at > FRESH_MS) fail(403, "reauth_required", "For safety, sign in again, then add the new passkey within 10 minutes.");
      if ((me.owner.creds || []).length >= MAX_PASSKEYS) fail(409, "too_many_passkeys", `An account can hold up to ${MAX_PASSKEYS} passkeys.`);
      data = { kind: "reg", oid: me.owner.id, uid: me.owner.uid, name: me.owner.name };
    } else {
      const name = cleanName(b.name);
      if (!name) fail(400, "invalid_name", "Give your business a name of 1 to 60 characters.");
      if (await sharedLimited(store, "signup/" + hmac(ctx.k.ip, ctx.ip), LIMITS.SIGNUP_PER_HOUR, 3600_000, now))
        fail(429, "rate_limited", "Too many new accounts from here. Try again in an hour.");
      data = { kind: "reg", uid: tok(16), name };
    }
    const opts = await pk.registrationOptions(lib, rp, { userName: data.name, userID: new Uint8Array(Buffer.from(data.uid, "base64url")),
      exclude: me ? me.owner.creds || [] : [] });
    return withCookies(json(200, opts), [await saveChallenge(ctx, { ...data, challenge: opts.challenge })]);
  }
  if (R === "POST register/verify") {
    const b = await readBody(req, PASSKEY_BODY), c = await takeChallenge(ctx, req, "reg");
    let cred;
    try { cred = await pk.checkRegistration(lib, rp, b.response, c.challenge); } catch { cred = null; }
    if (!cred || !CRED_ID.test(cred.id)) fail(400, "passkey_failed", "That passkey couldn't be checked. Try again.");
    cred.created = iso(now);
    const oid = c.oid || "own_" + tok(16);
    const idx = await store.setJSON("cred/" + sha(cred.id), { oid }, { onlyIfNew: true });
    if (idx && idx.modified === false) fail(409, "passkey_exists", "This passkey is already in use.");
    let owner;
    if (c.oid) owner = await cas(store, "owner/" + oid, (o) => {
      if (!o) fail(404, "not_found", "Could not complete passkey registration.");
      const n = { ...o, creds: [...(o.creds || []), cred].slice(0, MAX_PASSKEYS) };
      return { value: n, out: n };
    });
    else {
      owner = { id: oid, name: c.name, uid: c.uid, plan: "free", created: iso(now), projects: [], creds: [cred] };
      await store.setJSON("owner/" + oid, owner, { onlyIfNew: true });
    }
    await audit(ctx, oid, c.oid ? "passkey.added" : "account.created");
    return withCookies(json(200, { owner: publicOwner(owner) }), [await startSession(ctx, oid), cookieLine(CHAL, "", 0)]);
  }
  if (R === "POST login/options") {
    await readBody(req);
    const opts = await pk.authenticationOptions(lib, rp);
    return withCookies(json(200, opts), [await saveChallenge(ctx, { kind: "auth", challenge: opts.challenge })]);
  }
  if (R === "POST login/verify") {
    const b = await readBody(req, PASSKEY_BODY), c = await takeChallenge(ctx, req, "auth");
    const no = () => fail(401, "passkey_failed", "That passkey wasn't accepted.");
    const id = b.response && b.response.id;
    if (typeof id !== "string" || !CRED_ID.test(id)) no();
    const idx = await store.get("cred/" + sha(id), { type: "json" });
    const owner = idx && await store.get("owner/" + idx.oid, { type: "json" });
    const cred = owner && (owner.creds || []).find((x) => x.id === id);
    if (!cred) no();
    let counter = null;
    try { counter = await pk.checkAuthentication(lib, rp, b.response, c.challenge, cred); } catch { counter = null; }
    if (counter === null) no();
    await cas(store, "owner/" + owner.id, (o) => ({ value: { ...o, creds: o.creds.map((x) => (x.id === id ? { ...x, counter, last_used: iso(now) } : x)) }, out: 1 }));
    await audit(ctx, owner.id, "signed_in");
    return withCookies(json(200, { owner: publicOwner(owner) }), [await startSession(ctx, owner.id), cookieLine(CHAL, "", 0)]);
  }
  if (R === "POST logout") {
    const s = await signedIn(ctx, req);
    if (s) { await store.delete("dses/" + s.sid); await audit(ctx, s.owner.id, "signed_out"); }
    return withCookies(json(204, null), [cookieLine(COOKIE, "", 0)]);
  }

  // Everything below needs a signed-in owner.
  const { owner } = await needOwner(ctx, req);
  if (R === "GET me") return json(200, publicOwner(owner));
  if (R === "GET plan") return json(200, { plan: owner.plan || "free", ...planOf(owner), billing: "off", plans: PLANS });
  if (R === "GET audit") {
    const u = new URL(req.url), limit = Number(u.searchParams.get("limit") || 50), after = u.searchParams.get("starting_after");
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) fail(400, "invalid_limit", "limit must be 1 to 100.");
    if (after && !AUD_ID.test(after)) fail(400, "invalid_cursor", "starting_after must be an audit id.");
    const { blobs } = await store.list({ prefix: `aud/${owner.id}/` });
    const ids = blobs.map((b) => b.key.split("/").pop()).filter((i) => !after || i < after).sort().reverse();
    const page = ids.slice(0, limit), data = (await Promise.all(page.map((i) => store.get(`aud/${owner.id}/${i}`, { type: "json" })))).filter(Boolean);
    return json(200, { data, has_more: ids.length > limit });
  }

  if (R === "GET projects") {
    const ps = await Promise.all((owner.projects || []).map((p) => store.get("proj/" + p, { type: "json" })));
    return json(200, { data: ps.filter((p) => p && p.owner === owner.id).map(publicProject) });
  }
  if (R === "POST projects") {
    const b = await readBody(req), name = cleanName(b.name);
    if (!name) fail(400, "invalid_name", "Give the project a name of 1 to 60 characters.");
    const pid = "prj_" + tok(16), plan = planOf(owner);
    await cas(store, "owner/" + owner.id, (o) => {     // reserve the slot first, so two clicks can't pass the plan's limit
      if ((o.projects || []).length >= plan.projects) fail(402, "plan_limit", `The ${plan.name} plan allows ${plan.projects} project${plan.projects > 1 ? "s" : ""}.`);
      return { value: { ...o, projects: [...(o.projects || []), pid] }, out: 1 };
    });
    const p = { id: pid, owner: owner.id, name, created: iso(now), origins: [], keys: {}, webhooks: {} };
    await store.setJSON("proj/" + pid, p, { onlyIfNew: true });
    await audit(ctx, owner.id, "project.created", { project: pid });
    return json(201, publicProject(p));
  }
  const pid = parts[2];
  if (R === "GET projects/:pid") return json(200, publicProject(await ownProject(ctx, owner, pid)));
  if (R === "PATCH projects/:pid") {
    await ownProject(ctx, owner, pid);
    const name = cleanName((await readBody(req)).name);
    if (!name) fail(400, "invalid_name", "Give the project a name of 1 to 60 characters.");
    const out = publicProject(await editProject(ctx, owner, pid, (p) => ({ ...p, name })));
    await audit(ctx, owner.id, "project.renamed", { project: pid });
    return json(200, out);
  }
  if (R === "POST projects/:pid/keys") {
    await ownProject(ctx, owner, pid);
    const mode = keyMode((await readBody(req)).mode), keys = newKeys(mode);
    const rec = await storeKeys(store, pid, mode, keys, now);
    await editProject(ctx, owner, pid, (p) => {
      if (p.keys && p.keys[mode]) fail(409, "keys_exist", `This project already has ${mode} keys. Roll or revoke them first.`);
      return { ...p, keys: { ...(p.keys || {}), [mode]: rec } };
    });
    await audit(ctx, owner.id, "keys.created", { project: pid, mode });
    return json(201, { mode, secret_key: keys.sk, publishable_key: keys.pk, created: rec.created, note: "Copy the secret key now. It won't be shown again." });
  }
  if (R === "POST projects/:pid/keys/:mode/roll") {
    await ownProject(ctx, owner, pid);
    const mode = parts[4], sk = newKeys(mode).sk, h = sha(sk);
    await store.setJSON("key/" + h, { pid, mode, kind: "sk", at: now }, { onlyIfNew: true });
    const old = await editProject(ctx, owner, pid, (p) => {
      if (!p.keys || !p.keys[mode]) fail(404, "not_found", `This project has no ${mode} keys yet.`);
      return { ...p, keys: { ...p.keys, [mode]: { ...p.keys[mode], sk: h, sk_hint: hint(sk), old: p.keys[mode].sk } } };
    });
    await store.delete("key/" + old.keys[mode].old);   // the old key stopped working at the project write above
    await audit(ctx, owner.id, "secret_key.rolled", { project: pid, mode });
    return json(200, { mode, secret_key: sk, note: "The old secret key no longer works. Copy this one now." });
  }
  if (R === "DELETE projects/:pid/keys/:mode") {
    await ownProject(ctx, owner, pid);
    const mode = parts[4];
    let gone = null;
    await editProject(ctx, owner, pid, (p) => { gone = p.keys && p.keys[mode]; const keys = { ...(p.keys || {}) }; delete keys[mode]; return { ...p, keys }; });
    if (gone) { await store.delete("key/" + gone.sk); await store.delete("key/" + gone.pk); await audit(ctx, owner.id, "keys.revoked", { project: pid, mode }); }
    return json(204, null);
  }
  if (R === "PUT projects/:pid/origins") {
    await ownProject(ctx, owner, pid);
    const origins = await setOrigins(store, pid, owner.id, (await readBody(req)).origins);
    await audit(ctx, owner.id, "origins.changed", { project: pid, count: origins.length });
    return json(200, { origins });
  }
  if (R === "PUT projects/:pid/webhook") {
    await ownProject(ctx, owner, pid);
    const b = await readBody(req), mode = keyMode(b.mode);
    if (b.url !== null && !validWebhookUrl(b.url)) fail(400, "invalid_url", "The webhook address must be a public https:// URL.");
    if (b.url !== null && mode === "live" && !planOf(owner).webhooks) fail(402, "plan_feature", `The ${planOf(owner).name} plan doesn't include webhooks.`);
    let secret = null;
    await editProject(ctx, owner, pid, (p) => {
      const hooks = { ...(p.webhooks || {}) };
      if (b.url === null) delete hooks[mode];
      else if (hooks[mode]) hooks[mode] = { ...hooks[mode], url: b.url };
      else { secret = newWhsec(); hooks[mode] = { url: b.url, sec: seal(ctx.k.whenc, secret) }; }
      return { ...p, webhooks: hooks };
    });
    await audit(ctx, owner.id, b.url === null ? "webhook.removed" : "webhook.set", { project: pid, mode });
    return json(200, { mode, url: b.url, ...(secret ? { secret, note: "Copy the signing secret now. It won't be shown again." } : {}) });
  }
  if (R === "POST projects/:pid/webhook/:mode/roll") {
    await ownProject(ctx, owner, pid);
    const mode = parts[4], secret = newWhsec();
    await editProject(ctx, owner, pid, (p) => {
      if (!p.webhooks || !p.webhooks[mode]) fail(404, "not_found", `No ${mode} webhook is set.`);
      return { ...p, webhooks: { ...p.webhooks, [mode]: { ...p.webhooks[mode], sec: seal(ctx.k.whenc, secret) } } };
    });
    await audit(ctx, owner.id, "webhook_secret.rolled", { project: pid, mode });
    return json(200, { mode, secret, note: "The old signing secret no longer works. Copy this one now." });
  }
  if (R === "POST projects/:pid/webhook/:mode/test") {
    const p = await ownProject(ctx, owner, pid), mode = parts[4], w = p.webhooks && p.webhooks[mode];
    if (!w) fail(404, "not_found", `No ${mode} webhook is set.`);
    const ev = newEvent("webhook.test", { session: "ses_test_" + tok(16), user: "test_user", mode: "shuffle", attempts_left: 10 }, now);
    const r = await deliver(ctx, w.url, unseal(ctx.k.whenc, w.sec), JSON.stringify(ev), now);
    return json(200, { delivered: r.ok, status: r.status, event: ev.id });
  }
  if (R === "GET projects/:pid/usage") {
    await ownProject(ctx, owner, pid);
    const months = await Promise.all(lastMonths(now, 7).map((m) => monthUsage(store, pid, m)));
    const plan = planOf(owner);
    const allLive = (await Promise.all((owner.projects || []).map((p) => monthUsage(store, p, months[0].month)))).reduce((s, u) => s + u.live, 0);
    return json(200, { months, plan: owner.plan || "free", limit: plan.monthly, used_this_month_all_projects: allLive });
  }
  if (R === "GET projects/:pid/events") {
    await ownProject(ctx, owner, pid);
    const u = new URL(req.url), mode = keyMode(u.searchParams.get("mode") || "live");
    const limit = Number(u.searchParams.get("limit") || 50), after = u.searchParams.get("starting_after");
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) fail(400, "invalid_limit", "limit must be 1 to 100.");
    if (after && !EVT_ID.test(after)) fail(400, "invalid_cursor", "starting_after must be an event id.");
    return json(200, await listEvents(store, envOf(pid, mode), { limit, starting_after: after }));
  }
  fail(404, "not_found", "Unknown dashboard route.");
}
export { EVT_ID };
