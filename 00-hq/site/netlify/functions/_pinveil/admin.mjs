// PinVeil owner admin (Kalpa standard ENG 146-147, 00-hq/standards/admin-page-12-2026-12-23.md): /pinveil/api/v1/admin/*.
// Lock: every call carries "Authorization: Bearer <PINVEIL_ADMIN_TOKEN>" (env, 32+ characters), compared in constant time
// on the server on every call. Without the env var every admin route answers 404, as if it didn't exist. Wrong tokens are
// limited to 10 per IP per 15 minutes (shared counter). Every admin action is written to the admin log BEFORE it runs.
// Never returned: passkey public keys, key hashes, webhook secrets, PINs, end-user ids, IP addresses.
//   GET  admin/owners?q=&limit=&after=        every customer: joined, last seen, plan, blocked; search by name or id
//   GET  admin/owners/:oid                    read-only "see what they see" (logged first): account, projects, this month's use
//   POST admin/owners/:oid/block {blocked, reason}     pause or unpause a customer (dashboard and new PIN sessions)
//   POST admin/owners/:oid/plan {plan, until}          set or end a plan by hand (e.g. after a refund in Razorpay/PayPal)
//   POST admin/owners/:oid/recovery           sign-in help: a one-time link (30 min) that lets them add a new passkey
//   GET  admin/errors                         recent server errors and which customer hit them (14 days)
//   GET  admin/switches  PUT admin/switches {sessions, demo, signups, webhooks}   feature off switches, no deploy needed
//   GET  admin/log                            every admin action
//   GET  admin/backup?after=                  a restorable copy of accounts, projects, keys and PIN records (ENG 13)
import { cas, eq, fail, hmac, iso, json, readBody, sha, tok, sharedLimited } from "./common.mjs";
import { PLANS, planId, monthUsage } from "./usage.mjs";
import { gcKey } from "./webhooks.mjs";

export const SWITCHES = ["sessions", "demo", "signups", "webhooks"];
export const BACKUP = ["owner/", "proj/", "key/", "orig/", "cred/", "acct/", "cfg/", "bill/"];
export const PAUSED = {
  sessions: "PIN entry is paused for a few minutes. Please try again shortly, or use another way to sign in.",
  demo: "The sandbox is paused for a few minutes. The rest of the page works.",
  signups: "New sign-ups are paused for a short while. Please try again later.",
};
const REC_MS = 30 * 60_000, ERR_DAYS = 14, LOG_DAYS = 365, OID = /^own_[A-Za-z0-9_-]{16,24}$/;
let seq = 0;   // orders records written in the same millisecond (as audit ids do in dash.mjs)
const sortId = (now) => now.toString(36).padStart(9, "0") + (seq = (seq + 1) % 1_679_616).toString(36).padStart(4, "0") + tok(6);

// ---------- feature switches (ENG 147) ----------
// Read from the store at most every 10 s per function copy. If the store can't be read, the last known value stays
// ("a switch that can't be read leaves the feature as it last was"); a fresh copy that has never read it assumes "on".
let cache = { at: -1e15, val: null };
export async function switches(ctx) {
  if (ctx.now - cache.at < 10_000 && cache.val) return cache.val;
  try {
    const v = ctx.store ? await ctx.store.get("cfg/switches", { type: "json" }) : null;
    cache = { at: ctx.now, val: Object.fromEntries(SWITCHES.map((k) => [k, !(v && v[k] === false)])) };
  } catch { if (!cache.val) cache = { at: ctx.now, val: Object.fromEntries(SWITCHES.map((k) => [k, true])) }; }
  return cache.val;
}
export const _resetSwitches = () => { cache = { at: -1e15, val: null }; };
export async function needOn(ctx, name) {
  if (!(await switches(ctx))[name]) fail(503, "paused", PAUSED[name]);
}

// ---------- errors (item 10) ----------
export async function recordError(ctx, route, message) {
  if (!ctx.store) return;
  const id = sortId(ctx.now), exp = ctx.now + ERR_DAYS * 86_400_000, key = "err/" + id;
  await ctx.store.setJSON(key, { at: iso(ctx.now), route: String(route).slice(0, 80), message: String(message).slice(0, 200), owner: ctx.who || null });
  await ctx.store.setJSON(gcKey(exp, key), {});
}

// ---------- lock + log ----------
async function needAdmin(ctx, req) {
  const want = String(ctx.adminToken || "");
  if (want.length < 32) fail(404, "not_found", "No such route.");
  const got = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  if (got && eq(got, want)) return;
  if (await sharedLimited(ctx.store, "admbad/" + hmac(ctx.k.ip, ctx.ip), 10, 15 * 60_000, ctx.now))
    fail(429, "rate_limited", "Too many wrong admin tokens. Wait 15 minutes.", { retry_after_s: 900 });
  fail(401, "admin_only", "Admin token needed.");
}
async function adminLog(ctx, action, more = {}) {
  const id = "adm_" + sortId(ctx.now), exp = ctx.now + LOG_DAYS * 86_400_000, key = "adm/" + id;
  await ctx.store.setJSON(key, { id, at: iso(ctx.now), action, ...more });
  await ctx.store.setJSON(gcKey(exp, key), {});
}
async function newest(store, prefix, limit, after) {
  const { blobs } = await store.list({ prefix });
  const keys = blobs.map((b) => b.key).filter((k) => !after || k.slice(prefix.length) < after).sort().reverse();
  const page = keys.slice(0, limit);
  const data = (await Promise.all(page.map((k) => store.get(k, { type: "json" })))).filter(Boolean);
  return { data, next: keys.length > limit ? page[page.length - 1].slice(prefix.length) : null };
}
const row = (o, now) => ({ id: o.id, name: o.name, created: o.created, last_seen: o.last_seen || null, plan: planId(o, now),
  plan_until: o.plan_until ? iso(o.plan_until) : null, projects: (o.projects || []).length, passkeys: (o.creds || []).length,
  blocked: !!o.blocked, blocked_reason: o.blocked ? o.blocked_reason || "" : null });
const limitOf = (u) => { const n = Number(u.searchParams.get("limit") || 50); if (!Number.isInteger(n) || n < 1 || n > 100) fail(400, "invalid_limit", "limit must be 1 to 100."); return n; };

export async function admin(ctx, req, route) {
  await needAdmin(ctx, req);
  const { store, now } = ctx, u = new URL(req.url), parts = route.split("/"), M = req.method;
  const R = M + " " + parts.slice(1).map((p, i) => (i === 1 && parts[1] === "owners" ? ":oid" : p)).join("/");
  const oid = parts[2];
  const owner = async () => {
    if (!OID.test(oid || "")) fail(404, "not_found", "No such customer.");
    const o = await store.get("owner/" + oid, { type: "json" });
    if (!o) fail(404, "not_found", "No such customer.");
    return o;
  };

  if (R === "GET owners") {
    const q = String(u.searchParams.get("q") || "").trim().toLowerCase().slice(0, 60), limit = limitOf(u);
    const { blobs } = await store.list({ prefix: "owner/" });
    const all = (await Promise.all(blobs.map((b) => store.get(b.key, { type: "json" })))).filter(Boolean)
      .filter((o) => !q || String(o.name || "").toLowerCase().includes(q) || o.id.toLowerCase().includes(q))
      .sort((a, b) => (a.created < b.created ? 1 : a.created > b.created ? -1 : 0));
    return json(200, { data: all.slice(0, limit).map((o) => row(o, now)), total: all.length });
  }
  if (R === "GET owners/:oid") {
    const o = await owner();
    await adminLog(ctx, "viewed_as_customer", { owner: o.id });          // written before anything is shown
    const m = iso(now).slice(0, 7);
    const projects = (await Promise.all((o.projects || []).map((p) => store.get("proj/" + p, { type: "json" })))).filter(Boolean);
    const out = await Promise.all(projects.map(async (p) => ({ id: p.id, name: p.name, created: p.created, origins: p.origins || [],
      keys: { test: !!(p.keys && p.keys.test), live: !!(p.keys && p.keys.live) },
      webhooks: { test: !!(p.webhooks && p.webhooks.test), live: !!(p.webhooks && p.webhooks.live) },
      usage_this_month: await monthUsage(store, p.id, m) })));
    return json(200, { owner: row(o, now), limits: PLANS[planId(o, now)], projects: out });
  }
  if (R === "POST owners/:oid/block") {
    const b = await readBody(req), blocked = b.blocked === true, reason = String(b.reason || "").slice(0, 200);
    const o = await owner();
    await adminLog(ctx, blocked ? "blocked" : "unblocked", { owner: o.id, reason });
    const n = await cas(store, "owner/" + o.id, (c) => { const v = { ...c, blocked, blocked_reason: blocked ? reason : "" }; return { value: v, out: v }; });
    return json(200, row(n, now));
  }
  if (R === "POST owners/:oid/plan") {
    const b = await readBody(req), plan = b.plan;
    if (!Object.prototype.hasOwnProperty.call(PLANS, plan)) fail(400, "invalid_plan", "plan must be free, starter or pro.");
    const until = b.until == null ? null : Date.parse(b.until);
    if (until !== null && (!Number.isFinite(until) || until <= now)) fail(400, "invalid_until", "until must be a future date, or null for no end.");
    const o = await owner();
    await adminLog(ctx, "plan_set", { owner: o.id, plan, until: until ? iso(until) : null });
    const n = await cas(store, "owner/" + o.id, (c) => { const v = { ...c, plan, plan_until: plan === "free" ? null : until }; return { value: v, out: v }; });
    return json(200, row(n, now));
  }
  if (R === "POST owners/:oid/recovery") {
    const o = await owner();
    await adminLog(ctx, "signin_help", { owner: o.id });
    const t = "pvr_" + tok(24), exp = now + REC_MS, key = "rec/" + sha(t);
    await store.setJSON(key, { oid: o.id, exp });
    await store.setJSON(gcKey(exp, key), {});
    return json(200, { link: u.origin + "/pinveil/dashboard/#recover=" + t, expires_at: iso(exp),
      note: "Send this link to the customer yourself. It works once, for 30 minutes, and lets them add a new passkey to this account." });
  }
  if (R === "GET backup") {
    // ENG 13: a full copy of what's needed to rebuild every account (owners, projects, key and origin indexes, passkey
    // index, end-user PIN records, switches, payment markers). PIN records are salted hashes peppered with a key derived
    // from PINVEIL_SECRET, so a backup alone can't check or reveal a PIN. Events, deliveries and usage are left out
    // (they rebuild themselves). 500 records a page; restore with 08-microapps/pinveil/dev/restore-backup.mjs.
    const after = String(u.searchParams.get("after") || "");
    if (!after) await adminLog(ctx, "backup");
    const keys = [];
    for (const prefix of BACKUP) { const { blobs } = await store.list({ prefix }); for (const b of blobs) keys.push(b.key); }
    keys.sort();
    const page = keys.filter((k) => !after || k > after).slice(0, 500);
    const items = {};
    for (const k of page) items[k] = await store.get(k, { type: "json" });
    return json(200, { at: iso(now), format: "pinveil-backup-1", total: keys.length, items, next: page.length === 500 && keys.length > keys.indexOf(page[499]) + 1 ? page[499] : null });
  }
  if (R === "GET errors") return json(200, await newest(store, "err/", limitOf(u), u.searchParams.get("after")));
  if (R === "GET log") return json(200, await newest(store, "adm/", limitOf(u), u.searchParams.get("after")));
  if (R === "GET switches") { _resetSwitches(); return json(200, await switches(ctx)); }
  if (R === "PUT switches") {
    const b = await readBody(req), change = {};
    for (const k of SWITCHES) if (k in b) { if (typeof b[k] !== "boolean") fail(400, "invalid_switch", k + " must be true or false."); change[k] = b[k]; }
    if (!Object.keys(change).length) fail(400, "invalid_switch", "Send at least one of " + SWITCHES.join(", ") + ".");
    await adminLog(ctx, "switches", change);
    const v = await cas(store, "cfg/switches", (c) => { const n = { ...(c || {}), ...change }; return { value: n, out: n }; });
    _resetSwitches();
    return json(200, Object.fromEntries(SWITCHES.map((k) => [k, v[k] !== false])));
  }
  fail(404, "not_found", "No such admin route.");
}

// Dashboard side of sign-in help: the one-time recovery token, checked and spent.
export async function recoveryOwner(ctx, token) {
  if (typeof token !== "string" || !/^pvr_[A-Za-z0-9_-]{32}$/.test(token)) fail(400, "invalid_recovery", "That sign-in help link isn't valid.");
  const r = await ctx.store.get("rec/" + sha(token), { type: "json" });
  if (!r || r.exp <= ctx.now) fail(410, "recovery_expired", "That sign-in help link has expired or was used. Ask for a new one.");
  const o = await ctx.store.get("owner/" + r.oid, { type: "json" });
  if (!o) fail(410, "recovery_expired", "That sign-in help link has expired or was used. Ask for a new one.");
  return { owner: o, key: "rec/" + sha(token) };
}
