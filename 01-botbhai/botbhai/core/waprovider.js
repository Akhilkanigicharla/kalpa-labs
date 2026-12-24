/*
 * WhatsApp provider layer: one interface, three official routes behind it.
 *
 *   WA_PROVIDER=meta    (default) Meta's WhatsApp Cloud API, direct. Nothing changes for this route.
 *   WA_PROVIDER=d360    360dialog (official Meta partner). Its webhook payload is Meta-shaped already;
 *                       only the address and the key header differ when sending.
 *   WA_PROVIDER=twilio  Twilio (official Meta partner). Its webhook is form-encoded with its own field
 *                       names and its own signature, so it is translated to the Meta shape here.
 *
 * The rest of BotBhai keeps speaking the Meta shape (entry/changes/value/messages in, Cloud API message
 * objects out), so switching provider is an environment change, not a rewrite. No unofficial library that
 * logs in like a phone is used or supported here (rule 4).
 *
 * Env vars per route (Netlify → Site configuration → Environment variables; never in the repo):
 *   meta:   WA_VERIFY_TOKEN, WA_APP_SECRET, WA_ACCESS_TOKEN                      (as before)
 *   d360:   D360_API_KEY       the key 360dialog gives for the number (or the test line)
 *           D360_WEBHOOK_KEY   a long random word WE choose (24+ characters). 360dialog documents no payload
 *                              signature, so it must send this back to us on every call: as the header
 *                              "Authorization: Bearer <key>" (set through the `headers` field when the webhook
 *                              is registered) or, where headers can't be set, as ?k=<key> on the webhook URL.
 *           D360_BASE          optional. Default https://waba-v2.360dialog.io ; the free test line uses
 *                              https://waba-sandbox.360dialog.io/v1
 *   twilio: TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN (signature check and sending)
 *           TWILIO_WEBHOOK_URL the exact public URL typed into Twilio, query string included. Twilio signs
 *                              that exact string, so it is configured, never guessed from request headers.
 *
 * Every check fails closed: a missing key or a wrong signature is a refusal, on every route.
 */
const crypto = require("crypto");

const PROVIDERS = ["meta", "d360", "twilio"];
const WINDOW_MS = 24 * 60 * 60 * 1000; // WhatsApp's customer-service window: free text only within 24 h of the customer's last message

function providerName(env = process.env) {
  const p = String(env.WA_PROVIDER || "meta").trim().toLowerCase();
  return PROVIDERS.includes(p) ? p : "meta"; // an unknown value falls back to Meta, whose own checks still fail closed
}

const header = (event, name) => { const h = (event && event.headers) || {}; const k = Object.keys(h).find((x) => x.toLowerCase() === name); return k ? String(h[k]) : ""; };
const rawBody = (event) => (event && event.isBase64Encoded ? Buffer.from(event.body || "", "base64") : Buffer.from((event && event.body) || ""));
const sha = (x) => crypto.createHash("sha256").update(String(x)).digest();
const sameSecret = (a, b) => !!a && !!b && crypto.timingSafeEqual(sha(a), sha(b)); // constant time, any lengths
const digits = (x) => String(x || "").replace(/\D/g, "");

// ---------- incoming: is this call really from the provider?
// Twilio: X-Twilio-Signature = base64(HMAC-SHA1(auth token, exact webhook URL + every POST field as name+value, sorted by name)).
function twilioSignature(url, params, token) {
  const data = Object.keys(params).sort().reduce((acc, k) => acc + k + params[k], url);
  return crypto.createHmac("sha1", token).update(Buffer.from(data, "utf8")).digest("base64");
}
function formOf(event) { // application/x-www-form-urlencoded → plain object (last value wins, as Twilio sends each name once)
  const out = {}; for (const [k, v] of new URLSearchParams(rawBody(event).toString("utf8"))) out[k] = v; return out;
}
function verifyTwilio(event, env) {
  const token = env.TWILIO_AUTH_TOKEN, url = env.TWILIO_WEBHOOK_URL, got = header(event, "x-twilio-signature");
  if (!token || !url || !got) return false;
  return sameSecret(got, twilioSignature(url, formOf(event), token));
}
function verifyD360(event, env) {
  const want = env.D360_WEBHOOK_KEY;
  if (!want || String(want).length < 24) return false; // a short key is as good as none
  const auth = header(event, "authorization"); const bearer = /^Bearer\s+(.+)$/i.test(auth) ? auth.replace(/^Bearer\s+/i, "") : "";
  const q = ((event && event.queryStringParameters) || {}).k || "";
  return sameSecret(bearer, want) || sameSecret(q, want);
}
// metaCheck is the existing X-Hub-Signature-256 check, passed in so the Meta route stays byte-for-byte what it was.
function verify(event, metaCheck, env = process.env) {
  const p = providerName(env);
  if (p === "twilio") return verifyTwilio(event, env);
  if (p === "d360") return verifyD360(event, env);
  return !!metaCheck(event);
}

// ---------- incoming: translate to the Meta shape the handler already understands
function twilioToMeta(f) {
  const none = { object: "whatsapp_business_account", entry: [] };
  if (f.MessageStatus || (f.SmsStatus && f.SmsStatus !== "received")) return none; // a delivery report, not a customer's message
  const from = digits(f.WaId || f.From), to = digits(f.To);
  const msg = { from, id: f.MessageSid || f.SmsMessageSid || f.SmsSid || "", timestamp: String(Math.floor(Date.now() / 1000)) };
  const n = parseInt(f.NumMedia || "0", 10) || 0;
  if (f.ButtonText || f.ButtonPayload) { msg.type = "button"; msg.button = { text: f.ButtonText || "", payload: f.ButtonPayload || "" }; }
  else if (f.Body) { msg.type = "text"; msg.text = { body: String(f.Body) }; }
  else if (n > 0 || f.Latitude) msg.type = "unsupported"; // media or a location with no words: the handler skips these, as it skips reactions
  else { msg.type = "text"; msg.text = { body: "" }; }      // empty text: the handler answers "text and voice notes only"
  if (!msg.id || !from || !to) return none; // not a message we can act on
  return { object: "whatsapp_business_account", entry: [{ id: f.AccountSid || "", changes: [{ field: "messages", value: {
    messaging_product: "whatsapp", metadata: { display_phone_number: to, phone_number_id: to },
    contacts: [{ profile: { name: f.ProfileName || "" }, wa_id: from }], messages: [msg] } }] }] };
}
function parseJson(event) { try { const j = JSON.parse(rawBody(event).toString("utf8") || "{}"); return j && typeof j === "object" ? j : {}; } catch (e) { return {}; } }
// Returns the Meta-shaped body for any provider. For Twilio the business number (digits only) stands in for
// phone_number_id, so the client row's phone_number_id holds that number.
function inbound(event, env = process.env) {
  return providerName(env) === "twilio" ? twilioToMeta(formOf(event)) : parseJson(event);
}
// What the provider wants back after we handled the call.
function ack(json, env = process.env) {
  if (providerName(env) !== "twilio") return json;
  if (json.statusCode >= 400) return json;
  return { statusCode: 200, headers: { "Content-Type": "text/xml; charset=utf-8", "Cache-Control": "no-store" }, body: "<Response></Response>" }; // empty TwiML: we reply through the API, not in the response
}

// ---------- outgoing: the 24-hour window
// True when free text may go out: the customer wrote within the last 24 hours. Templates are not bound by it.
function windowOpen(lastInboundAt, nowMs = Date.now()) {
  const t = lastInboundAt ? new Date(lastInboundAt).getTime() : NaN;
  return Number.isFinite(t) && nowMs - t >= 0 && nowMs - t < WINDOW_MS;
}

// ---------- outgoing: send one Cloud-API-shaped message object through the chosen provider
function twilioText(m) { // Twilio free text has no tap buttons without its Content templates, so options become lines the customer can type
  if (m.type === "text") return m.text.body;
  if (m.type === "interactive") {
    const i = m.interactive || {}; const body = (i.body && i.body.text) || "";
    const label = (id, title) => (String(id || "").startsWith("t:") ? String(id).slice(2) : title || ""); // ids carry the full option text (see sendReply)
    const opts = i.type === "button" ? ((i.action || {}).buttons || []).map((b) => label(b.reply && b.reply.id, b.reply && b.reply.title))
      : i.type === "list" ? ((i.action || {}).sections || []).flatMap((s) => (s.rows || []).map((r) => label(r.id, r.description || r.title))) : null;
    if (!opts) return null;
    return opts.length ? `${body}\n\n${opts.map((o) => `• ${o}`).join("\n")}` : body;
  }
  if (m.type === "image") return (m.image && m.image.caption) || "";
  return null;
}
async function post(url, { headers, body }) {
  const res = await fetch(url, { method: "POST", headers, body, signal: AbortSignal.timeout(10000) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(`${new URL(url).host} ${res.status}: ${JSON.stringify(data.error || data.message || data).slice(0, 300)}`);
  return data;
}
// opts.lastInboundAt (optional): when given and the window is shut, free text is refused here, before any provider is called,
// so the caller's template fallback runs and no message is paid for and rejected.
async function send(phoneNumberId, message, opts = {}, env = process.env) {
  const p = providerName(env); const m = message || {};
  const cosmetic = !m.type && m.status === "read"; // blue ticks + typing bubble: a Cloud API extra
  if (!cosmetic && m.type !== "template" && opts.lastInboundAt !== undefined && !windowOpen(opts.lastInboundAt, opts.nowMs)) throw new Error("window closed: free text is allowed only within 24 h of the customer's last message");
  if (p === "d360") {
    if (!env.D360_API_KEY) throw new Error("D360_API_KEY is not set");
    const base = String(env.D360_BASE || "https://waba-v2.360dialog.io").replace(/\/+$/, "");
    return post(`${base}/messages`, { headers: { "D360-API-KEY": env.D360_API_KEY, "Content-Type": "application/json" }, body: JSON.stringify(m) });
  }
  if (p === "twilio") {
    if (cosmetic) return { skipped: "read receipt" };
    if (!env.TWILIO_ACCOUNT_SID || !env.TWILIO_AUTH_TOKEN) throw new Error("TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN are not set");
    if (m.type === "template") throw new Error("twilio: templates go by Content SID, which is not wired yet"); // callers already treat a failed template as "not sent"
    const text = twilioText(m); if (text === null) throw new Error(`twilio: message type ${m.type} is not supported`);
    const form = new URLSearchParams({ From: `whatsapp:+${digits(phoneNumberId)}`, To: `whatsapp:+${digits(m.to)}` });
    if (text) form.set("Body", text.slice(0, 1600)); // Twilio's WhatsApp body limit
    if (m.type === "image" && m.image && m.image.link) form.set("MediaUrl", m.image.link);
    if (!form.get("Body") && !form.get("MediaUrl")) throw new Error("twilio: nothing to send");
    const auth = Buffer.from(`${env.TWILIO_ACCOUNT_SID}:${env.TWILIO_AUTH_TOKEN}`).toString("base64");
    return post(`https://api.twilio.com/2010-04-01/Accounts/${encodeURIComponent(env.TWILIO_ACCOUNT_SID)}/Messages.json`, { headers: { Authorization: `Basic ${auth}`, "Content-Type": "application/x-www-form-urlencoded" }, body: form.toString() });
  }
  throw new Error("meta: send through the Graph API"); // the Meta route never comes here (see _lib.js graph)
}

module.exports = { PROVIDERS, WINDOW_MS, providerName, verify, inbound, ack, windowOpen, send, twilioSignature, _twilioToMeta: twilioToMeta, _twilioText: twilioText, _formOf: formOf };
