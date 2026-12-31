/*
 * WhatsApp Cloud API webhook — one endpoint serves every BotBhai client.
 * URL after deploy: https://<your-site>.netlify.app/.netlify/functions/whatsapp
 *
 * Env vars (Netlify → Site configuration → Environment variables):
 *   WA_VERIFY_TOKEN     any word you also type into Meta's webhook settings
 *   WA_ACCESS_TOKEN     System User token from Meta Business settings (secret)
 *   WA_APP_SECRET       Meta app secret — REQUIRED in production (verifies X-Hub-Signature-256)
 *   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
 *   GROQ_API_KEY        free: voice-note transcription + Telugu/Hindi replies
 *   SITE_URL            public site URL (smile-card images)
 *   TURNSTILE_SITE_KEY, TURNSTILE_SECRET_KEY   Cloudflare Turnstile (free) for website-chat bookings (A50).
 *                       REQUIRED for website bookings: without the secret, chat bookings are refused (fail closed).
 *   BOTBHAI_DEMO=1      private demo/preview deploys only: with no Turnstile secret, website bookings are allowed
 *                       and logged "turnstile: off (no secret)". Never set it on a client's live site.
 *   VOICE_SERVER_URL, VOICE_SERVER_KEY   optional: voice-note replies
 *   WA_PROVIDER         optional: meta (default) | d360 | twilio. The other routes' variables are listed in core/waprovider.js.
 *
 * Per message: dedupe (Meta retries) → understand (text, button, list, voice note) → engine (with calendar
 * + memory) → atomic booking in the database (capacity lock) → human touch → reply with human pacing →
 * owner alerts → save lead without wiping other agents' data.
 */
const crypto = require("crypto");
const { BotBhai } = require("../../setups/index.js");
const L = require("./_lib.js");
const Push = require("./push.js");
const AI = require("../aiask.js");
const Flow = require("../flowform.js"); // A285 WhatsApp Flows booking form
const Cost = require("../costmeter.js"); // A287 WhatsApp message cost meter
const { parseDayClose } = require("../automations.js");
const { humanize, detectLanguage, typingDelayMs, mirrorLanguage } = require("../humanize.js");
const WA = require("../waprovider.js"); // provider layer: Meta direct (default), 360dialog or Twilio behind one interface
const Turn = require("./salonturn.js"); // spelling, safety net, reminder taps, miss counter, opt-in record (salon booking hardening)
const sleep = (ms) => new Promise((r) => setTimeout(r, process.env.NO_DELAY ? 0 : ms));
const IGNORE = new Set(["reaction", "system", "unsupported", "ephemeral", "request_welcome", "order"]);

function validSignature(event) {
  const secret = process.env.WA_APP_SECRET;
  if (!secret) return L.unsignedAllowed(); // only for the first local test; ignored on any deployed function
  const h = event.headers || {};
  const sig = h["x-hub-signature-256"] || h["X-Hub-Signature-256"] || "";
  const raw = event.isBase64Encoded ? Buffer.from(event.body, "base64") : Buffer.from(event.body || "");
  const expected = "sha256=" + crypto.createHmac("sha256", secret).update(raw).digest("hex");
  return sig.length === expected.length && crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
}
async function typing(phoneNumberId, messageId) { // blue ticks + "typing…" bubble
  try { await L.graph(`${phoneNumberId}/messages`, { method: "POST", body: { messaging_product: "whatsapp", status: "read", message_id: messageId, typing_indicator: { type: "text" } } }); } catch (e) { /* cosmetic */ }
}
async function transcribe(mediaId) { // voice note → text (Groq Whisper, free tier)
  if (!process.env.GROQ_API_KEY) return null;
  try {
    const meta = await L.graph(mediaId);
    const audio = await (await fetch(meta.url, { headers: { Authorization: `Bearer ${process.env.WA_ACCESS_TOKEN}` }, signal: AbortSignal.timeout(8000) })).arrayBuffer();
    const form = new FormData();
    form.append("file", new Blob([audio], { type: meta.mime_type || "audio/ogg" }), "voice.ogg");
    form.append("model", require("../models.json").groq_speech_to_text);
    const r = await fetch("https://api.groq.com/openai/v1/audio/transcriptions", { method: "POST", headers: { Authorization: `Bearer ${process.env.GROQ_API_KEY}` }, body: form, signal: AbortSignal.timeout(8000) });
    return r.ok ? (await r.json()).text : null;
  } catch (e) { return null; }
}
function textOf(msg) {
  if (msg.type === "text") return msg.text.body;
  if (msg.type === "interactive") { const r = msg.interactive.button_reply || msg.interactive.list_reply || {}; const id = r.id || "";
    return id.startsWith("t:") ? id.slice(2) : id.startsWith("o") ? id.slice(1) : r.title || ""; }
  if (msg.type === "button") return msg.button.text || msg.button.payload || "";
  return "";
}

// M10: the owner answers the 9 PM list ("all done except 3"). Returns true when the message was that answer.
async function closeTheDay(client, state, text, ctx = {}) {
  const dc = state.dayclose; const res = parseDayClose(text, dc.ids.length); if (!res) return false;
  const set = async (nums, status) => { for (const n of nums) await L.db(`bookings?id=eq.${L.enc(dc.ids[n - 1])}&client_id=eq.${client.id}`, { method: "PATCH", prefer: "return=minimal", body: { status } }); };
  await set(res.completed, "completed"); await set(res.no_show, "no_show");
  const left = dc.ids.length - res.completed.length - res.no_show.length;
  ctx.sent = true;
  const msg = `✅ Day closed: ${res.completed.length} done, ${res.no_show.length} no-show` + (left ? `, ${left} not marked (no review ask for them)` : "") + ". Review requests go to the ones who came. Thank you!";
  await L.sendText(client.phone_number_id, client.owner_whatsapp, msg).catch((e) => console.error("dayclose reply", e.message));
  const next = Object.assign({}, state); delete next.dayclose;
  await L.db("sessions?on_conflict=client_id,contact", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: { client_id: client.id, contact: client.owner_whatsapp, state: next, updated_at: new Date().toISOString() } });
  return true;
}

// With the shared inbox deployed (SITE_URL set), the owner replies from inbox.html instead of the WhatsApp Business app,
// which can't send from a Cloud-API number unless coexistence is set up.
function inboxHint(text) {
  if (!process.env.SITE_URL) return text;
  const link = `open the inbox to reply: ${process.env.SITE_URL}/inbox.html`;
  return /reply to them from the WhatsApp Business app/.test(text) ? text.replace("reply to them from the WhatsApp Business app", link) : `${text} ${link}`;
}

async function handleMessage(client, v, msg, ctx = {}) { // ctx.sent: something already went out, so a retry would repeat it
  const phoneNumberId = client.phone_number_id; const contact = msg.from;
  const profileName = (v.contacts && v.contacts[0] && v.contacts[0].profile && v.contacts[0].profile.name) || null;
  const [[sess], [prev], busy] = await Promise.all([
    L.db(`sessions?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&select=state&limit=1`),
    L.db(`leads?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&select=name,details,status,source,marketing_opt_in&limit=1`),
    L.busySlots(client.id, (client.config || {}).time_zone),
  ]);
  const state0 = sess ? sess.state : BotBhai.newState();
  // A285: a finished booking form arrives as nfm_reply; its answers replay through the same chat steps
  let form = msg.type === "interactive" && msg.interactive && msg.interactive.type === "nfm_reply" ? Flow.answers((msg.interactive.nfm_reply || {}).response_json) : null;
  if (form) { const t = Flow.readToken(form.token, process.env.WA_APP_SECRET, Date.now(), contact); if (!t || t.clientId !== String(client.id)) form = null; }
  let text = form ? form.texts[4] : textOf(msg);
  if (msg.type === "audio") text = (await transcribe(msg.audio.id)) || "";
  if (contact === client.owner_whatsapp && state0.dayclose) {
    if (await closeTheDay(client, state0, text, ctx)) return;
    if (!state0.dayclose.shown) { // the 9 PM list went out as a template (24 h window closed): show the numbered list now
      ctx.sent = true;
      await L.sendText(phoneNumberId, contact, state0.dayclose.text);
      const next = Object.assign({}, state0, { dayclose: Object.assign({}, state0.dayclose, { shown: true }) });
      await L.db("sessions?on_conflict=client_id,contact", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: { client_id: client.id, contact, state: next, updated_at: new Date().toISOString() } });
      return;
    }
  }
  if (!text) {
    ctx.sent = true;
    if (!state0.optedOut) await L.sendText(phoneNumberId, contact, "Sorry, I can read text and voice notes only 🙏 Reply *menu* to see options.").catch(() => {});
    return;
  }
  // "known" = a name the customer typed in an earlier booking (not just their WhatsApp profile name)
  const known = prev && prev.details && prev.details.customer_name ? { name: prev.details.customer_name, lastService: prev.details.service || prev.details.goal } : null;
  const bot = BotBhai.createBot(client.niche, client.config);
  const cfg = client.config || {}; const detected = detectLanguage(text); const meta = { contact, profileName, source: "whatsapp", busy, known };
  // Before the engine and any model: reminder taps, "insaan se baat" / upset / STOP, then spelling (salonturn.js)
  const turn = form ? { text } : Turn.prepare(bot, state0, msg, text, { contact, detected });
  const lang0 = Turn.langFor(text, detected, state0);
  // One person can't use up the free AI for every salon: after 60 messages in an hour the rules answer alone, in English.
  const aiLeft = await L.rateHit(`ai:${client.id}:${contact}`, 3600, 60);
  let out = form ? Flow.replay(bot, BotBhai.newState, form.texts, { contact, profileName, source: "whatsapp", busy }, { lang: state0.lang, lead: state0.lead })
    : turn.final ? turn.final : turn.guard ? Turn.handOver(bot, state0, turn.guard, meta, cfg, lang0, Turn.WHY[turn.guard]) : bot.handle(state0, turn.text, meta);
  if (!form && !turn.final && !turn.guard) out = Turn.afterEngine(bot, aiLeft ? await AI.aiRescue(bot, out, meta, client, { ask: exports.ask }) : out, meta, cfg, lang0); // A87
  const final = !!(turn.final || turn.guard || out.final); // already in the customer's language: no rewording or translation

  // Calendar first: if someone grabbed the slot a millisecond ago, offer the rest instead of a false confirmation
  if (!(await L.applyCalendarEvents(client, contact, out.events, "whatsapp"))) {
    const back = bot.slotTaken(out.state, busy);
    out = Object.assign({}, out, { replies: back.replies, state: back.state, events: out.events.filter((e) => e.type !== "booking" && e.type !== "notify_owner") });
    out.lead = Object.assign({}, out.lead, { status: back.state.lead.status, slot: undefined });
  }

  // Human touch: persona, greeting, variety, empathy, then the customer's language
  const lang = detected !== "en" ? detected : (state0.lang || "en");
  out.state.lang = lang;
  const h = final ? { replies: out.replies, handoff: false } : humanize(out.replies, { setup: client.niche, business: cfg.business || client.name, persona: cfg.persona, firstContact: !sess, userText: text, contact, turn: out.state.turns, nowMs: Date.now() });
  const replies = final ? h.replies : await mirrorLanguage(h.replies, aiLeft ? lang : "en", { apiKey: process.env.GROQ_API_KEY, router: { url: process.env.LLM_ROUTER_URL, key: process.env.LLM_ROUTER_KEY } }); // A120 fallback
  replies.push(...(await Turn.record(client, contact, out, Turn.langFor(text, detected, out.state)))); // opt-in notice + consent, outcomes, freed slots
  if (h.handoff && !out.state.minor) { // complaint: a person takes over this chat for 2 hours
    out.state.humanUntil = new Date(Date.now() + ((cfg.handoff_hours || 2) * 3.6e6)).toISOString();
    out.events.push({ type: "handoff", text: `⚠️ Unhappy customer ${profileName || contact}: "${text.slice(0, 160)}" — bot paused for this chat; please reply personally.` });
  }

  ctx.sent = true;
  if (replies.length) await typing(phoneNumberId, msg.id);
  let budget = 4000; // stay well inside Meta's webhook timeout
  for (const r of replies) { const d = Math.min(typingDelayMs(r.text), budget); budget -= d; await sleep(d); await L.sendReply(phoneNumberId, contact, Object.assign({ lang: Turn.langFor(text, detected, out.state) }, r)).catch(async (e) => { console.error("send", e.message); await L.logError(client.id, "whatsapp send", e); await L.opsAlert("whatsapp send", e); }); }
  // A285: when a chat booking starts, also offer the one-screen form (chat question stays as the fallback)
  if (!form && cfg.flow_id && process.env.WA_APP_SECRET && state0.step === -1 && out.state.step === 0 && Flow.supports(bot.config))
    await L.graph(`${phoneNumberId}/messages`, { method: "POST", body: Flow.message(contact, { flowId: cfg.flow_id, token: Flow.makeToken(String(client.id), contact, process.env.WA_APP_SECRET, Date.now()), text: cfg.flow_text, cta: cfg.flow_cta }) }).catch((e) => console.error("flow send", e.message));
  if (out.events.some((e) => e.type === "booking")) { const card = L.cardUrl(client, `${client.niche}-booking_confirmed.png`); if (card) await L.sendImage(phoneNumberId, contact, card, "").catch(() => {}); }
  if (msg.type === "audio" && cfg.voice_replies && process.env.VOICE_SERVER_URL && process.env.VOICE_SERVER_KEY && replies.length)
    fetch(`${process.env.VOICE_SERVER_URL}/voicenote`, { method: "POST", headers: { "Content-Type": "application/json", "X-BotBhai-Key": process.env.VOICE_SERVER_KEY }, body: JSON.stringify({ phone_number_id: phoneNumberId, to: contact, text: replies.map((r) => r.text).join("\n"), lang, setup: client.niche }), signal: AbortSignal.timeout(8000) }).catch(() => {});

  for (const e of out.events) {
    if (e.type === "handoff") e.text += await Turn.transcript(client, contact, text); // the owner reads the chat, not "call them back"
    if (["notify_owner", "handoff", "forward_to_owner"].includes(e.type)) await L.alertOwner(client, e.type === "handoff" ? inboxHint(e.text) : e.text);
    if (e.type === "handoff") await Push.handoff(client, contact, e.text); // A134: owner app on the home screen
    if (e.type === "opt_out") await L.db(`members?client_id=eq.${client.id}&phone=eq.${L.enc(contact)}`, { method: "PATCH", prefer: "return=minimal", body: { opted_out: true } }).catch(() => {});
  }
  await Promise.all([
    // Inbox columns (A04): assigned_to and notes are left out on purpose, so a new message never wipes them.
    L.db("sessions?on_conflict=client_id,contact", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: Object.assign(
      { client_id: client.id, contact, state: out.state, updated_at: new Date().toISOString(), last_inbound_at: new Date().toISOString() }, L.inboxStatus(out.state)) }),
    out.state.minor ? L.forgetMinor(client, contact) : out.lead ? L.saveLead(client, contact, Object.assign({}, out.lead, { lang: Turn.langFor(text, detected, out.state) }), prev) : null, // A351; lang picks the reminder template
    !out.state.minor && L.db("messages", { method: "POST", prefer: "return=minimal", body: [{ client_id: client.id, contact, direction: "in", author: "customer", body: text }, ...replies.map((r) => ({ client_id: client.id, contact, direction: "out", author: AI.authorOf(out), body: r.text }))] }),
  ]);
}

exports.handler = async (event) => {
  if (event.httpMethod === "GET") { // Meta verifies the webhook once
    return L.metaHandshake(event.queryStringParameters || {});
  }
  if (event.httpMethod !== "POST") return L.json(405, { error: "method" });
  if (!WA.verify(event, validSignature)) return L.json(401, { error: "bad signature" }); // each provider's own check; all fail closed
  let body;
  try {
    body = WA.inbound(event); // always the Meta shape, whichever provider delivered it
  } catch (e) {
    return L.json(400, { error: "bad json" });
  }
  let retry = false;
  for (const entry of body.entry || []) for (const change of entry.changes || []) {
    const v = change.value || {}; const pnid = v.metadata && v.metadata.phone_number_id;
    for (const msg of v.messages || []) {
      let client = null; let marked = false; const ctx = { sent: false };
      try {
        if (IGNORE.has(msg.type)) continue;                       // 👍 reactions etc. never get a bot reply
        if (!(await L.firstTime(msg.id))) continue;               // Meta retry → already handled
        marked = true;
        [client] = await L.db(`clients?phone_number_id=eq.${L.enc(pnid)}&active=eq.true&select=*&limit=1`);
        if (!client) { console.warn("no client for", pnid); continue; }
        await handleMessage(client, v, msg, ctx);
      } catch (err) {
        console.error(err); if (client) await L.logError(client.id, "whatsapp", err); await L.opsAlert("whatsapp", err);
        if (!ctx.sent) { retry = true; if (marked) await L.forgetProcessed(msg.id); } // nothing went out yet: let Meta send it again
      }
    }
    if ((v.statuses || []).length) { // A287 cost meter: Meta's pricing object per delivered message
      await Turn.reminderStatuses(v.statuses); // reminder results for the owner view (never throws)
      try {
        const [client] = await L.db(`clients?phone_number_id=eq.${L.enc(pnid)}&select=id&limit=1`);
        const rows = client ? v.statuses.slice(0, 100).map((s) => Cost.chargeFromStatus(s, client.id)).filter(Boolean) : [];
        if (rows.length) await L.db("wa_charges?on_conflict=wamid", { method: "POST", prefer: "resolution=ignore-duplicates,return=minimal", body: rows });
      } catch (err) { console.error("wa_charges", err.message); } // a missed cost row must never break the webhook
    }
  }
  if (retry) return L.json(500, { error: "retry" }); // a message failed before any reply: Meta retries it (handled ones are skipped)
  return WA.ack(L.json(200, { ok: true })); // 200 fast, or Meta retries (Twilio gets an empty TwiML reply)
};
exports._textOf = textOf;
exports.ask = null; // tests inject a fake model here
exports._inboxHint = inboxHint;
