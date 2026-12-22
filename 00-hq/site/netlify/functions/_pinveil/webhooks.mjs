// PinVeil v2 events and webhooks. Every event is logged per project and key mode (30 days) and, where a webhook is set,
// POSTed signed: header "PinVeil-Signature: t=<unix>,v1=<hex HMAC-SHA256(whsec, t + "." + raw body)>". Delivery is tried
// once right away (3 s timeout, after the reply where the platform allows), then up to 3 retries (1 min, 10 min, 1 h)
// from a queue in Blobs that busy function copies work through now and then. At-least-once: receivers dedupe on `id`.
// Events never carry PINs, taps or layouts.
import { createHmac, timingSafeEqual } from "node:crypto";
import { lookup as dnsLookup } from "node:dns/promises";
import { isIP } from "node:net";
import { cas, iso, tok } from "./common.mjs";
import { envOf, unseal } from "./projects.mjs";
import { planOf } from "./usage.mjs";

export const TYPES = new Set(["pin.verified", "pin.failed", "pin.locked", "pairing.rejected", "account.unlocked"]);
export const RETRY_S = [60, 600, 3600];
export const TOLERANCE_S = 300, TIMEOUT_MS = 3000, KEEP_DAYS = 30;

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

// --- SSRF guard: webhooks may only reach public internet addresses over https.
function privateIp(ip) {
  if (isIP(ip) === 4) {
    const [a, b] = ip.split(".").map(Number);
    return a === 0 || a === 10 || a === 127 || (a === 100 && b >= 64 && b <= 127) || (a === 169 && b === 254) ||
      (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168) || (a === 192 && b === 0) || (a === 198 && (b === 18 || b === 19)) || a >= 224;
  }
  const x = ip.toLowerCase();
  if (x.startsWith("::ffff:")) return privateIp(x.slice(7));
  return x === "::" || x === "::1" || /^f[cd]/.test(x) || /^fe[89ab]/.test(x) || x.startsWith("ff");
}
export function validWebhookUrl(s) {
  if (typeof s !== "string" || s.length > 500) return false;
  let u; try { u = new URL(s); } catch { return false; }
  if (u.protocol !== "https:" || u.username || u.password || u.hash) return false;
  const h = u.hostname.replace(/^\[|\]$/g, "");
  if (isIP(h)) return !privateIp(h);
  return h.includes(".") && !/(^|\.)(localhost|local|internal|localdomain|home|lan|test|invalid)$/i.test(h);
}
async function publicHost(host, lookup) {
  const h = host.replace(/^\[|\]$/g, "");
  if (isIP(h)) return !privateIp(h);
  const addrs = await lookup(h, { all: true });
  return addrs.length > 0 && addrs.every((a) => !privateIp(a.address));
}

// One signed POST. Never follows redirects (a redirect could point inside a network). Returns {ok, status}.
export async function deliver(ctx, url, secret, raw, now) {
  try {
    if (!validWebhookUrl(url) || !(await publicHost(new URL(url).hostname, ctx.lookup || dnsLookup))) return { ok: false, status: 0 };
    const res = await (ctx.fetch || fetch)(url, { method: "POST", redirect: "manual", signal: AbortSignal.timeout(TIMEOUT_MS),
      headers: { "content-type": "application/json", "user-agent": "PinVeil-Webhooks/1", "pinveil-signature": sign(secret, Math.floor(now / 1000), raw) },
      body: raw });
    return { ok: res.status >= 200 && res.status < 300, status: res.status };
  } catch { return { ok: false, status: 0 }; }
}

function hookFor(ctx, project, owner, mode) {
  const w = project.webhooks && project.webhooks[mode];
  if (!w || !w.url) return null;
  if (mode === "live" && !planOf(owner).webhooks) return null;
  return { url: w.url, secret: unseal(ctx.k.whenc, w.sec) };
}

// Logs the event and sends it. `data` must hold only session, user, mode and attempts_left.
export async function emit(ctx, project, mode, type, data) {
  if (project.demo) return null;
  const env = envOf(project.id, mode), ev = newEvent(type, data, ctx.now);
  await ctx.store.setJSON(`evt/${env}/${dayOf(ctx.now)}/${ev.id}`, ev);
  const owner = project.owner ? await ctx.store.get("owner/" + project.owner, { type: "json" }) : null;
  const hook = hookFor(ctx, project, owner, mode);
  if (hook) {
    const raw = JSON.stringify(ev);
    ctx.defer((async () => {
      const r = await deliver(ctx, hook.url, hook.secret, raw, Date.now());
      if (!r.ok) await enqueue(ctx.store, { pid: project.id, mode, raw, attempt: 1 }, ctx.now + RETRY_S[0] * 1000, ev.id);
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
  for (const key of due) {
    const item = await cas(store, key, (cur) => (!cur || (cur.lease && cur.lease > now) ? { out: null } : { value: { ...cur, lease: now + 60_000 }, out: cur }));
    if (!item) continue;
    const project = await store.get("proj/" + item.pid, { type: "json" });
    const owner = project && project.owner ? await store.get("owner/" + project.owner, { type: "json" }) : null;
    const hook = project ? hookFor(ctx, project, owner, item.mode) : null;
    const r = hook ? await deliver(ctx, hook.url, hook.secret, item.raw, Date.now()) : { ok: false };
    await store.delete(key);
    if (r.ok) sent++;
    else if (hook && item.attempt <= RETRY_S.length - 1)
      await enqueue(store, { pid: item.pid, mode: item.mode, raw: item.raw, attempt: item.attempt + 1 }, now + RETRY_S[item.attempt] * 1000, JSON.parse(item.raw).id);
  }
  return sent;
}

// Paged list, newest first. Events live under evt/<env>/<yyyymmdd>/<id>; ids sort by time.
export async function listEvents(store, env, { limit = 50, starting_after = null } = {}) {
  const { directories = [] } = await store.list({ prefix: `evt/${env}/`, directories: true });
  let days = directories.map((d) => d.replace(/\/$/, "").split("/").pop()).filter((d) => /^\d{8}$/.test(d)).sort().reverse();
  if (starting_after) { const cd = dayOf(evtTime(starting_after)); days = days.filter((d) => d <= cd); }
  const ids = [];
  for (const d of days) {
    const { blobs } = await store.list({ prefix: `evt/${env}/${d}/` });
    let day = blobs.map((b) => b.key.split("/").pop()).sort().reverse();
    if (starting_after) day = day.filter((i) => i < starting_after);
    for (const i of day) { ids.push(`evt/${env}/${d}/${i}`); if (ids.length > limit) break; }
    if (ids.length > limit) break;
  }
  const page = ids.slice(0, limit);
  const data = (await Promise.all(page.map((k) => store.get(k, { type: "json" })))).filter(Boolean);
  return { data, has_more: ids.length > limit };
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
  const envs = (await store.list({ prefix: "evt/", directories: true })).directories || [];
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
