// A136: agent ↔ client activity feed. A salon's agents report what they did and ask before acting; the owner sees it
// in the owner app and taps OK or No. Nothing an agent asks about may happen until the owner's OK is stored here.
//
// Agents   Authorization: Agent <kla_ + 40 hex>   (one key per agent per salon; Kalpa admin issues it, we keep only SHA-256)
//   POST { action: "log",    title, body?, ref? }          → a "did" row (info only)
//   POST { action: "ask",    title, body?, ref }           → a "pending" row + a push to the owner's phones (same ref again = same row)
//   POST { action: "status", refs: [ref…] }                → { statuses: { ref: "pending"|"approved"|"rejected"|"posted"|"failed" } }
//   POST { action: "done",   ref, ok, result? }            → approved → posted / failed; anything else → 409 (never posts unapproved)
// Owner    Authorization: Bearer <dashboard key>  (same key as the dashboard + inbox)
//   GET  ?before=<created_at>                              → { items: [...newest 30], pending, more }
//   POST { action: "decide", id, ok: true|false }          → pending → approved / rejected, once; 409 if already decided
// Kalpa admin  Authorization: Bearer <BILLING_ADMIN_KEY or admin login>
//   POST { action: "agent_key", client_id, agent }         → { key } shown once; max 10 live keys per salon
//   POST { action: "revoke_key", client_id, agent }        → every live key of that agent stops working
const crypto = require("crypto");
const L = require("./_lib.js");
const A = require("./admin.js");
const P = require("./push.js");

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const AGENT = /^[a-z][a-z0-9_-]{1,30}$/;
const REF = /^[A-Za-z0-9_.:-]{1,80}$/;
const AGENT_KEY = /^Agent\s+(kla_[0-9a-f]{40})$/;
const PAGE = 30, MAX_KEYS = 10;
const WORDS = { ask: { te: "మీ OK కావాలి", en: "Needs your OK" } };
const send = (status, body) => { const r = L.json(status, body, false); r.headers["Cache-Control"] = "no-store"; return r; };
const ipOf = (e) => (e.headers && (e.headers["x-nf-client-connection-ip"] || String(e.headers["x-forwarded-for"] || "").split(",")[0].trim())) || "unknown";
// Plain one-line text: control characters out, spaces squeezed, cut to n. Returns "" for non-strings.
const clean = (v, n) => (typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+/g, " ").replace(/\s+/g, " ").trim().slice(0, n) : "");
const cleanBody = (v) => (typeof v === "string" ? v.replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000b-\u001f\u007f\u202a-\u202e\u2066-\u2069]+/g, " ").replace(/\n{3,}/g, "\n\n").trim().slice(0, 1000) : "");
const newKey = () => "kla_" + crypto.randomBytes(20).toString("hex");
const view = (r) => ({ id: r.id, agent: r.agent, kind: r.kind, ref: r.ref || null, title: r.title, body: r.body || "", status: r.status,
  result: r.result || "", created_at: r.created_at, decided_at: r.decided_at || null, done_at: r.done_at || null });

async function agentOf(header) {
  const plain = (String(header).match(AGENT_KEY) || [])[1];
  if (!plain) return null;
  const [row] = (await L.db(`agent_keys?key_hash=eq.${L.keyHash(plain)}&revoked_at=is.null&select=client_id,agent&limit=1`)) || [];
  if (!row) return null;
  const [c] = (await L.db(`clients?id=eq.${row.client_id}&active=eq.true&select=id&limit=1`)) || [];
  return c ? row : null; // a paused salon's agents are paused too
}

async function forAgent(ag, input) {
  if (!(await L.rateHit(`act:agent:${ag.client_id}:${ag.agent}`, 3600, 300))) return send(429, { error: "slow down" });
  const base = `client_activity?client_id=eq.${ag.client_id}&agent=eq.${ag.agent}`;
  if (input.action === "log" || input.action === "ask") {
    const title = clean(input.title, 140), body = cleanBody(input.body);
    const ref = input.ref == null ? null : String(input.ref);
    if (!title) return send(400, { error: "title needed" });
    if (ref !== null && !REF.test(ref)) return send(400, { error: "bad ref" });
    if (input.action === "ask" && !ref) return send(400, { error: "ref needed" }); // the agent asks about ONE thing it can later check
    if (ref) {
      const [old] = (await L.db(`${base}&ref=eq.${L.enc(ref)}&select=*&limit=1`)) || [];
      if (old) return send(200, { ok: true, id: old.id, status: old.status, again: true }); // retries never make a second card or re-open a decision
    }
    const ask = input.action === "ask";
    const [row] = (await L.db("client_activity", { method: "POST", body: { client_id: ag.client_id, agent: ag.agent, kind: ask ? "ask" : "did", ref,
      title, body: body || null, status: ask ? "pending" : "info", created_at: new Date().toISOString() } })) || [];
    if (ask) await P.pushClient(ag.client_id, (lang) => ({ title: WORDS.ask[lang], body: title, url: "/dashboard.html#activity", tag: "ask:" + ref }));
    return send(200, { ok: true, id: row && row.id, status: ask ? "pending" : "info" });
  }
  if (input.action === "status") {
    const refs = Array.isArray(input.refs) ? input.refs.map(String) : [];
    if (!refs.length || refs.length > 100 || !refs.every((r) => REF.test(r))) return send(400, { error: "refs: 1-100 refs" });
    const rows = (await L.db(`${base}&ref=in.(${refs.map(L.enc).join(",")})&select=ref,status&limit=100`)) || [];
    return send(200, { statuses: Object.fromEntries(rows.map((r) => [r.ref, r.status])) });
  }
  if (input.action === "done") {
    const ref = String(input.ref || "");
    if (!REF.test(ref) || typeof input.ok !== "boolean") return send(400, { error: "ref and ok needed" });
    const rows = (await L.db(`${base}&ref=eq.${L.enc(ref)}&status=eq.approved`, { method: "PATCH",
      body: { status: input.ok ? "posted" : "failed", result: clean(input.result, 300) || null, done_at: new Date().toISOString() } })) || [];
    if (!rows.length) return send(409, { error: "not approved by the owner" });
    return send(200, { ok: true, status: rows[0].status });
  }
  return send(400, { error: "bad action" });
}

async function forOwner(clientId, event, input) {
  if (input.action === "agent_key" || input.action === "revoke_key") return send(403, { error: "Kalpa admin only" });
  if (event.httpMethod === "GET") {
    const before = (event.queryStringParameters || {}).before || "";
    if (before && !/^\d{4}-\d\d-\d\dT[\d:.]+(Z|[+-]\d\d:\d\d)$/.test(before)) return send(400, { error: "bad before" });
    const rows = (await L.db(`client_activity?client_id=eq.${clientId}${before ? "&created_at=lt." + L.enc(before) : ""}&select=*&order=created_at.desc&limit=${PAGE + 1}`)) || [];
    const pend = (await L.db(`client_activity?client_id=eq.${clientId}&status=eq.pending&select=id&limit=100`)) || [];
    return send(200, { items: rows.slice(0, PAGE).map(view), pending: pend.length, more: rows.length > PAGE });
  }
  if (input.action === "decide") {
    const id = String(input.id == null ? "" : input.id);
    if (!/^\d{1,18}$/.test(id) || typeof input.ok !== "boolean") return send(400, { error: "id and ok needed" });
    const rows = (await L.db(`client_activity?id=eq.${id}&client_id=eq.${clientId}&status=eq.pending`, { method: "PATCH",
      body: { status: input.ok ? "approved" : "rejected", decided_at: new Date().toISOString(), decided_by: "owner" } })) || [];
    if (!rows.length) return send(409, { error: "already decided" });
    await L.db("audit_log", { method: "POST", prefer: "return=minimal", body: { client_id: clientId, action: input.ok ? "activity_ok" : "activity_no", detail: { id: rows[0].id, agent: rows[0].agent, ref: rows[0].ref } } });
    return send(200, { ok: true, item: view(rows[0]) });
  }
  return send(400, { error: "bad action" });
}

async function forAdmin(who, input) {
  const cid = String(input.client_id || ""), agent = String(input.agent || "");
  if (!UUID.test(cid)) return send(400, { error: "bad client_id" });
  if (!AGENT.test(agent)) return send(400, { error: "bad agent" });
  const [c] = (await L.db(`clients?id=eq.${L.enc(cid)}&select=id&limit=1`)) || [];
  if (!c) return send(404, { error: "no such client" });
  if (input.action === "agent_key") {
    const live = (await L.db(`agent_keys?client_id=eq.${c.id}&revoked_at=is.null&select=key_hash&limit=${MAX_KEYS + 1}`)) || [];
    if (live.length >= MAX_KEYS) return send(409, { error: "10 live keys already; revoke one first" });
    const key = newKey();
    await L.db("agent_keys", { method: "POST", prefer: "return=minimal", body: { key_hash: L.keyHash(key), client_id: c.id, agent, created_at: new Date().toISOString() } });
    await L.db("audit_log", { method: "POST", prefer: "return=minimal", body: { client_id: c.id, action: "agent_key_new", detail: { agent, by: who.by } } });
    return send(200, { key, agent, note: "Shown once. Put it in that agent's secret store; we keep only its hash." });
  }
  if (input.action === "revoke_key") {
    await L.db(`agent_keys?client_id=eq.${c.id}&agent=eq.${agent}&revoked_at=is.null`, { method: "PATCH", prefer: "return=minimal", body: { revoked_at: new Date().toISOString() } });
    await L.db("audit_log", { method: "POST", prefer: "return=minimal", body: { client_id: c.id, action: "agent_key_revoke", detail: { agent, by: who.by } } });
    return send(200, { ok: true });
  }
  return send(400, { error: "bad action" });
}

exports.handler = async (event) => {
  const method = event.httpMethod || "GET";
  if (method !== "GET" && method !== "POST") return send(405, { error: "method" });
  if (!(await L.rateHit(`act:ip:${ipOf(event)}`, 600, 120))) return send(429, { error: "slow down" });
  const auth = (event.headers && (event.headers.authorization || event.headers.Authorization)) || "";
  let input = {};
  if (method === "POST") {
    if (String(event.body || "").length > 4000) return send(413, { error: "too big" });
    try { input = JSON.parse(event.body || "{}"); } catch (e) { return send(400, { error: "bad json" }); }
    if (!input || typeof input !== "object" || Array.isArray(input)) return send(400, { error: "bad json" });
  }
  try {
    if (/^Agent\s/.test(auth)) {
      const ag = method === "POST" && (await agentOf(auth));
      return ag ? await forAgent(ag, input) : send(401, { error: "invalid agent key" });
    }
    const dash = (auth.match(/^Bearer\s+([a-f0-9-]{36})$/i) || [])[1];
    if (dash && UUID.test(dash)) {
      const [c] = (await L.db(`clients?dashboard_key_hash=eq.${L.keyHash(dash.toLowerCase())}&active=eq.true&select=id&limit=1`)) || [];
      return c ? await forOwner(c.id, event, input) : send(401, { error: "invalid token" });
    }
    const who = method === "POST" && (input.action === "agent_key" || input.action === "revoke_key") ? await A.whoIs(event) : null;
    if (who && who.by) return await forAdmin(who, input);
    return send(who === "owner" ? 403 : 401, { error: "not allowed" });
  } catch (e) {
    console.error("activity", e.message);
    return send(503, { error: "try again in a minute" });
  }
};
exports.clean = clean;
