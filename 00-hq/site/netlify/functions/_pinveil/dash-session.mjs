// PinVeil dashboard sign-in: the signed session cookie, its server record, and the one-time WebAuthn challenge.
// Split out of dash.mjs (one job per file). Cookies are HttpOnly, Secure, SameSite=Strict and HMAC-signed with ctx.k.cookie.
import { cas, eq, fail, hmac, iso, tok, RX } from "./common.mjs";
import { gcKey } from "./webhooks.mjs";

export const SESSION_S = 12 * 3600, CHAL_S = 300;
export const COOKIE = "__Host-pv_dash", CHAL = "__Host-pv_chal";

export const cookieLine = (name, value, maxAge) => `${name}=${value}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=${maxAge}`;
function readCookie(req, name) {
  for (const part of (req.headers.get("cookie") || "").split(";")) {
    const i = part.indexOf("="); if (i < 0) continue;
    if (part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return "";
}
export function withCookies(res, lines) {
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
export async function signedIn(ctx, req) {
  const v = unsign(ctx, readCookie(req, COOKIE));
  if (!v) return null;
  const [sid, exp] = v.split(".");
  if (!RX.ID.test(sid || "") || !(Number(exp) > ctx.now)) return null;
  const s = await ctx.store.get("dses/" + sid, { type: "json" });
  if (!s || s.exp <= ctx.now) return null;
  const owner = await ctx.store.get("owner/" + s.oid, { type: "json" });
  return owner ? { owner, sid, at: s.at || 0 } : null;
}
export async function needOwner(ctx, req) {
  const s = await signedIn(ctx, req);
  if (!s) fail(401, "signed_out", "Please sign in again.");
  ctx.who = s.owner.id;
  if (s.owner.blocked) fail(403, "account_paused", "This account is paused. Write to hustlerlobo29@gmail.com and we'll sort it out.");
  // "last seen" for the admin page, written at most once an hour per owner
  if (!s.owner.last_seen || ctx.now - Date.parse(s.owner.last_seen) > 3600_000)
    ctx.defer(cas(ctx.store, "owner/" + s.owner.id, (o) => (o ? { value: { ...o, last_seen: iso(ctx.now) }, out: 1 } : { out: 0 })));
  return s;
}
export async function startSession(ctx, oid) {
  const sid = tok(24), exp = ctx.now + SESSION_S * 1000;
  await ctx.store.setJSON("dses/" + sid, { oid, exp, at: ctx.now });
  await ctx.store.setJSON(gcKey(exp, "dses/" + sid), {});
  return cookieLine(COOKIE, signed(ctx, `${sid}.${exp}`), SESSION_S);
}

// One-time WebAuthn challenge: stored server-side, pointed to by a short signed cookie, used at most once.
export async function saveChallenge(ctx, data) {
  const cid = tok(18), exp = ctx.now + CHAL_S * 1000;
  await ctx.store.setJSON("chal/" + cid, { ...data, exp });
  await ctx.store.setJSON(gcKey(exp, "chal/" + cid), {});
  return cookieLine(CHAL, signed(ctx, cid), CHAL_S);
}
export async function takeChallenge(ctx, req, kind) {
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
