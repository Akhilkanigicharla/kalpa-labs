// PinVeil v2 projects: secret/publishable keys (kept only as SHA-256 hashes), allowed browser origins with CORS, and the
// encrypted webhook secret. A key is valid only while its own lookup record AND the project's current hash both match,
// so rolling or revoking a key (one atomic project write) cuts the old key off even if a lookup record is left behind.
import { createCipheriv, createDecipheriv, randomBytes } from "node:crypto";
import { cas, fail, sha, tok, RX } from "./common.mjs";

export const KEY_RX = /^Bearer ((pv_secret)_(test|live)_[A-Za-z0-9_-]{43})$/;
export const MODES_KEY = new Set(["test", "live"]);
export const envOf = (pid, mode) => pid + (mode === "live" ? ".l" : ".t");
export const hint = (key) => key.slice(0, 8) + "…" + key.slice(-4);

export function newKeys(mode) {
  return { sk: `pv_secret_${mode}_${tok(32)}`, pk: `pv_pub_${mode}_${tok(24)}` };
}

// Writes the two lookup records for a fresh key pair and returns what the project record keeps (hashes and hints only).
export async function storeKeys(store, pid, mode, keys, now, exp) {
  for (const [kind, key] of [["sk", keys.sk], ["pk", keys.pk]]) {
    const r = await store.setJSON("key/" + sha(key), { pid, mode, kind, at: now, ...(exp ? { exp } : {}) }, { onlyIfNew: true });
    if (r && r.modified === false) fail(503, "busy", "Couldn't make a key. Try again.");
  }
  return { sk: sha(keys.sk), pk: sha(keys.pk), sk_hint: hint(keys.sk), pk_hint: hint(keys.pk), created: new Date(now).toISOString() };
}

// Business server auth: "Authorization: Bearer pv_secret_test_…|pv_secret_live_…" -> { project, mode, env }.
export async function authSecret(req, store, now) {
  const m = KEY_RX.exec(req.headers.get("authorization") || "");
  const bad = () => fail(401, "unauthorized", "Missing or wrong secret key.");
  if (!m) bad();
  const h = sha(m[1]), rec = await store.get("key/" + h, { type: "json" });
  if (!rec || rec.kind !== "sk" || rec.mode !== m[3] || (rec.exp && now > rec.exp)) bad();
  const project = await store.get("proj/" + rec.pid, { type: "json" });
  if (!project || !project.keys || !project.keys[rec.mode] || project.keys[rec.mode].sk !== h || (project.exp && now > project.exp)) bad();
  return { project, mode: rec.mode, env: envOf(project.id, rec.mode) };
}

export function cleanName(name) {
  if (typeof name !== "string") return null;
  const n = name.normalize("NFC").replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, "").trim();
  return n.length >= 1 && n.length <= 60 ? n : null;
}

// Exact origins only: "https://shop.example.com" or "https://shop.example.com:8443"; no path, slash, user or wildcard.
export function validOrigin(o) {
  if (typeof o !== "string" || o.length > 200) return false;
  let u; try { u = new URL(o); } catch { return false; }
  return u.protocol === "https:" && !u.username && !u.password && u.origin === o &&
    /^(\[[0-9a-f:.]+\]|[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*)$/.test(u.hostname);   // no "*" or other wildcards
}
const LOCAL = /^http:\/\/localhost(:\d{1,5})?$/;

// May this Origin read this browser route's reply (and act on it)? No Origin header = not a browser = allowed (the
// session token is the real lock). PinVeil's own pages (phone page, demo) count as allowed where they need to be.
export function originAllowed(project, mode, origin, own, route) {
  if (!origin) return true;
  if (origin === own && (route === "pair" || route === "phone" || project.demo)) return true;
  if (mode === "test" && LOCAL.test(origin)) return true;
  return Array.isArray(project.origins) && project.origins.includes(origin);
}

// A preflight (OPTIONS) carries no session, so it is answered from an index of every project's allowed origins.
// The real request is then checked against the session's own project before anything changes.
export async function preflightAllowed(store, origin, own) {
  if (!origin) return false;
  if (origin === own || LOCAL.test(origin)) return true;
  if (!validOrigin(origin)) return false;
  const idx = await store.get("orig/" + sha(origin), { type: "json" });
  return !!(idx && idx.p && idx.p.length);
}

export function corsHeaders(origin, allowed) {
  return { vary: "Origin", ...(origin && allowed ? { "access-control-allow-origin": origin } : {}) };
}

// Replaces a project's origin list and keeps the preflight index in step (two writes; see SERVER.md for the gap).
export async function setOrigins(store, pid, owner, list) {
  if (!Array.isArray(list) || list.length > 20) fail(400, "invalid_origins", "Send up to 20 origins.");
  const clean = [...new Set(list)];
  for (const o of clean) if (!validOrigin(o)) fail(400, "invalid_origins", "Each origin must be exactly https://host or https://host:port, with no path or slash at the end.");
  const before = await cas(store, "proj/" + pid, (p) => {
    if (!p || p.owner !== owner) fail(404, "not_found", "No such project.");
    return { value: { ...p, origins: clean }, out: p.origins || [] };
  });
  const add = clean.filter((o) => !before.includes(o)), drop = before.filter((o) => !clean.includes(o));
  for (const o of add) await cas(store, "orig/" + sha(o), (c) => ({ value: { p: [...new Set([...((c && c.p) || []), pid])] }, out: 1 }));
  for (const o of drop) await cas(store, "orig/" + sha(o), (c) => ({ value: { p: ((c && c.p) || []).filter((x) => x !== pid) }, out: 1 }));
  return clean;
}

// Webhook secrets must be usable for signing, so they are kept encrypted (AES-256-GCM, key from PINVEIL_SECRET).
export function seal(key, text) {
  const iv = randomBytes(12), c = createCipheriv("aes-256-gcm", key, iv);
  const ct = Buffer.concat([c.update(text, "utf8"), c.final()]);
  return [iv, ct, c.getAuthTag()].map((b) => b.toString("base64url")).join(".");
}
export function unseal(key, box) {
  const [iv, ct, tag] = String(box).split(".").map((s) => Buffer.from(s, "base64url"));
  const d = createDecipheriv("aes-256-gcm", key, iv); d.setAuthTag(tag);
  return Buffer.concat([d.update(ct), d.final()]).toString("utf8");
}
export const newWhsec = () => "pv_hook_" + tok(32);

export const validPid = (pid) => RX.PID.test(pid || "");
