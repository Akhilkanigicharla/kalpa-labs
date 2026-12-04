// A371: production guards shared by the kit delivery functions (rate limits, timeouts + retries, structured logs
// without personal data, error ids, signed download links, private-chat alerts). Runtime-agnostic (Web Crypto, fetch).
// Facts checked 4 Dec 2026: Razorpay retries any non-2xx webhook with exponential backoff for 24 h after the event and
// expects a reply within 5 s (razorpay.com/docs/webhooks/best-practices); Cloudflare `_headers` rules do NOT apply to
// Pages Functions responses, so every function sets its own headers (developers.cloudflare.com/pages/configuration/headers);
// KV free tier = 1,000 writes/day, so rate-limit counters live in memory, never in KV (developers.cloudflare.com/kv/platform/limits).

const enc = new TextEncoder();
export const hex = (b: ArrayBuffer) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
export async function hmacHex(secret: string, msg: string) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", key, enc.encode(msg)));
}
/** Constant-time compare: always walks the longer string, so timing does not leak where (or whether) lengths differ. */
export function sameString(a: string, b: string) {
  const n = Math.max(a.length, b.length);
  let d = a.length ^ b.length;
  for (let i = 0; i < n; i++) d |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return d === 0;
}

// ---------- security headers for function responses (_headers does not reach them) ----------
export const API_HEADERS: Record<string, string> = {
  "Cache-Control": "no-store", "X-Robots-Tag": "noindex", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer", "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
  "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()", "Cross-Origin-Resource-Policy": "same-origin",
};
export const text = (body: string, status: number, extra: Record<string, string> = {}) =>
  new Response(body, { status, headers: { ...API_HEADERS, "Content-Type": "text/plain; charset=utf-8", ...extra } });

// ---------- rate limiting (per isolate, fixed window, bounded memory) ----------
export class RateLimiter {
  private m = new Map<string, { n: number; reset: number }>();
  constructor(private maxKeys = 5000) {}
  /** ok=false → answer 429 with Retry-After = retryAfter seconds. */
  take(key: string, limit: number, windowMs: number, now = Date.now()) {
    let e = this.m.get(key);
    if (!e || now >= e.reset) {
      if (!e && this.m.size >= this.maxKeys) { // memory cap: drop expired keys, then the oldest
        for (const [k, v] of this.m) if (now >= v.reset) this.m.delete(k);
        if (this.m.size >= this.maxKeys) this.m.delete(this.m.keys().next().value as string);
      }
      e = { n: 0, reset: now + windowMs }; this.m.set(key, e);
    }
    e.n++;
    return e.n <= limit ? { ok: true, retryAfter: 0 } : { ok: false, retryAfter: Math.max(1, Math.ceil((e.reset - now) / 1000)) };
  }
  get size() { return this.m.size; }
}
export const limiter = new RateLimiter();
/** Every rule must pass; the first that fails gives the 429 Response (else null). */
export function limited(rules: [key: string, limit: number, windowMs: number][], lim = limiter, now = Date.now()) {
  for (const [k, n, w] of rules) {
    const r = lim.take(k, n, w, now);
    if (!r.ok) return text("Too many requests. Please wait and try again.", 429, { "Retry-After": String(r.retryAfter) });
  }
  return null;
}
export const clientIp = (req: Request) => (req.headers.get("cf-connecting-ip") || "unknown").slice(0, 64);

// ---------- timeouts + retries with exponential backoff and full jitter ----------
export class TimeoutError extends Error { constructor(ms: number) { super(`timed out after ${ms} ms`); this.name = "TimeoutError"; } }
export function withTimeout<T>(p: Promise<T>, ms: number): Promise<T> {
  let t: ReturnType<typeof setTimeout>;
  return Promise.race([p, new Promise<T>((_, rej) => { t = setTimeout(() => rej(new TimeoutError(ms)), ms); })]).finally(() => clearTimeout(t));
}
export interface RetryOpts { tries?: number; timeoutMs?: number; baseMs?: number; maxMs?: number; sleep?: (ms: number) => Promise<void>; random?: () => number }
export const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
/** Backoff before try k (k ≥ 1): random in [0, min(maxMs, baseMs · 2^(k-1))] ("full jitter", AWS architecture blog). */
export const backoff = (k: number, baseMs: number, maxMs: number, random = Math.random) => Math.floor(random() * Math.min(maxMs, baseMs * 2 ** (k - 1)));
export async function retry<T>(fn: () => Promise<T>, o: RetryOpts = {}): Promise<T> {
  const { tries = 2, timeoutMs = 1200, baseMs = 150, maxMs = 1000, sleep: zz = sleep, random = Math.random } = o;
  let last: unknown;
  for (let k = 0; k < tries; k++) {
    if (k) await zz(backoff(k, baseMs, maxMs, random));
    try { return await withTimeout(fn(), timeoutMs); } catch (e) { last = e; }
  }
  throw last;
}

// ---------- structured logs, no personal data, no secrets ----------
export const maskEmail = (e: string) => { const [u, d] = String(e || "").split("@"); return d ? `${u.slice(0, 1)}***@${d}` : e ? "***" : ""; };
export const maskPhone = (p: string) => { const s = String(p || "").replace(/\D/g, ""); return s ? `******${s.slice(-2)}` : ""; };
const DROP = /secret|signature|token|password|body|raw|authorization|cookie/i;
export function clean(fields: Record<string, unknown>): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(fields)) {
    if (DROP.test(k)) continue;
    if (/email/i.test(k)) out[k] = maskEmail(String(v ?? ""));
    else if (/phone|contact|mobile/i.test(k)) out[k] = maskPhone(String(v ?? ""));
    else if (typeof v === "string") out[k] = v.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, (m) => maskEmail(m)).replace(/\+?\d[\d -]{8,}\d/g, (m) => maskPhone(m)).slice(0, 300);
    else out[k] = v;
  }
  return out;
}
export type Logger = (level: "info" | "warn" | "error", event: string, fields?: Record<string, unknown>) => void;
export const log: Logger = (level, event, fields = {}) =>
  console[level === "info" ? "log" : level](JSON.stringify({ ts: new Date().toISOString(), level, event, ...clean(fields) }));
export const errorId = () => { const b = new Uint8Array(6); crypto.getRandomValues(b); return hex(b.buffer); };

// ---------- time-limited signed download links ----------
export const LINK_TTL_S = 15 * 60;
async function linkKey(env: { DOWNLOAD_LINK_SECRET?: string; RAZORPAY_WEBHOOK_SECRET?: string }) {
  const s = env.DOWNLOAD_LINK_SECRET || env.RAZORPAY_WEBHOOK_SECRET || "";
  if (s.length < 8) return "";
  return env.DOWNLOAD_LINK_SECRET ? s : hmacHex(s, "kalpa-download-links-v1"); // domain-separated from the webhook key
}
export async function signLink(path: string, id: string, env: { DOWNLOAD_LINK_SECRET?: string; RAZORPAY_WEBHOOK_SECRET?: string }, now = Date.now()) {
  const key = await linkKey(env); if (!key) return null;
  const exp = Math.floor(now / 1000) + LINK_TTL_S;
  return `${path}?p=${encodeURIComponent(id)}&exp=${exp}&sig=${await hmacHex(key, `${path}|${id}|${exp}`)}`;
}
/** "ok" | "expired" | "bad" for a link made by signLink. */
export async function checkLink(path: string, id: string, exp: string, sig: string, env: { DOWNLOAD_LINK_SECRET?: string; RAZORPAY_WEBHOOK_SECRET?: string }, now = Date.now()) {
  const key = await linkKey(env);
  if (!key || !/^\d{9,11}$/.test(exp) || !/^[0-9a-f]{64}$/.test(sig)) return "bad";
  if (!sameString(await hmacHex(key, `${path}|${id}|${exp}`), sig)) return "bad";
  const t = Number(exp), s = Math.floor(now / 1000);
  if (t < s) return "expired";
  if (t - s > LINK_TTL_S + 60) return "bad"; // never honour a link that claims a longer life than we issue
  return "ok";
}

// ---------- alerts to Akhil's PRIVATE Telegram chat only (dead-letter path) ----------
export interface AlertEnv { ALERT_BOT_TOKEN?: string; ALERT_CHAT_ID?: string }
export async function alertAkhil(env: AlertEnv, msg: string, fetchFn: typeof fetch = fetch, o: RetryOpts = {}) {
  const chat = env.ALERT_CHAT_ID || "";
  if (!env.ALERT_BOT_TOKEN || !/^\d{3,20}$/.test(chat)) return "skipped"; // ids starting with "-" are groups/channels: refused
  const body = JSON.stringify({ chat_id: chat, text: String(clean({ m: msg }).m).slice(0, 1000), disable_web_page_preview: true });
  try {
    await retry(async () => {
      const r = await fetchFn(`https://api.telegram.org/bot${env.ALERT_BOT_TOKEN}/sendMessage`,
        { method: "POST", body, headers: { "Content-Type": "application/json" }, signal: AbortSignal.timeout(o.timeoutMs ?? 3000) });
      if (r.status >= 500 || r.status === 429) throw new Error(`telegram ${r.status}`);
      return r.status;
    }, { tries: 3, timeoutMs: 3000, baseMs: 300, maxMs: 2000, ...o });
    return "sent";
  } catch { return "failed"; }
}
