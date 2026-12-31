// PinVeil v2 shared helpers: replies in the contract's error shape, body reading with a byte cap, random ids, hashes,
// constant-time compare, compare-and-swap on Netlify Blobs, and rate limiters. No route logic lives here.
import { createHash, createHmac, randomBytes, timingSafeEqual } from "node:crypto";

export const HEAD = { "cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer" };

export function json(status, obj, extra = {}) {
  return new Response(obj === null ? null : JSON.stringify(obj), {
    status, headers: { ...HEAD, ...(obj === null ? {} : { "content-type": "application/json; charset=utf-8" }), ...extra } });
}
// Contract error shape: {"error":{"code","message", ...extra fields such as retry_after_s}}
// A 429 always says when to come back, in the body (retry_after_s) and in the standard Retry-After header (RFC 9110).
export function err(status, code, message, more = {}) {
  if (status !== 429) return json(status, { error: { code, message, ...more } });
  const wait = Number.isInteger(more.retry_after_s) && more.retry_after_s > 0 ? more.retry_after_s : 60;
  return json(429, { error: { code, message, ...more, retry_after_s: wait } }, { "retry-after": String(wait) });
}
// GET answers the dashboard polls every few seconds: a weak ETag over the body, and 304 with no body when the browser's
// If-None-Match still matches, so a quiet project costs one tiny reply per poll (RFC 9110 sec. 8.8.3, 13.1.2).
export function tagged(req, obj) {
  const body = JSON.stringify(obj), tag = 'W/"' + sha(body).slice(0, 27) + '"';
  const seen = (req.headers.get("if-none-match") || "").split(",").map((x) => x.trim());
  if (seen.includes(tag)) return new Response(null, { status: 304, headers: { ...HEAD, etag: tag } });
  return new Response(body, { status: 200, headers: { ...HEAD, "content-type": "application/json; charset=utf-8", etag: tag } });
}
// Throw one of these anywhere in a route; the router turns it into the reply.
export const fail = (status, code, message, more) => { throw err(status, code, message, more); };

export const b64u = (buf) => Buffer.from(buf).toString("base64url");
export const tok = (n = 24) => b64u(randomBytes(n));
export const sha = (s) => createHash("sha256").update(String(s)).digest("base64url");
export const hmac = (key, s) => createHmac("sha256", key).update(String(s)).digest("base64url");
export function eq(a, b) {
  const x = Buffer.from(String(a)), y = Buffer.from(String(b));
  return x.length === y.length && timingSafeEqual(x, y);
}
export const sleep = (ms) => new Promise((r) => setTimeout(r, Math.max(0, ms)));
export const iso = (ms) => new Date(ms).toISOString();
export const month = (ms) => iso(ms).slice(0, 7);          // "2026-12" (UTC)

// Every key PinVeil needs comes from the one env secret, each under its own label, so one leak never hands out another.
export function deriveKeys(secret) {
  if (typeof secret !== "string" || secret.length < 32) return null;
  const k = (label) => createHmac("sha256", secret).update("pinveil/v2/" + label).digest();
  return { pepper: k("pepper"), ids: k("ids"), cookie: k("dash-cookie"), whenc: k("whsec-enc"), ip: k("ip") };
}

export const RX = {
  ID: /^[A-Za-z0-9_-]{22,64}$/,
  USER: /^[A-Za-z0-9._@-]{1,64}$/,
  PIN: /^[0-9]{4,8}$/,
  PID: /^prj_[A-Za-z0-9_-]{22}$/,
};

// Reads the body without ever holding more than `max` bytes, then parses one JSON object.
export async function readBody(req, max = 2048) {
  if (!/^application\/json\b/i.test(req.headers.get("content-type") || "")) fail(415, "unsupported_media_type", "Send the body as JSON (content-type: application/json).");
  if (Number(req.headers.get("content-length") || 0) > max) fail(413, "body_too_large", `The body is larger than ${max} bytes.`);
  let raw = "";
  if (req.body) {
    const reader = req.body.getReader(), parts = [];
    let size = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > max) { reader.cancel().catch(() => {}); fail(413, "body_too_large", `The body is larger than ${max} bytes.`); }
      parts.push(value);
    }
    raw = Buffer.concat(parts).toString("utf8");
  }
  let b;
  try { b = JSON.parse(raw); } catch { fail(400, "bad_json", "The body isn't valid JSON."); }
  if (!b || typeof b !== "object" || Array.isArray(b)) fail(400, "bad_request", "The body must be a JSON object.");
  return b;
}

// Compare-and-swap on one blob. @netlify/blobs 11 writes atomically with onlyIfMatch (ETag) / onlyIfNew, so two function
// copies can't both win. `change(current)` returns {value, out} to write, or {out} alone to leave the blob as it is.
// Every written value gets a bumped `v`, so its ETag (an MD5 of the content) always changes.
export async function cas(store, key, change, tries = 6) {
  for (let i = 0; i < tries; i++) {
    const got = await store.getWithMetadata(key, { type: "json" });
    const cur = got ? got.data : null;
    const step = await change(cur);
    if (!step || !("value" in step)) return step ? step.out : undefined;
    const value = { ...step.value, v: ((cur && cur.v) || 0) + 1 };
    const res = got && got.etag ? await store.setJSON(key, value, { onlyIfMatch: got.etag }) : await store.setJSON(key, value, { onlyIfNew: true });
    if (!res || res.modified !== false) return step.out;
    await sleep(5 + Math.floor(Math.random() * 20 * (i + 1)));   // someone else wrote first: read again
  }
  fail(503, "busy", "Too many changes at once. Try again in a moment.");
}

// Per function copy, sliding window: cheap first line against floods (each Netlify copy keeps its own count).
export function limited(map, key, max, windowMs, now) {
  const t = (map.get(key) || []).filter((x) => now - x < windowMs);
  t.push(now); map.set(key, t);
  if (map.size > 5000) trim(map, windowMs, now);
  return t.length > max;
}
// Keeps the map small without wiping everyone's count: a flood of fresh addresses must not reset a busy one (pen test F5).
// Drop idle keys first, then light ones (1-2 hits), and only then the oldest.
function trim(map, windowMs, now) {
  for (const pass of [(v) => !v.length || now - v[v.length - 1] >= windowMs, (v) => v.length <= 2, () => true])
    for (const [k, v] of map) { if (map.size <= 4000) return; if (pass(v)) map.delete(k); }
}
// Shared across every copy through Blobs (fixed window, one small blob per key). Used where the count must hold
// everywhere: sessions per project, demo pads and sign-ups per IP. Fails closed (counts as limited) if Blobs is too busy.
export async function sharedLimited(store, key, max, windowMs, now) {
  const w = Math.floor(now / windowMs), exp = (w + 1) * windowMs, blob = `rl/${key}/${w}`;   // one blob per window (pen test F14)
  try {
    const out = await cas(store, blob, (cur) => {
      const n = cur ? cur.n + 1 : 1;
      return { value: { w, n, exp }, out: { limited: n > max, first: n === 1 } };
    });
    // the first hit of a window books the blob for the cleanup sweep (gc/<exp>/<key>, see webhooks.mjs), so counters and the
    // keyed IP hashes in their names are gone one window after it ends
    if (out.first) await store.setJSON(`gc/${String(exp + windowMs).padStart(15, "0")}/${blob}`, {});
    return out.limited;
  } catch (e) { if (e instanceof Response) return true; throw e; }
}
