// brain-watch (A600, 23 Dec 2026): the company brain's second home on Cloudflare's free Workers plan.
// Akhil, 23 Dec 2026: "what are the other ways we can provide free compute to company so that company can run under brain".
// It does three small jobs, all inside the free plan (100k requests/day, 10 ms CPU each, waiting on D1/fetch is not CPU):
//  1. takes a heartbeat from the brain's box every 5 min (POST /beat, Bearer BEAT_KEY), with a copy of its state file;
//  2. every 15 min, if no box has beaten for QUIET_MIN minutes, tells Akhil once on Telegram, and once when it is back;
//  3. gives the latest state copy back (GET /state) so a new box (the Ampere A1, when Oracle has room) starts where the old one stopped;
//  4. answers as the brain's last model (POST /v1/chat/completions, OpenAI shape) from Workers AI through the account's own
//     AI binding (10,000 free neurons a day), so the box needs no Cloudflare token. Akhil, 23 Dec 2026: "setup zerogpu or use
//     telegram serverless bots or any chinese or opensource compute ... which best for us". ZeroGPU needs HF PRO; this is free.
// It never posts publicly, never touches GitHub, never holds a model key (the AI binding is the account's own). Pure functions here; worker.js only wires them.

export const MAX_STATE = 256 * 1024;   // bytes of state.json kept per host
export const KEEP_BEATS = 2016;        // about 7 days at one beat every 5 min

const HOST_RE = /^[A-Za-z0-9._-]{1,64}$/;

export function authorized(req, key) {
  if (!key || key.length < 24) return false;          // no key set = nothing is accepted
  const h = req.headers.get("authorization") || "";
  const got = h.startsWith("Bearer ") ? h.slice(7) : "";
  if (got.length !== key.length) return false;
  let diff = 0;                                         // constant-time compare
  for (let i = 0; i < key.length; i++) diff |= got.charCodeAt(i) ^ key.charCodeAt(i);
  return diff === 0;
}

function num(v, lo, hi) {
  const n = Number(v);
  return Number.isFinite(n) && n >= lo && n <= hi ? n : null;
}

// Beat metadata comes in headers so the state body (up to 256 KB) is stored as text without being parsed (CPU limit).
export function parseBeat(headers, body, now) {
  const host = headers.get("x-brain-host") || "";
  if (!HOST_RE.test(host)) return { error: "bad host" };
  if (body.length > MAX_STATE) return { error: "state too big" };
  const service = (headers.get("x-brain-service") || "").slice(0, 16).replace(/[^a-z-]/g, "");
  return {
    ts: Math.floor(now / 1000), host, service,
    mem: num(headers.get("x-brain-mem-free-mb"), 0, 1e6),
    load: num(headers.get("x-brain-load1"), 0, 1e4),
    age: num(headers.get("x-brain-state-age-s"), 0, 1e9),
    body,
  };
}

export function istTime(sec) {
  const d = new Date((sec + 19800) * 1000);            // IST = UTC+05:30
  const p = (n) => String(n).padStart(2, "0");
  return `${p(d.getUTCDate())}/${p(d.getUTCMonth() + 1)} ${p(d.getUTCHours())}:${p(d.getUTCMinutes())} IST`;
}

// Decide what the 15-minute check says. active = newest beat whose brain service read "active" (any box), any = newest beat of
// any box, alerted = "1" while an alert stands. Watching "active" beats (not just any beat) means an old box that still beats
// after the brain moved to a new one (the A1) never hides a brain that is down, and never raises a false alarm either.
export function decide(active, any, alerted, nowSec, quietMin) {
  const fresh = (b) => b && nowSec - b.ts <= quietMin * 60;
  const ok = fresh(active);
  if (!ok && alerted !== "1") {
    const why = fresh(any) ? `is not running: box ${any.host} is up but the brain service reads "${any.service || "unknown"}"`
      : active ? `has been quiet since ${istTime(active.ts)} (box ${active.host})`
      : any ? `has been quiet since ${istTime(any.ts)} (box ${any.host})` : "has never checked in here";
    return { alert: true, text: `Company brain ${why}. Its jobs (healing failed runs, the 9:40 plan, your taps) wait until it is back. ` +
      `To check: GitHub, Actions, "brain", Run workflow with status.`, set: "1" };
  }
  if (ok && alerted === "1") return { alert: true, text: `Company brain is back (box ${active.host}, ${istTime(active.ts)}).`, set: "0" };
  return { alert: false };
}

export const AI_MODELS = ["@cf/zai-org/glm-4.7-flash", "@cf/google/gemma-4-26b-a4b-it"];
const MAX_CHAT = 64 * 1024;
const MIN_TOKENS = 512;

// A short description of a reply's shape (keys only, never its text), for the error line.
function shapeOf(r) {
  if (!r || typeof r !== "object") return typeof r;
  const c = r.choices && r.choices[0];
  return Object.keys(r).slice(0, 6).join(",") + (c ? ` | finish ${c.finish_reason}` : "");
}

// Pull the answer text out of whichever shape the model returns ({response}, OpenAI choices, or Responses output).
export function answerText(r) {
  if (!r) return "";
  if (typeof r.response === "string") return r.response;
  const c = r.choices && r.choices[0] && r.choices[0].message;
  if (c && typeof c.content === "string") return c.content;
  if (typeof r.output_text === "string") return r.output_text;
  return "";
}

export async function chat(env, body) {
  if (!env.AI) return { status: 503, error: "no AI binding" };
  let req;
  try { req = JSON.parse(body); } catch { return { status: 400, error: "bad json" }; }
  const msgs = Array.isArray(req.messages) ? req.messages.filter((m) => m && typeof m.content === "string" &&
    ["system", "user", "assistant"].includes(m.role)).map((m) => ({ role: m.role, content: m.content })) : [];
  if (!msgs.length) return { status: 400, error: "no messages" };
  // GLM-4.7-Flash and Gemma 4 think before they answer, and the thinking counts toward max_tokens (Cloudflare's model
  // pages, read 23 Dec 2026), so a small cap leaves the answer empty: never ask for fewer than MIN_TOKENS.
  const max_tokens = Math.min(Math.max(Number(req.max_tokens) || 1024, MIN_TOKENS), 2048);
  const temperature = Math.min(Math.max(Number(req.temperature ?? 0.2), 0), 1);
  const why = [];
  for (const model of AI_MODELS) {
    try {
      const out = await env.AI.run(model, { messages: msgs, max_tokens, temperature });
      const text = answerText(out).replace(/<think>[\s\S]*?<\/think>/g, "").trim();
      if (text) return { status: 200, json: { id: "bw-" + Date.now(), object: "chat.completion", model,
        choices: [{ index: 0, message: { role: "assistant", content: text }, finish_reason: "stop" }] } };
      why.push(`${model}: empty answer (${shapeOf(out)})`);
    } catch (e) { why.push(`${model}: ${String((e && e.message) || e).slice(0, 160)}`); }   // next model
  }
  return { status: 503, error: "no Workers AI model answered: " + why.join("; ") };
}

export async function sendTelegram(env, text, fetchFn = fetch) {
  const chat = String(env.CEO_CHAT_ID || "");
  if (!env.TELEGRAM_BOT_TOKEN || !/^\d{3,15}$/.test(chat)) return false;   // private chat ids only, never a channel or group
  const r = await fetchFn(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ chat_id: chat, text, disable_web_page_preview: true }),
  });
  return r.ok;
}

// 25 Dec 2026, Akhil: "use all the resources": one count of every free AI call the company makes, so no caller spends a
// provider's day another one needs, and a "used up for today" refusal closes that model for everyone until its reset.
const USAGE_KEY_RE = /^[A-Z][A-Z0-9_]{2,40}$/, MODEL_RE = /^[\w@./:+-]{1,90}$/, WHO_RE = /^[\w.-]{1,40}$/, DAY_RE = /^\d{4}-\d{2}-\d{2}$/;
export const KEEP_USAGE_DAYS = 14;

export function parseUsage(body, now) {
  let u;
  try { u = JSON.parse(body); } catch { return { error: "not json" }; }
  if (!u || typeof u !== "object") return { error: "not an object" };
  if (!USAGE_KEY_RE.test(u.key || "") || !MODEL_RE.test(u.model || "") || !WHO_RE.test(u.who || "") || !DAY_RE.test(u.day || ""))
    return { error: "key, model, who and day are needed" };
  const n = (v, hi) => Math.max(0, Math.min(hi, Math.floor(Number(v) || 0)));
  const until = Number(u.closed_until) || 0;
  const nowSec = Math.floor(now / 1000);
  return { day: u.day, key: u.key, model: u.model, who: u.who, calls: n(u.calls, 1000), tok_in: n(u.tok_in, 1e7),
           tok_out: n(u.tok_out, 1e7), refused: n(u.refused, 1000),
           closed_until: until > nowSec && until < nowSec + 2 * 86400 ? Math.floor(until) : null };
}

// A GitHub Actions run of our own repository may add to the AI count with its own short-lived OIDC token, so no key is
// copied into GitHub (only workflows with "permissions: id-token: write" can ask GitHub for one).
export const OIDC_ISS = "https://token.actions.githubusercontent.com", OIDC_AUD = "kalpa-brain-watch";
let jwksCache = { at: 0, keys: [] };
const b64u = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0));

export async function githubRun(req, env, now, fetchJwks = async () => (await fetch(OIDC_ISS + "/.well-known/jwks")).json()) {
  const h = req.headers.get("authorization") || "";
  const parts = h.startsWith("Bearer ") ? h.slice(7).split(".") : [];
  if (parts.length !== 3 || !env.GITHUB_REPO) return null;
  try {
    const head = JSON.parse(new TextDecoder().decode(b64u(parts[0]))), claims = JSON.parse(new TextDecoder().decode(b64u(parts[1])));
    if (head.alg !== "RS256" || claims.iss !== OIDC_ISS || claims.aud !== OIDC_AUD || claims.repository !== env.GITHUB_REPO) return null;
    const sec = Math.floor(now / 1000);
    if (!(claims.exp > sec && claims.nbf <= sec + 60) || claims.event_name === "pull_request" || claims.event_name === "pull_request_target") return null;
    if (now - jwksCache.at > 3600000 || !jwksCache.keys.some((k) => k.kid === head.kid)) jwksCache = { at: now, keys: (await fetchJwks()).keys || [] };
    const jwk = jwksCache.keys.find((k) => k.kid === head.kid);
    if (!jwk) return null;
    const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, b64u(parts[2]), new TextEncoder().encode(parts[0] + "." + parts[1]));
    return ok ? claims : null;
  } catch { return null; }
}

export async function handleFetch(req, env, now = Date.now(), fetchJwks) {
  const url = new URL(req.url);
  const db = env.DB;
  if (url.pathname === "/health" && req.method === "GET") return new Response("ok");
  const keyOk = authorized(req, env.BEAT_KEY);
  if (!keyOk && !(url.pathname === "/usage" && await githubRun(req, env, now, fetchJwks))) return new Response("not found", { status: 404 });
  if (url.pathname === "/beat" && req.method === "POST") {
    const b = parseBeat(req.headers, await req.text(), now);
    if (b.error) return new Response(b.error, { status: 400 });
    const stmts = [db.prepare("INSERT INTO beats (ts, host, service, mem_free_mb, load1, state_age_s) VALUES (?, ?, ?, ?, ?, ?)")
      .bind(b.ts, b.host, b.service, b.mem, b.load, b.age)];
    if (b.body) stmts.push(db.prepare("INSERT INTO state_backup (host, ts, bytes, body) VALUES (?, ?, ?, ?) " +
      "ON CONFLICT(host) DO UPDATE SET ts = excluded.ts, bytes = excluded.bytes, body = excluded.body")
      .bind(b.host, b.ts, b.body.length, b.body));
    await db.batch(stmts);
    return new Response(null, { status: 204 });
  }
  const doc = url.pathname.match(/^\/private\/([a-z0-9-]{1,40})$/);
  if (doc && req.method === "GET") {  // BEAT_KEY only (a GitHub run's token opens /usage and nothing else)
    const row = await db.prepare("SELECT ts, body FROM private_doc WHERE name = ?").bind(doc[1]).first();
    return row ? new Response(row.body, { headers: { "content-type": "application/json", "x-doc-ts": String(row.ts) } })
      : new Response("not found", { status: 404 });
  }
  if (url.pathname === "/state" && req.method === "GET") {
    const host = url.searchParams.get("host");
    const row = host && HOST_RE.test(host)
      ? await db.prepare("SELECT host, ts, body FROM state_backup WHERE host = ?").bind(host).first()
      : await db.prepare("SELECT host, ts, body FROM state_backup ORDER BY ts DESC LIMIT 1").first();
    if (!row) return new Response("no state yet", { status: 404 });
    return new Response(row.body, { headers: { "content-type": "application/json", "x-brain-host": row.host, "x-brain-ts": String(row.ts) } });
  }
  if (url.pathname === "/v1/chat/completions" && req.method === "POST") {
    const body = await req.text();
    if (body.length > MAX_CHAT) return new Response("too big", { status: 413 });
    const r = await chat(env, body);
    return r.json ? Response.json(r.json) : Response.json({ error: { message: r.error } }, { status: r.status });
  }
  if (url.pathname === "/usage" && req.method === "POST") {
    const body = await req.text();
    if (body.length > 2048) return new Response("too big", { status: 413 });
    const u = parseUsage(body, now);
    if (u.error) return new Response(u.error, { status: 400 });
    await db.prepare("INSERT INTO ai_usage (day, key, model, who, calls, tok_in, tok_out, refused, closed_until) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) " +
      "ON CONFLICT(day, key, model, who) DO UPDATE SET calls = calls + excluded.calls, tok_in = tok_in + excluded.tok_in, " +
      "tok_out = tok_out + excluded.tok_out, refused = refused + excluded.refused, " +
      "closed_until = MAX(COALESCE(closed_until, 0), COALESCE(excluded.closed_until, 0))")
      .bind(u.day, u.key, u.model, u.who, u.calls, u.tok_in, u.tok_out, u.refused, u.closed_until).run();
    return new Response(null, { status: 204 });
  }
  if (url.pathname === "/usage" && req.method === "GET") {
    const days = url.searchParams.getAll("day").filter((d) => DAY_RE.test(d)).slice(0, 3);
    if (!days.length) return new Response("day=YYYY-MM-DD is needed", { status: 400 });
    const { results } = await db.prepare(`SELECT day, key, model, who, calls, tok_in, tok_out, refused, closed_until FROM ai_usage WHERE day IN (${days.map(() => "?").join(", ")})`)
      .bind(...days).all();
    return Response.json({ now: Math.floor(now / 1000), rows: results });
  }
  if (url.pathname === "/status" && req.method === "GET") {
    const { results } = await db.prepare("SELECT host, MAX(ts) AS ts, service, mem_free_mb, load1, state_age_s FROM beats GROUP BY host ORDER BY ts DESC").all();
    return Response.json({ now: Math.floor(now / 1000), hosts: results });
  }
  return new Response("not found", { status: 404 });
}

export async function runCheck(env, now = Date.now(), fetchFn = fetch) {
  const db = env.DB, nowSec = Math.floor(now / 1000);
  const quietMin = Number(env.QUIET_MIN || 45);
  const old = new Date(now - KEEP_USAGE_DAYS * 86400000).toISOString().slice(0, 10);
  await db.prepare("DELETE FROM ai_usage WHERE day < ?").bind(old).run();  // the shared AI count keeps two weeks
  const last = await db.prepare("SELECT ts, host, service FROM beats ORDER BY ts DESC LIMIT 1").first();
  const active = await db.prepare("SELECT ts, host, service FROM beats WHERE service = 'active' ORDER BY ts DESC LIMIT 1").first();
  const meta = await db.prepare("SELECT v FROM watch_meta WHERE k = 'alerted'").first();
  // nothing has ever beaten: stay silent (the box side is not installed yet), so a fresh deploy never wakes Akhil
  if (!last) return { alert: false, reason: "no beats yet" };
  const d = decide(active, last, meta ? meta.v : "0", nowSec, quietMin);
  if (d.alert && env.ENABLED === "1") {
    const sent = await sendTelegram(env, d.text, fetchFn);
    if (sent) await db.prepare("INSERT INTO watch_meta (k, v) VALUES ('alerted', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v").bind(d.set).run();
  }
  await db.prepare("DELETE FROM beats WHERE ts < (SELECT ts FROM beats ORDER BY ts DESC LIMIT 1 OFFSET ?)").bind(KEEP_BEATS - 1).run();
  return d;
}
