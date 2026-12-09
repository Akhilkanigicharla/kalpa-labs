// A134: Web Push for the owner app (dashboard + inbox on the home screen).
//   GET  /.netlify/functions/push                      → { public_key }  (VAPID public key; null until Akhil sets it)
//   POST /.netlify/functions/push  { action, ... }     Authorization: Bearer <dashboard key> (same key as the dashboard)
//        subscribe   { subscription: { endpoint, keys: { p256dh, auth } }, lang: "te"|"en" }
//        unsubscribe { endpoint }
//        test        {}   → one "it works" push to this salon's phones
// Server side: handoff(client, contact, text) from whatsapp/telegram/chat, and daySummaries(day) from dayclose (9 PM IST).
// Subscriptions live only in push_subs (service role; no page or login can read them). Max 10 phones per salon.
const L = require("./_lib.js");
const WP = require("../webpush.js");
const DS = require("../daysummary.js");

const MAX_SUBS = 10;
const WORDS = {
  test: { te: ["BotBhai పని చేస్తోంది", "ఇకపై కస్టమర్ మీ కోసం అడిగితే ఇక్కడ తెలుస్తుంది."], en: ["BotBhai is on", "You'll get a ping here when a customer needs you."] },
  handoff: { te: "కస్టమర్ మీ కోసం ఎదురుచూస్తున్నారు", en: "A customer is waiting for you" },
};

async function subsOf(clientId) {
  return (await L.db(`push_subs?client_id=eq.${clientId}&select=endpoint,p256dh,auth,lang&order=created_at.desc&limit=${MAX_SUBS}`)) || [];
}
/** Send one payload per phone in that phone's language; drop phones the browser has unsubscribed. Never throws. */
async function pushClient(clientId, make) {
  const vapid = WP.vapidFromEnv(); if (!vapid) return 0;
  let sent = 0;
  try {
    for (const s of await subsOf(clientId)) {
      const r = await WP.send({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, make(s.lang === "en" ? "en" : "te"), vapid);
      if (r.ok) sent++;
      if (r.gone) await L.db(`push_subs?client_id=eq.${clientId}&endpoint=eq.${L.enc(s.endpoint)}`, { method: "DELETE", prefer: "return=minimal" });
    }
  } catch (e) { console.error("push", clientId, e.message); }
  return sent;
}
function handoff(client, contact, text) {
  const web = String(contact || "").startsWith("web:");
  return pushClient(client.id, (lang) => ({ title: WORDS.handoff[lang], body: String(text || "").replace(/\s+/g, " ").slice(0, 140),
    url: "/inbox.html" + (contact ? "?open=" + encodeURIComponent(contact) : ""), tag: "handoff:" + (web ? "web" : contact) }));
}
async function daySummaries(day) {
  const ids = [...new Set(((await L.db("push_subs?select=client_id&limit=1000")) || []).map((r) => r.client_id))];
  let n = 0;
  for (const id of ids) {
    try {
      const rows = await L.db(`bookings?client_id=eq.${id}&date_iso=eq.${day}&select=date_iso,status,paid_at,amount_paise&limit=1000`);
      const s = DS.summary(rows, day);
      n += await pushClient(id, (lang) => Object.assign(DS.text(s, lang), { url: "/dashboard.html", tag: "summary:" + day }));
    } catch (e) { console.error("summary push", id, e.message); }
  }
  return n;
}

exports.handler = async (event) => {
  const method = event.httpMethod || "GET";
  if (method === "GET") { const v = WP.vapidFromEnv(); return L.json(200, { public_key: v ? v.publicKey : null }, false); }
  if (method !== "POST") return L.json(405, { error: "method" }, false);
  const ip = (event.headers && (event.headers["x-nf-client-connection-ip"] || String(event.headers["x-forwarded-for"] || "").split(",")[0].trim())) || "unknown";
  if (!(await L.rateHit(`push:ip:${ip}`, 600, 60))) return L.json(429, { error: "slow down" }, false);
  const auth = (event.headers && (event.headers.authorization || event.headers.Authorization)) || "";
  const token = (auth.match(/^Bearer\s+([a-f0-9-]{36})$/i) || [])[1] || "";
  if (!token) return L.json(401, { error: "invalid token" }, false);
  const [client] = await L.db(`clients?dashboard_key_hash=eq.${L.keyHash(token.toLowerCase())}&active=eq.true&select=id&limit=1`);
  if (!client) return L.json(401, { error: "invalid token" }, false);
  if (String(event.body || "").length > 4000) return L.json(413, { error: "too big" }, false);
  let input; try { input = JSON.parse(event.body || "{}"); } catch (e) { return L.json(400, { error: "bad json" }, false); }
  if (!input || typeof input !== "object") return L.json(400, { error: "bad json" }, false);

  if (input.action === "subscribe") {
    const sub = input.subscription;
    if (!WP.validSubscription(sub)) return L.json(400, { error: "bad subscription" }, false);
    await L.db("push_subs?on_conflict=endpoint", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal",
      body: { client_id: client.id, endpoint: sub.endpoint, p256dh: sub.keys.p256dh, auth: sub.keys.auth, lang: input.lang === "en" ? "en" : "te", created_at: new Date().toISOString() } });
    const all = (await L.db(`push_subs?client_id=eq.${client.id}&select=endpoint&order=created_at.desc&limit=100`)) || [];
    for (const old of all.slice(MAX_SUBS)) await L.db(`push_subs?client_id=eq.${client.id}&endpoint=eq.${L.enc(old.endpoint)}`, { method: "DELETE", prefer: "return=minimal" });
    return L.json(200, { ok: true }, false);
  }
  if (input.action === "unsubscribe") {
    if (typeof input.endpoint !== "string" || input.endpoint.length > 1000) return L.json(400, { error: "bad endpoint" }, false);
    await L.db(`push_subs?client_id=eq.${client.id}&endpoint=eq.${L.enc(input.endpoint)}`, { method: "DELETE", prefer: "return=minimal" });
    return L.json(200, { ok: true }, false);
  }
  if (input.action === "test") {
    if (!(await L.rateHit(`push:test:${client.id}`, 3600, 5))) return L.json(429, { error: "slow down" }, false);
    const sent = await pushClient(client.id, (lang) => ({ title: WORDS.test[lang][0], body: WORDS.test[lang][1], url: "/dashboard.html", tag: "test" }));
    return L.json(200, { ok: true, sent }, false);
  }
  return L.json(400, { error: "bad action" }, false);
};
exports.handoff = handoff;
exports.daySummaries = daySummaries;
exports.pushClient = pushClient;
