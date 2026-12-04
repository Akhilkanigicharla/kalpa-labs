/*
 * BotBhai · WhatsApp Flows data endpoint (A285, PLAN P1-M2-01) — POST /.netlify/functions/flow
 * Meta's WhatsApp app calls this while a customer fills the booking form; it only READS (services, open days,
 * free times). The booking itself happens in whatsapp.js when the finished form arrives as an nfm_reply,
 * through the same atomic book_slot as chat, so a race can never double-book.
 *
 * Env (Akhil sets these in Netlify; Claude never sees them):
 *   FLOW_PRIVATE_KEY      RSA-2048 private key (PEM) whose public half is uploaded to Meta for the number
 *   FLOW_KEY_PASSPHRASE   optional passphrase of that key
 *   WA_APP_SECRET         same app secret as the webhook: checks X-Hub-Signature-256 and signs flow tokens
 * Status codes per Meta's Flows error-code page: 421 cannot decrypt, 432 bad signature, 427 stale token.
 */
const F = require("../flowform.js");
const L = require("./_lib.js");
const { BotBhai } = require("../../setups/index.js");

const text = (statusCode, body) => ({ statusCode, headers: { "Content-Type": "text/plain", "Cache-Control": "no-store" }, body });

exports.handler = async (event) => {
  if (event.httpMethod !== "POST") return L.json(405, { error: "method" });
  if ((event.body || "").length > 64000) return L.json(413, { error: "too large" }); // a real form request is ~1 KB
  if (!L.metaSignatureOk(event)) return L.json(432, { error: "bad signature" });
  const pem = (process.env.FLOW_PRIVATE_KEY || "").replace(/\\n/g, "\n");
  if (!pem) { console.error("flow: FLOW_PRIVATE_KEY not set"); return L.json(500, { error: "not configured" }); }
  let body, req;
  try {
    body = JSON.parse(event.isBase64Encoded ? Buffer.from(event.body, "base64").toString() : event.body || "{}");
    if (![body.encrypted_aes_key, body.encrypted_flow_data, body.initial_vector].every((s) => typeof s === "string" && s.length < 20000)) throw new Error("shape");
    req = F.decrypt(body, pem, process.env.FLOW_KEY_PASSPHRASE);
  } catch (e) { return L.json(421, { error: "cannot decrypt" }); }
  const reply = (obj) => text(200, F.encrypt(obj, req.aesKey, req.iv));
  const r = req.json || {};
  try {
    if (r.action === "ping") return reply({ data: { status: "active" } });
    const now = Date.now();
    const tok = F.readToken(r.flow_token, process.env.WA_APP_SECRET, now);
    if (!tok) return L.json(427, { error_msg: "This form has expired. Message us and we'll send a fresh one." });
    if (!(await L.rateHit(`flow:${r.flow_token}`, 600, 60))) return L.json(427, { error_msg: "Too many tries. Please book by chat." });
    const [client] = await L.db(`clients?id=eq.${L.enc(tok.clientId)}&active=eq.true&select=id,niche,config&limit=1`);
    if (!client) return L.json(427, { error_msg: "Booking is closed here right now." });
    const bot = BotBhai.createBot(client.niche, client.config);
    if (!F.supports(bot.config)) return L.json(427, { error_msg: "Please book by chat." });
    const busy = await L.busySlots(client.id);
    return reply(F.screenFor(r, { bot, newState: BotBhai.newState, ctx: { contact: "flow-form", source: "whatsapp", busy }, nowMs: now }));
  } catch (err) {
    console.error(err); await L.opsAlert("flow", err);
    return reply({ screen: "CHOOSE", data: { options: [], error_message: "Something went wrong. Please close this and book by chat." } });
  }
};
