// Shared helpers for the Netlify Functions. No npm packages needed (Node 18+ has fetch).
const SUPABASE_URL = () => process.env.SUPABASE_URL;
const SUPABASE_KEY = () => process.env.SUPABASE_SERVICE_ROLE_KEY; // server-only secret, never put in a web page
const enc = encodeURIComponent;

async function db(path, opts = {}) {
  const res = await fetch(`${SUPABASE_URL()}/rest/v1/${path}`, {
    method: opts.method || "GET",
    headers: { apikey: SUPABASE_KEY(), Authorization: `Bearer ${SUPABASE_KEY()}`, "Content-Type": "application/json", Prefer: opts.prefer || "return=representation" },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
    signal: AbortSignal.timeout(opts.timeoutMs || 10000), // a stuck database call must not hang the function (check 112/113)
  });
  if (!res.ok) { // the body can echo customer text, so only the status and error code go to the logs
    let code = ""; try { code = (JSON.parse(await res.text()) || {}).code || ""; } catch (e) { /* not json */ }
    throw new Error(`Supabase ${res.status}${code ? " " + code : ""} on ${path.split("?")[0]}`);
  }
  const txt = await res.text();
  return txt ? JSON.parse(txt) : null;
}
// Every row of a list, page by page (check 111). Supabase cuts any single reply at 1,000 rows, so a
// plain db() over "all clients" would quietly skip customers once there are more. Stable order by id.
async function dbAll(path, { page = 500, max = 20000 } = {}) {
  const sep = path.includes("?") ? "&" : "?";
  const order = /[?&]order=/.test(path) ? "" : "&order=id.asc";
  const out = [];
  for (let off = 0; off < max; off += page) {
    const rows = (await db(`${path}${sep}limit=${page}&offset=${off}${order}`)) || [];
    out.push(...rows);
    if (rows.length < page) break;
  }
  return out;
}
// Public endpoints (website chat) allow any origin; private ones (owner dashboard) pass cors=false: same-site only.
const json = (status, body, cors = true) => ({ statusCode: status, headers: Object.assign({ "Content-Type": "application/json" }, cors ? { "Access-Control-Allow-Origin": "*" } : {}), body: JSON.stringify(body) });
// Sliding-window limit kept in the database (works across function instances). true = allowed.
async function rateHit(key, windowS, max) {
  return (await db("rpc/rate_hit", { method: "POST", body: { p_key: key, p_window_s: windowS, p_max: max } })) !== false;
}
// A312: failure → one line to Akhil's private Telegram (no customer data), max one per kind per hour across all copies.
const { alertOps } = require("./_opsalert.js");
const opsAlert = (fn, err) => alertOps({ app: "BotBhai", fn, err }, { allow: (key) => rateHit(key, 3600, 1) });
// A132: one bot_errors row per failure of a salon's bot, so the admin console can show "errors today". Never throws.
async function logError(clientId, fn, err) {
  try { await db("bot_errors", { method: "POST", prefer: "return=minimal", body: { client_id: clientId, fn: String(fn).slice(0, 40), detail: String((err && err.message) || err).slice(0, 160) } }); }
  catch (e) { console.error("bot_errors", e.message.slice(0, 80)); }
}
// ---------- Cloudflare Turnstile (free bot check) before a website booking is saved (A50).
// Fails closed: no secret, no token, a used/forged token, a token for another action or Cloudflare unreachable → not ok.
// No secret = "turnstile: off": bookings are paused, unless BOTBHAI_DEMO=1 (a private demo/preview deploy only).
// `siteverify(fields)` is injectable so tests use a fake verifier; it returns Cloudflare's JSON reply.
const cloudflareSiteverify = async (fields) => (await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
  method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams(fields).toString(), signal: AbortSignal.timeout(5000) })).json();
async function turnstileOk(token, ip, siteverify = cloudflareSiteverify, action = "booking") {
  const secret = process.env.TURNSTILE_SECRET_KEY;
  if (!secret) {
    const demo = process.env.BOTBHAI_DEMO === "1";
    console.error(`turnstile: off (no secret): TURNSTILE_SECRET_KEY not set, website bookings ${demo ? "allowed (BOTBHAI_DEMO=1)" : "are paused"}`);
    return demo ? { ok: true, off: true } : { ok: false, setup: false };
  }
  const sitekey = process.env.TURNSTILE_SITE_KEY || "";
  if (!sitekey) { console.error("turnstile: TURNSTILE_SITE_KEY missing: website bookings are paused"); return { ok: false, setup: false }; }
  if (typeof token !== "string" || !token || token.length > 2048) return { ok: false, sitekey };
  try {
    const fields = { secret, response: token };
    if (ip && ip !== "unknown") fields.remoteip = ip;
    const data = await siteverify(fields);
    return { ok: !!(data && data.success === true && data.action === action), sitekey };
  } catch (e) { console.error("turnstile verify failed", e.message); return { ok: false, sitekey }; }
}
// Meta tokens live in Supabase Vault (A51); this RPC is the only way the server reads them. null = no token saved.
async function clientToken(clientId, kind) {
  const t = await db("rpc/client_token", { method: "POST", body: { p_client: clientId, p_kind: kind } });
  return typeof t === "string" && t ? t : null;
}
const istTodayIso = (ms = Date.now()) => new Date(ms + 330 * 60000).toISOString().slice(0, 10);

// ---------- idempotency: Meta retries webhooks; each message id is handled once
async function firstTime(key) {
  const rows = await db("processed?on_conflict=wamid", { method: "POST", prefer: "resolution=ignore-duplicates,return=representation", body: { wamid: key } });
  return Array.isArray(rows) && rows.length === 1;
}
// Undo firstTime when the work failed before anything was sent, so the platform's retry is handled. Never throws.
async function forgetProcessed(key) {
  try { await db(`processed?wamid=eq.${enc(key)}`, { method: "DELETE", prefer: "return=minimal" }); }
  catch (e) { console.error("forgetProcessed", e.message.slice(0, 80)); }
}

// ---------- calendar (shared by WhatsApp, website chat and the voice agent)
async function busySlots(clientId, tz) { // service too, so long services and their buffers block the right minutes
  const today = tz ? require("../tz.js").wall(tz, Date.now()).iso : istTodayIso();
  return db(`bookings?client_id=eq.${clientId}&status=eq.confirmed&date_iso=gte.${today}&select=date_iso,slot,service&limit=5000`);
}
// Atomic: the database checks capacity under a lock, so two customers can never take the last chair.
async function bookSlot(client, contact, b, replaces, source) {
  const cfg = client.config || {}; const S = require("../slots.js");
  const at = cfg.schedule && cfg.schedule.hours ? S.toMin(b.slot) : null;
  if (at !== null) { // timed salon: lock the real minutes (service length + prep/clean-up buffers), per stylist when named
    const sch = S.schedule(cfg); const [pre, post] = S.bufferOf(sch, b.service);
    return db("rpc/book_interval", { method: "POST", body: { p_client: client.id, p_contact: contact, p_name: b.name || null, p_service: b.service || null,
      p_date: b.date_iso, p_slot: b.slot, p_start: Math.max(0, at - pre), p_end: Math.min(2880, at + S.durationOf(sch, b.service, b.minutes) + post),
      p_capacity: sch.staff ? sch.staff.length : cfg.capacity || 1, p_staff: b.staff || null, p_source: source || "whatsapp",
      p_replaces_date: replaces ? replaces.date_iso : null, p_replaces_slot: replaces ? replaces.slot : null } });
  }
  return db("rpc/book_slot", { method: "POST", body: {
    p_client: client.id, p_contact: contact, p_name: b.name || null, p_service: b.service || null, p_date: b.date_iso, p_slot: b.slot,
    p_capacity: (client.config && client.config.capacity) || 1, p_source: source || "whatsapp",
    p_replaces_date: replaces ? replaces.date_iso : null, p_replaces_slot: replaces ? replaces.slot : null } });
}
async function setBookingStatus(clientId, contact, b, status) {
  return db(`bookings?client_id=eq.${clientId}&contact=eq.${enc(contact)}&date_iso=eq.${b.date_iso}&slot=eq.${enc(b.slot)}&status=eq.confirmed`, { method: "PATCH", prefer: "return=minimal", body: status === "confirmed_by_customer" ? { confirmed_at: new Date().toISOString() } : { status } });
}
// Runs the calendar side of engine events. Returns false if a booking lost the race for the slot.
async function applyCalendarEvents(client, contact, events, source) {
  let ok = true;
  for (const e of events) {
    if (e.type === "booking") ok = (await bookSlot(client, contact, e.booking, e.replaces, source)) !== false && ok;
    if (e.type === "cancel_booking") await setBookingStatus(client.id, contact, e.booking, "cancelled");
    if (e.type === "confirmed") await setBookingStatus(client.id, contact, e.booking, "confirmed_by_customer");
  }
  return ok;
}

// A351: a visitor said they are under 18 (DPDP s.9): delete their lead and chat lines; only the bare session stays
// (so the bot keeps quiet) and it holds no name, number or message text.
async function forgetMinor(client, contact) {
  const q = `client_id=eq.${client.id}&contact=eq.${enc(contact)}`;
  return Promise.all([db(`leads?${q}`, { method: "DELETE", prefer: "return=minimal" }), db(`messages?${q}`, { method: "DELETE", prefer: "return=minimal" })]);
}

// Save lead without wiping what other agents wrote (reminder flags, consent, ad answers).
async function saveLead(client, contact, lead, prev) {
  const { niche, business, contact: _c, source, name, score, status, marketing_opt_in, ...details } = lead;
  const keep = (prev && prev.details) || {};
  // a new date or time is a new appointment: the old "already sent" flags must not block its reminders
  const moved = details.date_iso && details.slot && (details.date_iso !== keep.date_iso || details.slot !== keep.slot);
  const merged = Object.assign({}, keep, details, { reminders: (moved ? null : keep.reminders) || details.reminders || {} });
  return db("leads?on_conflict=client_id,contact", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: {
    client_id: client.id, contact, name, score, status, details: merged, source: (prev && prev.source) || source,
    marketing_opt_in: !!marketing_opt_in || !!(prev && prev.marketing_opt_in && status !== "opted_out"), updated_at: new Date().toISOString() } });
}

// ---------- shared inbox (A04): the sessions.status/human_until columns mirror the engine's humanUntil timer
function inboxStatus(state, nowMs = Date.now()) {
  const until = state && state.humanUntil ? new Date(state.humanUntil) : null;
  return until && until.getTime() > nowMs ? { status: "human", human_until: until.toISOString() } : { status: "bot", human_until: null };
}

// ---------- WhatsApp senders
const GRAPH = "https://graph.facebook.com/v21.0";
const WA = require("../waprovider.js");
async function graph(path, { method = "GET", token, body } = {}) {
  // Message sends go through the chosen provider (core/waprovider.js: Meta direct, 360dialog or Twilio). Meta direct is the default and is unchanged.
  if (method === "POST" && /^[^/]+\/messages$/.test(path) && WA.providerName() !== "meta") return WA.send(path.split("/")[0], body);
  const res = await fetch(`${GRAPH}/${path}`, { method, headers: { Authorization: `Bearer ${token || process.env.WA_ACCESS_TOKEN}`, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined, signal: AbortSignal.timeout(10000) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(`Graph ${res.status}: ${JSON.stringify(data.error || data)}`);
  return data;
}
// WhatsApp template rules: no newlines/tabs and no more than 4 spaces in a row inside a parameter. URLs are never cut.
function tplParam(v) {
  const s = String(v == null || v === "" ? "-" : v);
  if (/^https?:\/\//.test(s)) return s;
  const t = s.replace(/[\n\t]+/g, " ").replace(/ {4,}/g, "   ");
  if (t.length <= 200) return t;
  const m = t.match(/\s(https?:\/\/\S+)$/); // an alert that ends in a link (inbox, invoice): shorten the words, never the link
  if (m && m[1].length < 150) return t.slice(0, 200 - m[1].length - 2).trimEnd() + "… " + m[1];
  return t.slice(0, 200);
}
function sendTemplate(phoneNumberId, to, tpl, values, extra) { // extra: more components (quick-reply payloads)
  const params = (tpl.params || []).map((k) => ({ type: "text", text: tplParam(values[k]) }));
  const components = params.length ? [{ type: "body", parameters: params }] : [];
  if (tpl.card && values.card_url) components.unshift({ type: "header", parameters: [{ type: "image", image: { link: values.card_url } }] });
  for (const c of extra || []) components.push(c);
  return graph(`${phoneNumberId}/messages`, { method: "POST", body: { messaging_product: "whatsapp", to, type: "template",
    template: { name: tpl.name, language: { code: tpl.language || "en" }, components } } });
}
function cardUrl(client, file) {
  if (!process.env.SITE_URL || !file) return "";
  return `${process.env.SITE_URL}/cards/${(client.config && client.config.card_dir) || "demo"}/${file}`;
}
function sendImage(phoneNumberId, to, link, caption) {
  return graph(`${phoneNumberId}/messages`, { method: "POST", body: { messaging_product: "whatsapp", to, type: "image", image: { link, caption: (caption || "").slice(0, 1024) } } });
}
function sendText(phoneNumberId, to, text) {
  return graph(`${phoneNumberId}/messages`, { method: "POST", body: { messaging_product: "whatsapp", to, type: "text", text: { body: text.slice(0, 4096) } } });
}
// Interactive message. Option ids carry the option TEXT, so a tap always means exactly what the customer saw.
// reply.lang (en / te / hi / tg / hg) labels the list button in the customer's language.
const LIST_UI = { te: ["ఎంచుకోండి", "ఆప్షన్లు"], hi: ["चुनें", "विकल्प"], tg: ["Choose cheyyandi", "Options"], hg: ["Chuniye", "Options"] };
function sendReply(phoneNumberId, to, reply) {
  const [listBtn, listTitle] = LIST_UI[reply.lang] || ["Choose", "Options"];
  const opts = reply.options || [];
  let payload;
  if (opts.length >= 1 && opts.length <= 3 && opts.every((o) => o.length <= 20)) {
    payload = { type: "interactive", interactive: { type: "button", body: { text: reply.text.slice(0, 1024) },
      action: { buttons: opts.map((o) => ({ type: "reply", reply: { id: "t:" + o.slice(0, 250), title: o } })) } } };
  } else if (opts.length >= 1 && opts.length <= 10) {
    payload = { type: "interactive", interactive: { type: "list", body: { text: reply.text.slice(0, 1024) },
      action: { button: listBtn, sections: [{ title: listTitle, rows: opts.map((o) => ({ id: "t:" + o.slice(0, 198), title: o.slice(0, 24), description: o.length > 24 ? o.slice(0, 72) : undefined })) }] } } };
  } else payload = { type: "text", text: { body: reply.text.slice(0, 4096), preview_url: true } };
  return graph(`${phoneNumberId}/messages`, { method: "POST", body: Object.assign({ messaging_product: "whatsapp", to }, payload) });
}
// Owner alerts: plain text works only inside 24 h of the owner's last message; otherwise the approved utility template.
async function alertOwner(client, text) {
  if (!client.owner_whatsapp || !client.phone_number_id) return;
  try { await sendText(client.phone_number_id, client.owner_whatsapp, text); }
  catch (e) {
    const tpl = templatesFor(client.niche).owner_alert;
    if (tpl) await sendTemplate(client.phone_number_id, client.owner_whatsapp, tpl, { business: (client.config && client.config.business) || client.name, summary: text }).catch((err) => console.error("owner alert failed", err.message));
  }
}
function templatesFor(setupId) {
  const dir = { salon: "salon", realestate: "realestate", gym: "gym", examkits: "examkits" }[setupId];
  return require(`../../setups/${dir}/templates.json`);
}
// ALLOW_UNSIGNED=1 lets a webhook through without WA_APP_SECRET, for a first local test only. It is ignored on any
// deployed function (Netlify's production context, or any real cloud run), so a stray env var can't open the door
// (audit 17 Dec 2026, row 41).
function unsignedAllowed(env = process.env) {
  return env.ALLOW_UNSIGNED === "1" && env.CONTEXT !== "production" && !env.AWS_LAMBDA_FUNCTION_NAME;
}
// Meta webhook signature (X-Hub-Signature-256 over the raw body). Fails closed without WA_APP_SECRET.
function metaSignatureOk(event) {
  const secret = process.env.WA_APP_SECRET;
  if (!secret) return unsignedAllowed(); // only for a first local test
  const sig = (event.headers || {})["x-hub-signature-256"] || "";
  const raw = event.isBase64Encoded ? Buffer.from(event.body, "base64") : Buffer.from(event.body || "");
  const expected = "sha256=" + require("crypto").createHmac("sha256", secret).update(raw).digest("hex");
  return sig.length === expected.length && require("crypto").timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
}

// A131: the database keeps only the SHA-256 of a dashboard key (a trigger hashes it and blanks the plain key).
// Row 134 (spoofed IP header, Akhil's 18 Dec 2026 pen-test reel): rate limits key on the address Netlify saw. Netlify sets
// x-nf-client-connection-ip itself; X-Forwarded-For's first value is whatever the caller typed, so it is never read.
const clientIp = (event, none = "unknown") => String((event && event.headers && event.headers["x-nf-client-connection-ip"]) || none).trim().slice(0, 64) || none;
const keyHash = (t) => require("crypto").createHash("sha256").update(String(t), "utf8").digest("hex");
// Meta's one-time webhook handshake (GET). Hacker checklist 12 Dec 2026: the old check passed when WA_VERIFY_TOKEN was unset
// (undefined === undefined) and echoed any hub.challenge as an untyped body. Now: the token must be set and match (constant time),
// only a plain challenge is echoed, always as text/plain. Same rules as 02-jobcard/bot/functions/jobcard.js.
function metaHandshake(q = {}, want = process.env.WA_VERIFY_TOKEN) {
  const text = { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
  const got = String(q["hub.verify_token"] || ""), challenge = String(q["hub.challenge"] || ""), h = (x) => require("crypto").createHash("sha256").update(x).digest();
  const ok = q["hub.mode"] === "subscribe" && !!want && !!got && require("crypto").timingSafeEqual(h(got), h(String(want))) && /^[A-Za-z0-9_-]{1,128}$/.test(challenge);
  return ok ? { statusCode: 200, headers: text, body: challenge } : { statusCode: 403, headers: text, body: "forbidden" };
}
module.exports = { unsignedAllowed, clientIp, keyHash, metaHandshake, opsAlert, logError, metaSignatureOk, db, dbAll, json, enc, rateHit, turnstileOk, clientToken, istTodayIso, firstTime, forgetProcessed, inboxStatus, busySlots, bookSlot, setBookingStatus, applyCalendarEvents, saveLead, forgetMinor,
  graph, sendTemplate, sendText, sendImage, sendReply, cardUrl, alertOwner, templatesFor, tplParam, GRAPH };
