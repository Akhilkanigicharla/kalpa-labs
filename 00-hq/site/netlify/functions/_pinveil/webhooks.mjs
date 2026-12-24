// PinVeil v2 events and webhooks. Every event is logged per project and key mode (30 days) and, where a webhook is set,
// POSTed signed: header "PinVeil-Signature: t=<unix>,v1=<hex HMAC-SHA256(whsec, t + "." + raw body)>", plus the
// Standard Webhooks "webhook-id" (the event id, same on every retry) and "webhook-timestamp" headers. Delivery is tried
// once right away (5 s timeout, after the reply where the platform allows), then up to 5 retries (1 min, 10 min, 1 h, 6 h,
// 24 h, each +-10% jitter so retries from one outage don't arrive together) from a queue in Blobs that busy function copies
// work through now and then. 410 Gone stops the retries. Every attempt is written to a delivery log (30 days) that the
// dashboard shows live. At-least-once: receivers dedupe on `id`. Events and the log never carry PINs, taps or layouts.
import { createHmac, randomInt, timingSafeEqual } from "node:crypto";
import { lookup as dnsLookup } from "node:dns/promises";
import { isIP } from "node:net";
import { request as httpsRequest } from "node:https";
import { cas, iso, tok } from "./common.mjs";
import { envOf, unseal } from "./projects.mjs";
import { planOf } from "./usage.mjs";
import { switches } from "./admin.mjs";

const PAUSE_MS = 10 * 60_000;   // webhooks switched off on the admin page: events wait in the queue and go out after

export const TYPES = new Set(["pin.verified", "pin.failed", "pin.locked", "pairing.rejected", "account.unlocked"]);
export const RETRY_S = [60, 600, 3600, 21600, 86400];
export const TOLERANCE_S = 300, TIMEOUT_MS = 5000, KEEP_DAYS = 30;
// The wait before retry n (1-based), with +-10% jitter (Standard Webhooks spec: exponential backoff with random jitter).
export const retryDelayMs = (n) => Math.round(RETRY_S[n - 1] * 1000 * (0.9 + randomInt(0, 201) / 1000));

export function sign(secret, t, raw) {
  return `t=${t},v1=${createHmac("sha256", secret).update(t + "." + raw).digest("hex")}`;
}
// For business servers (and our tests): true only if a v1 signature matches and t is within 300 s of now.
export function verifySignature(header, raw, secret, { now = Date.now(), tolerance = TOLERANCE_S } = {}) {
  if (typeof header !== "string" || typeof raw !== "string" || typeof secret !== "string") return false;
  let t = null; const sigs = [];
  for (const part of header.split(",")) {
    const [k, v] = part.trim().split("=");
    if (k === "t" && /^\d{1,12}$/.test(v || "")) t = Number(v);
    else if (k === "v1" && /^[0-9a-f]{64}$/.test(v || "")) sigs.push(v);
  }
  if (t === null || !sigs.length || Math.abs(Math.floor(now / 1000) - t) > tolerance) return false;
  const want = Buffer.from(createHmac("sha256", secret).update(t + "." + raw).digest("hex"));
  return sigs.some((s) => timingSafeEqual(Buffer.from(s), want));
}

const pad = (n) => String(n).padStart(15, "0");
const dayOf = (ms) => iso(ms).slice(0, 10).replace(/-/g, "");
export const newEvent = (type, data, now) => ({ id: "evt_" + now.toString(36).padStart(9, "0") + tok(12), type, created: iso(now), data });
const evtTime = (id) => parseInt(String(id).slice(4, 13), 36);

// --- SSRF guard: webhooks may only reach public internet addresses over https. Pen test 22 Dec 2026 (PENTEST-2026-12-22.md
// F1, F2): IPv6 addresses that carry an IPv4 address inside them (::ffff:7f00:1, NAT64 64:ff9b::, 6to4 2002::, ::a.b.c.d) are
// judged by that IPv4 address, and the address is checked again at connect time (DNS rebinding) by the sender itself.
function v4Private(a, b) {
  return a === 0 || a === 10 || a === 127 || (a === 100 && b >= 64 && b <= 127) || (a === 169 && b === 254) ||
    (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168) || (a === 192 && b === 0) || (a === 198 && (b === 18 || b === 19)) ||
    (a === 198 && b === 51) || (a === 203 && b === 0) || a >= 224;     // 198.51.100/24 and 203.0.113/24 are documentation ranges
}
// 16 bytes of an IPv6 address (any spelling node:net accepts, zone id dropped), or null.
function v6Bytes(ip) {
  let x = ip.toLowerCase().replace(/%.*$/, "");
  if (isIP(x) !== 6) return null;
  const tail = /(\d+\.\d+\.\d+\.\d+)$/.exec(x);
  if (tail) { const q = tail[1].split(".").map(Number); x = x.slice(0, -tail[1].length) + ((q[0] << 8) | q[1]).toString(16) + ":" + ((q[2] << 8) | q[3]).toString(16); }
  const [head, rest] = x.includes("::") ? x.split("::") : [x, null];
  const h = head ? head.split(":") : [], r = rest ? rest.split(":") : [];
  const groups = rest === null ? h : [...h, ...new Array(8 - h.length - r.length).fill("0"), ...r];
  if (groups.length !== 8) return null;
  const out = [];
  for (const g of groups) { const n = parseInt(g, 16); out.push(n >> 8, n & 255); }
  return out;
}
export function privateIp(ip) {
  if (isIP(ip) === 4) { const [a, b] = ip.split(".").map(Number); return v4Private(a, b); }
  const by = v6Bytes(ip);
  if (!by) return true;                                                   // anything unreadable counts as private
  const zero = (from, to) => by.slice(from, to).every((v) => v === 0);
  if (zero(0, 10) && by[10] === 255 && by[11] === 255) return v4Private(by[12], by[13]);           // ::ffff:a.b.c.d (mapped)
  if (zero(0, 12)) return true;                                                                       // ::, ::1, ::a.b.c.d (old compatible form)
  if (by[0] === 0x00 && by[1] === 0x64 && by[2] === 0xff && by[3] === 0x9b) return true;            // NAT64 64:ff9b::/96 and 64:ff9b:1::/48
  if (by[0] === 0x20 && by[1] === 0x02) return true;                                                  // 6to4 2002::/16 (tunnels to any IPv4)
  if (by[0] === 0x20 && by[1] === 0x01 && by[2] === 0x00 && by[3] === 0x00) return true;             // Teredo 2001::/32
  if (by[0] === 0x20 && by[1] === 0x01 && by[2] === 0x0d && by[3] === 0xb8) return true;             // documentation 2001:db8::/32
  if (by[0] === 0x01 && by[1] === 0x00 && zero(2, 8)) return true;                                    // discard 100::/64
  return (by[0] & 0xfe) === 0xfc || (by[0] === 0xfe && (by[1] & 0xc0) !== 0) || by[0] === 0xff;     // fc00::/7, fe80::/10 + fec0::/10, ff00::/8
}
export function validWebhookUrl(s) {
  if (typeof s !== "string" || s.length > 500) return false;
  let u; try { u = new URL(s); } catch { return false; }
  if (u.protocol !== "https:" || u.username || u.password || u.hash) return false;
  const h = u.hostname.replace(/^\[|\]$/g, "");
  if (isIP(h)) return !privateIp(h);
  return h.includes(".") && !h.endsWith(".") && !/(^|\.)(localhost|local|internal|localdomain|home|lan|test|invalid|example|onion|arpa)$/i.test(h);
}
async function publicHost(host, lookup) {
  const h = host.replace(/^\[|\]$/g, "");
  if (isIP(h)) return !privateIp(h);
  const addrs = await lookup(h, { all: true });
  return addrs.length > 0 && addrs.every((a) => !privateIp(a.address));
}
// The lookup the socket itself uses: every answer is checked at connect time, so a name that answered "public" a moment ago
// and "127.0.0.1" now (DNS rebinding) is refused before any byte is sent.
export function guardedLookup(lookup) {
  return (host, opts, cb) => {
    if (typeof opts === "function") { cb = opts; opts = {}; }
    Promise.resolve(lookup(host, { all: true })).then((addrs) => {
      const list = (addrs || []).filter((a) => a && (opts.family ? a.family === opts.family : true));
      if (!list.length || list.some((a) => privateIp(a.address))) { const e = new Error("webhook host is not public"); e.code = "EPRIVATE"; return cb(e); }
      if (opts.all) cb(null, list.map((a) => ({ address: a.address, family: a.family })));
      else cb(null, list[0].address, list[0].family);
    }, (e) => cb(e));
  };
}
// The production sender: node:https with the guarded lookup, no redirects, 3 s for the whole exchange, body never read.
function httpsPost(url, headers, body, lookup) {
  return new Promise((resolve) => {
    const u = new URL(url);
    const req = httpsRequest({ protocol: "https:", hostname: u.hostname.replace(/^\[|\]$/g, ""), port: u.port || 443, path: u.pathname + u.search,
      method: "POST", headers: { ...headers, "content-length": Buffer.byteLength(body) }, lookup: guardedLookup(lookup), timeout: TIMEOUT_MS,
      servername: isIP(u.hostname.replace(/^\[|\]$/g, "")) ? undefined : u.hostname, agent: false }, (res) => {
      res.resume(); res.destroy(); clearTimeout(t); resolve({ ok: res.statusCode >= 200 && res.statusCode < 300, status: res.statusCode });
    });
    const t = setTimeout(() => req.destroy(new Error("timeout")), TIMEOUT_MS);
    req.on("timeout", () => req.destroy(new Error("timeout")));
    req.on("error", () => { clearTimeout(t); resolve({ ok: false, status: 0 }); });
    req.end(body);
  });
}

// One signed POST. Never follows redirects (a redirect could point inside a network). Returns {ok, status}.
// ctx.fetch is the tests' fake outside world; without it the guarded node:https sender is used.
export async function deliver(ctx, url, secret, raw, now) {
  try {
    const lookup = ctx.lookup || dnsLookup;
    if (!validWebhookUrl(url) || !(await publicHost(new URL(url).hostname, lookup))) return { ok: false, status: 0 };
    const t = Math.floor(now / 1000), id = /^\{"id":"(evt_[0-9A-Za-z_-]{9,40})"/.exec(raw);
    const headers = { "content-type": "application/json", "user-agent": "PinVeil-Webhooks/1", "pinveil-signature": sign(secret, t, raw),
      "webhook-timestamp": String(t), ...(id ? { "webhook-id": id[1] } : {}) };
    if (!ctx.fetch) return await httpsPost(url, headers, raw, lookup);
    const res = await ctx.fetch(url, { method: "POST", redirect: "manual", signal: AbortSignal.timeout(TIMEOUT_MS), headers, body: raw });
    return { ok: res.status >= 200 && res.status < 300, status: res.status };
  } catch { return { ok: false, status: 0 }; }
}

function hookFor(ctx, project, owner, mode) {
  const w = project.webhooks && project.webhooks[mode];
  if (!w || !w.url) return null;
  if (mode === "live" && !planOf(owner, ctx.now).webhooks) return null;
  return { url: w.url, secret: unseal(ctx.k.whenc, w.sec) };
}

// Logs the event and sends it. `data` must hold only session, user, mode and attempts_left.
export async function emit(ctx, project, mode, type, data) {
  if (project.demo) return null;
  const env = envOf(project.id, mode), ev = newEvent(type, data, ctx.now);
  await ctx.store.setJSON(`evt/${env}/${dayOf(ctx.now)}/${ev.id}`, ev);
  const owner = project.owner ? await ctx.store.get("owner/" + project.owner, { type: "json" }) : null;
  const hook = hookFor(ctx, project, owner, mode);
  if (hook && !(await switches(ctx)).webhooks) {   // paused: keep it for later, no attempt counted
    await enqueue(ctx.store, { pid: project.id, mode, raw: JSON.stringify(ev), attempt: 0 }, ctx.now + PAUSE_MS, ev.id);
  } else if (hook) {
    const raw = JSON.stringify(ev);
    ctx.defer((async () => {
      const t0 = Date.now(), r = await deliver(ctx, hook.url, hook.secret, raw, t0);
      const next = r.ok || r.status === 410 ? null : ctx.now + retryDelayMs(1);
      await logDelivery(ctx.store, env, ev, 1, r, t0, Date.now() - t0, next, "auto");
      if (next) await enqueue(ctx.store, { pid: project.id, mode, raw, attempt: 1 }, next, ev.id);
    })());
  }
  return ev;
}

async function enqueue(store, item, due, id) {
  await store.setJSON(`whq/${pad(due)}_${id}`, item);
}

// Works through up to `max` due retries. A 60 s lease (compare-and-swap) stops two copies sending the same retry at once.
export async function processQueue(ctx, max = 5) {
  const { store, now } = ctx;
  const { blobs } = await store.list({ prefix: "whq/" });
  const due = blobs.map((b) => b.key).filter((k) => Number(k.slice(4, 19)) <= now).sort().slice(0, max);
  let sent = 0;
  const paused = due.length && !(await switches(ctx)).webhooks;
  for (const key of due) {
    const item = await cas(store, key, (cur) => (!cur || (cur.lease && cur.lease > now) ? { out: null } : { value: { ...cur, lease: now + 60_000 }, out: cur }));
    if (!item) continue;
    if (paused) {                                  // switched off: move it on 10 minutes, same attempt number
      await store.delete(key);
      await enqueue(store, { pid: item.pid, mode: item.mode, raw: item.raw, attempt: item.attempt }, now + PAUSE_MS, JSON.parse(item.raw).id);
      continue;
    }
    const project = await store.get("proj/" + item.pid, { type: "json" });
    const owner = project && project.owner ? await store.get("owner/" + project.owner, { type: "json" }) : null;
    const hook = project ? hookFor(ctx, project, owner, item.mode) : null;
    const t0 = Date.now(), r = hook ? await deliver(ctx, hook.url, hook.secret, item.raw, t0) : { ok: false, status: 0 };
    await store.delete(key);
    const ev = JSON.parse(item.raw), more = hook && !r.ok && r.status !== 410 && item.attempt < RETRY_S.length;
    const next = more ? now + retryDelayMs(item.attempt + 1) : null;
    if (hook) await logDelivery(store, envOf(item.pid, item.mode), ev, item.attempt + 1, r, t0, Date.now() - t0, next, "auto");
    if (r.ok) sent++;
    else if (next) await enqueue(store, { pid: item.pid, mode: item.mode, raw: item.raw, attempt: item.attempt + 1 }, next, ev.id);
  }
  return sent;
}

// Paged lists, newest first. Events live under evt/<env>/<yyyymmdd>/<id>, delivery attempts under dlv/<env>/<yyyymmdd>/<id>;
// both kinds of id start with the time in base 36, so they sort by time.
async function listDays(store, root, { limit = 50, starting_after = null } = {}) {
  const { directories = [] } = await store.list({ prefix: root, directories: true });
  let days = directories.map((d) => d.replace(/\/$/, "").split("/").pop()).filter((d) => /^\d{8}$/.test(d)).sort().reverse();
  if (starting_after) { const cd = dayOf(evtTime(starting_after)); days = days.filter((d) => d <= cd); }
  const ids = [];
  for (const d of days) {
    const { blobs } = await store.list({ prefix: root + d + "/" });
    let day = blobs.map((b) => b.key.split("/").pop()).sort().reverse();
    if (starting_after) day = day.filter((i) => i < starting_after);
    for (const i of day) { ids.push(root + d + "/" + i); if (ids.length > limit) break; }
    if (ids.length > limit) break;
  }
  const page = ids.slice(0, limit);
  const data = (await Promise.all(page.map((k) => store.get(k, { type: "json" })))).filter(Boolean);
  return { data, has_more: ids.length > limit };
}
export const listEvents = (store, env, opts) => listDays(store, `evt/${env}/`, opts);
export const listDeliveries = (store, env, opts) => listDays(store, `dlv/${env}/`, opts);
export const getEvent = (store, env, id) => store.get(`evt/${env}/${dayOf(evtTime(id))}/${id}`, { type: "json" });

// One line per attempt: which event, attempt number, HTTP status (0 = no answer), time taken, and when the next retry is due.
// `how`: "auto" (sent by PinVeil), "test" (the dashboard's test button) or "resend" (sent again by hand). No URL, no body.
export async function logDelivery(store, env, ev, attempt, r, at, ms, nextAt, how) {
  const id = "dlv_" + at.toString(36).padStart(9, "0") + tok(12);
  const row = { id, event: ev.id, type: ev.type, attempt, ok: !!r.ok, status: r.status | 0, at: iso(at), ms: Math.max(0, ms | 0),
    next_retry_at: nextAt ? iso(nextAt) : null, gave_up: !r.ok && !nextAt && how === "auto", how };
  await store.setJSON(`dlv/${env}/${dayOf(at)}/${id}`, row);
  return row;
}

// --- Housekeeping, run now and then from busy requests: retries, expired keys (gc index) and old event days.
export const gcKey = (exp, key) => `gc/${pad(exp)}/${key}`;
export async function sweep(ctx, budget = 50) {
  const { store, now } = ctx;
  const { blobs } = await store.list({ prefix: "gc/" });
  for (const b of blobs) {
    if (budget <= 0) break;
    const exp = Number(b.key.slice(3, 18)), target = b.key.slice(19);
    if (!(exp <= now)) continue;
    await store.delete(target); await store.delete(b.key); budget -= 2;
  }
  const cutoff = dayOf(now - KEEP_DAYS * 86_400_000);
  const envs = [...((await store.list({ prefix: "evt/", directories: true })).directories || []),
    ...((await store.list({ prefix: "dlv/", directories: true })).directories || [])];
  for (const e of envs) {
    if (budget <= 0) break;
    const days = (await store.list({ prefix: e.replace(/\/?$/, "/"), directories: true })).directories || [];
    for (const d of days) {
      if (budget <= 0) break;
      if (!(d.replace(/\/$/, "").split("/").pop() < cutoff)) continue;
      const { blobs: old } = await store.list({ prefix: d.replace(/\/?$/, "/") });
      for (const o of old.slice(0, budget)) { await store.delete(o.key); budget--; }
    }
  }
  return budget;
}
export async function maintain(ctx) {
  await processQueue(ctx);
  await sweep(ctx);
}
