// Kalpa admin console (A132): every salon's health on one phone screen, pause/resume a bot, read-only support view.
//
//   GET  /.netlify/functions/admin                         → { clients: [{ id, name, niche, active, health, last_message_at,
//                                                              reminders_week, errors_today, joined_at, last_bill }] }
//        last_bill = { period, rupees, status: "due" | "paid" } of the newest non-void invoice, or null (admin page reel, 23 Dec 2026)
//   POST { action: "pause" | "resume", client_id }         flips clients.active (every bot function skips paused salons)
//   POST { action: "view", client_id }                     last 40 messages, numbers masked; written to audit_log FIRST
//   POST { action: "erase", client_id, contact?, confirm: "ERASE" }   the privacy promise (audit 17 Dec 2026, row 118):
//        with contact: that one customer's chats, lead, bookings, session and member row are deleted ("erased on request");
//        without: every customer's data of a PAUSED salon (after it stops; export first). Invoices and the salon's own
//        row are kept (tax law). The audit_log row lands before anything is deleted, with the number masked.
//
// Who gets in (kalpa_admin only): header  Authorization: Bearer <token>, where the token is either
//   - BILLING_ADMIN_KEY (Akhil's existing 32+ character admin key, set by him in Netlify), or
//   - a Supabase Auth access token of a user listed in kalpa_admins (A131; the login screen itself is A134).
// A salon owner's or staff login gets 403. Nothing here can send or edit a message; only "erase" deletes.
const crypto = require("crypto");
const L = require("./_lib.js");

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const JWT = /^[\w-]{1,2000}\.[\w-]{1,4000}\.[\w-]{1,1000}$/;
const DAY = 864e5;
const send = (status, body) => { const r = L.json(status, body, false); r.headers["Cache-Control"] = "no-store"; return r; };
const ipOf = (e) => L.clientIp(e, "unknown");

// → { by } for an admin, "owner" for a signed-in non-admin, null otherwise.
async function whoIs(event) {
  const auth = (event.headers && (event.headers.authorization || event.headers.Authorization)) || "";
  const got = (auth.match(/^Bearer\s+(\S{8,7000})$/) || [])[1] || "";
  if (!got) return null;
  const want = process.env.BILLING_ADMIN_KEY || "";
  const h = (s) => crypto.createHash("sha256").update(s).digest();
  if (want.length >= 32 && crypto.timingSafeEqual(h(got), h(want))) return { by: "admin-key" };
  const id = await authUser(got);
  if (!id) return null;
  try {
    const [row] = await L.db(`kalpa_admins?user_id=eq.${L.enc(id)}&select=user_id&limit=1`);
    return row ? { by: id } : "owner";
  } catch (e) { return null; }
}
// A Supabase Auth access token → that user's id, or null. Supabase checks the signature and expiry; we only trust the id it hands back.
async function authUser(token) {
  if (!JWT.test(token || "")) return null;
  try {
    const res = await fetch(`${process.env.SUPABASE_URL}/auth/v1/user`, { headers: { apikey: process.env.SUPABASE_SERVICE_ROLE_KEY, Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(8000) });
    if (!res.ok) return null;
    const id = ((await res.json()) || {}).id;
    return UUID.test(id || "") ? id : null;
  } catch (e) { return null; }
}

const stamps = (obj, since) => Object.values(obj || {}).filter((v) => { const t = Date.parse(v); return Number.isFinite(t) && t >= since; }).length;
const istMidnightIso = (ms = Date.now()) => new Date(Date.parse(L.istTodayIso(ms) + "T00:00:00+05:30")).toISOString();
const mask = (n) => { const d = String(n || "").replace(/\D/g, ""); return d.length >= 4 ? "•••• " + d.slice(-4) : "••••"; };

async function health() {
  const clients = await L.dbAll("clients?select=id,name,niche,active,config,created_at");
  const weekAgo = Date.now() - 7 * DAY, today = istMidnightIso();
  const rows = await Promise.all(clients.map(async (c) => {
    const id = L.enc(c.id);
    const [[last], leads, members, errors, [bill]] = await Promise.all([
      L.db(`messages?client_id=eq.${id}&select=created_at&order=created_at.desc&limit=1`),
      L.dbAll(`leads?client_id=eq.${id}&select=details`),
      L.dbAll(`members?client_id=eq.${id}&select=reminders`),
      L.db(`bot_errors?client_id=eq.${id}&at=gte.${L.enc(today)}&select=at&limit=1000`),
      // Admin page reel (23 Dec 2026, items 2 + 4): the newest bill stands in for "what plan they're on" (BotBhai bills by hand).
      L.db(`invoices?client_id=eq.${id}&status=in.(due,paid)&select=period,total_paise,status,issued_on&order=issued_on.desc&limit=1`),
    ]);
    const reminders = leads.reduce((n, l) => n + stamps((l.details || {}).reminders, weekAgo), 0) + members.reduce((n, m) => n + stamps(m.reminders, weekAgo), 0);
    const lastAt = last ? last.created_at : null;
    const active = c.active !== false, errs = (errors || []).length;
    const quiet = !lastAt || Date.now() - Date.parse(lastAt) > 3 * DAY;
    return { id: c.id, name: String((c.config && c.config.business) || c.name || "").slice(0, 120), niche: c.niche, active,
      health: !active ? "paused" : errs ? "errors" : quiet ? "quiet" : "ok", last_message_at: lastAt, reminders_week: reminders, errors_today: errs,
      joined_at: c.created_at || null,
      last_bill: bill ? { period: bill.period ? String(bill.period).slice(0, 40) : null, rupees: Math.round(Number(bill.total_paise) || 0) / 100, status: bill.status === "paid" ? "paid" : "due" } : null };
  }));
  const rank = { errors: 0, quiet: 1, ok: 2, paused: 3 };
  return rows.sort((a, b) => rank[a.health] - rank[b.health] || a.name.localeCompare(b.name));
}

exports.handler = async (event) => {
  const ip = ipOf(event);
  if (!["GET", "POST"].includes(event.httpMethod)) return send(405, { error: "GET or POST" });
  const who = await whoIs(event);
  if (!who || who === "owner") {
    if (!(await L.rateHit(`adminfail:${ip}`, 600, 20))) return send(429, { error: "Too many tries. Wait 10 minutes." });
    return who === "owner" ? send(403, { error: "Kalpa admins only." }) : send(401, { error: "Sign in with the admin key." });
  }
  try {
    if (event.httpMethod === "GET") return send(200, { clients: await health() });

    if ((event.body || "").length > 4000) return send(413, { error: "Too big." });
    let b; try { b = JSON.parse(event.body || "{}"); } catch (e) { return send(400, { error: "Bad JSON." }); }
    if (!b || !["pause", "resume", "view", "erase"].includes(b.action)) return send(400, { error: "Unknown action." });
    if (!UUID.test(String(b.client_id || ""))) return send(400, { error: "Bad client id." });
    const id = L.enc(b.client_id);
    const [client] = await L.db(`clients?id=eq.${id}&select=id,name,config,active&limit=1`);
    if (!client) return send(404, { error: "No such salon." });

    if (b.action === "view") { // no log, no look: the audit row must land before any message is read
      try { await L.db("audit_log", { method: "POST", prefer: "return=minimal", body: { client_id: client.id, action: "support_view", detail: { by: who.by } } }); }
      catch (e) { return send(503, { error: "Support view is off while the audit log is down." }); }
      const msgs = await L.db(`messages?client_id=eq.${id}&select=contact,direction,body,created_at&order=created_at.desc&limit=40`);
      return send(200, { read_only: true, client: { id: client.id, name: (client.config && client.config.business) || client.name },
        messages: (msgs || []).map((m) => ({ contact: mask(m.contact), direction: m.direction === "out" ? "out" : "in", body: String(m.body || "").slice(0, 1000), at: m.created_at })) });
    }

    if (b.action === "erase") return await erase(client, b, who);

    const active = b.action === "resume";
    await L.db(`clients?id=eq.${id}`, { method: "PATCH", prefer: "return=minimal", body: { active } });
    await L.db("audit_log", { method: "POST", prefer: "return=minimal", body: { client_id: client.id, action: `admin_${b.action}`, detail: { by: who.by } } });
    return send(200, { id: client.id, active });
  } catch (e) {
    console.error("admin", e.message.slice(0, 120)); await L.opsAlert("admin", e);
    return send(500, { error: "Something broke. Try again." });
  }
};
// Customer data per salon. One contact: rows keyed by that contact (members by phone). Whole salon: also the work queue
// and the agent feed, which can carry names and numbers. Never invoices, receipts counters or the clients row.
const BY_CONTACT = ["messages", "leads", "sessions", "bookings", "reminder_log"]; // consents stay: proof of opt-in/STOP (DPDP s.6(10))
const WHOLE = BY_CONTACT.concat(["members", "jobs", "client_activity"]);
async function erase(client, b, who) {
  if (b.confirm !== "ERASE") return send(400, { error: 'Type ERASE to confirm. This deletes customer data for good.' });
  const contact = b.contact == null || b.contact === "" ? null : String(b.contact).trim();
  if (contact !== null && !/^((web|tg|ig|fb|meta):[\w-]{3,64}|\+?[0-9 ]{8,20})$/.test(contact)) return send(400, { error: "Bad customer number." });
  if (contact === null && client.active !== false) return send(409, { error: "Pause the salon first. Whole-salon erase is only for a salon that has stopped." });
  const id = L.enc(client.id), c = contact && !contact.includes(":") ? contact.replace(/\D/g, "").replace(/^([6-9]\d{9})$/, "91$1") : contact; // saved numbers carry the 91
  try { await L.db("audit_log", { method: "POST", prefer: "return=minimal", body: { client_id: client.id, action: contact ? "erase_contact" : "erase_all", detail: { by: who.by, contact: contact ? mask(c) : null } } }); }
  catch (e) { return send(503, { error: "Erase is off while the audit log is down." }); }
  const del = (path) => L.db(path, { method: "DELETE", prefer: "return=minimal" });
  if (contact) await Promise.all(BY_CONTACT.map((t) => del(`${t}?client_id=eq.${id}&contact=eq.${L.enc(c)}`)).concat(del(`members?client_id=eq.${id}&phone=eq.${L.enc(c)}`), /^\d+$/.test(c) ? del(`jobs?client_id=eq.${id}&payload->>to=eq.${L.enc(c)}`) : [])); // a queued call holds the name and number too
  else await Promise.all(WHOLE.map((t) => del(`${t}?client_id=eq.${id}`)));
  return send(200, { erased: contact ? "contact" : "all", client_id: client.id });
}

exports._test = { stamps, mask, istMidnightIso };
exports.whoIs = whoIs; exports.authUser = authUser; // shared with onboard.js (A133)
