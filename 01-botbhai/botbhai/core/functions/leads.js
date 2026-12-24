// Owner dashboard API: GET /.netlify/functions/leads  with header  Authorization: Bearer <dashboard_token>
// Returns that client's leads (newest first) and recent messages. The token is the only key, so it never goes in the
// URL (URLs end up in browser history and server logs), and the reply has no CORS header (dashboard is same-site).
const { db, json: json0, istTodayIso, keyHash, rateHit, clientIp } = require("./_lib.js");
// The reply holds customers' names and numbers: never kept by a browser or proxy cache (audit 17 Dec 2026, row 90).
const json = (status, body) => { const r = json0(status, body, false); r.headers["Cache-Control"] = "no-store"; return r; };

// Brute force protection: tokens are random UUIDs, and each IP gets at most 30 tries a minute. The count lives in the
// database (rate_hit), so it holds across function instances (world rule; audit 17 Dec 2026 row 90: it was an in-memory map).
exports.handler = async (event) => {
  const ip = clientIp(event, "anon");
  if (!(await rateHit(`leads:ip:${ip}`, 60, 30))) return json(429, { error: "too many requests, wait a minute" });
  const auth = (event.headers && (event.headers.authorization || event.headers.Authorization)) || "";
  if (auth.length > 200) return json(401, { error: "invalid token" }); // a real header is "Bearer " + 36 characters
  const token = (auth.match(/^Bearer\s+([a-f0-9-]{36})$/i) || [])[1] || "";
  if (!token) return json(401, { error: "invalid token" });
  const [client] = await db(`clients?dashboard_key_hash=eq.${keyHash(token.toLowerCase())}&select=id,name,niche&limit=1`);
  if (!client) return json(401, { error: "invalid token" });
  const leads = await db(`leads?client_id=eq.${client.id}&select=contact,name,score,status,details,source,created_at,updated_at&order=updated_at.desc&limit=1000`);
  const messages = await db(`messages?client_id=eq.${client.id}&select=contact,direction,body,created_at&order=created_at.desc&limit=500`);
  // A10 owner dashboard: the calendar from 30 days back to 14 days ahead (IST dates) and chats waiting for a person
  const today = istTodayIso(), day = 864e5, from = istTodayIso(Date.now() - 30 * day), to = istTodayIso(Date.now() + 14 * day);
  const [bookings, waiting, sentRows] = await Promise.all([
    db(`bookings?client_id=eq.${client.id}&date_iso=gte.${from}&date_iso=lte.${to}&select=id,contact,name,service,date_iso,slot,status,confirmed_at,paid_at,amount_paise&order=date_iso.asc&limit=2000`),
    db(`sessions?client_id=eq.${client.id}&status=eq.human&select=contact&limit=200`),
    db(`reminder_log?client_id=eq.${client.id}&sent_at=gte.${new Date(Date.now() - 14 * day).toISOString()}&select=ref,status,action&limit=2000`), // last 14 days
  ]);
  const keep = ["id", "contact", "name", "service", "date_iso", "slot", "status", "confirmed_at", "paid_at", "amount_paise"]; // id + paid: A122 Paid button
  return json(200, { client: { name: client.name, niche: client.niche }, today, leads, messages,
    bookings: (bookings || []).map((b) => Object.fromEntries(keep.map((k) => [k, b[k] == null ? null : b[k]]))), waiting: (waiting || []).length,
    reminders: require("../reminderflow.js").summary(sentRows || []) }); // owner view: sent, delivered, read, confirmed, moved, cancelled, no reply
};
