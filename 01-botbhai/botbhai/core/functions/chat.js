// Website chat widget + browser voice agent backend: POST /.netlify/functions/chat
// body: { client: "<client uuid>", visitor: "<random id>", text: "hi", source?: "voice", turnstile?: "<token>" }
//   → { replies: [...] }, or { replies, check: { sitekey } } when a booking needs the Turnstile check first (A50).
// Same engine, same calendar (capacity lock) and same leads table as WhatsApp.
const { BotBhai } = require("../../setups/index.js");
const L = require("./_lib.js");
const Push = require("./push.js");
const { humanize, detectLanguage, mirrorLanguage } = require("../humanize.js");
const AI = require("../aiask.js");

async function handle(event) {
  if (event.httpMethod === "OPTIONS") return { statusCode: 204, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Content-Type" } };
  if (event.httpMethod !== "POST") return L.json(405, { error: "method" });
  let input; try { input = JSON.parse(event.body || "{}"); } catch (e) { return L.json(400, { error: "bad json" }); }
  const { client: clientId, visitor, text, source } = input;
  const lang = ["en", "te", "hi"].includes(input.lang) ? input.lang : undefined; // A73: the page's language button
  if (!/^[0-9a-f-]{36}$/.test(clientId || "") || !/^[\w-]{6,64}$/.test(visitor || "") || typeof text !== "string" || !text.trim()) return L.json(400, { error: "bad input" });
  if (text.length > 500) return L.json(200, { replies: [{ text: "That's a long message 🙏 Please send it in shorter parts, one question at a time." }] });

  // Anyone on the internet can call this, so cap traffic per visitor and per IP before touching the calendar.
  const ip = L.clientIp(event, "unknown");
  const [okVisitor, okIp] = await Promise.all([
    L.rateHit(`chat:v:${clientId}:${visitor}`, 600, 30),   // 30 messages per visitor per 10 minutes
    L.rateHit(`chat:ip:${clientId}:${ip}`, 600, 120),       // 120 per IP per 10 minutes (shared Wi-Fi friendly)
  ]);
  if (!okVisitor || !okIp) return L.json(429, { error: "slow down", replies: [{ text: "You're sending messages very fast. Please wait a few minutes, or message us on WhatsApp." }] });
  const [client] = await L.db(`clients?id=eq.${clientId}&active=eq.true&select=*&limit=1`);
  if (!client) return L.json(404, { error: "unknown client" });
  const contact = "web:" + visitor; const src = source === "voice" ? "voice" : "web";
  const [[sess], [prev], busy] = await Promise.all([
    L.db(`sessions?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&select=state&limit=1`),
    L.db(`leads?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&select=name,details,status,source,marketing_opt_in&limit=1`),
    L.busySlots(client.id),
  ]);
  // 5 languages (Akhil, 5 Nov 2026): English, Telugu, Hindi, Tenglish, Hinglish. Script Telugu/Hindi use the engine's own
  // wording; Tenglish/Hinglish (Latin letters) are mirrored by the free model, like on Telegram and WhatsApp.
  const state0 = sess ? sess.state : BotBhai.newState();
  const detected = detectLanguage(text);
  const mirror = ["te-latn", "hi-latn"].includes(detected) ? detected : (detected === "en" && !lang && ["te-latn", "hi-latn"].includes(state0.lang) ? state0.lang : null);
  const engLang = lang || (["te", "hi"].includes(detected) ? detected : undefined);
  const bot = BotBhai.createBot(client.niche, client.config);
  let out = bot.handle(state0, text, { contact, source: src, busy, lang: engLang });
  out = await AI.aiRescue(bot, out, { contact, source: src, busy, lang: engLang }, client, { ask: exports.ask }); // A87
  out.state.lang = mirror || engLang || detected;
  // A booking is only saved after a Cloudflare Turnstile check (A50). Nothing is written otherwise, so when the page
  // resends the same message with a token, the engine replays the same booking from the same state.
  if (out.events.some((e) => e.type === "booking")) {
    const t = await L.turnstileOk(input.turnstile, ip, exports.siteverify); // tests inject a fake verifier
    if (!t.ok && t.setup === false) return L.json(200, { replies: [{ text: "Online booking is paused for a moment. Please message us on WhatsApp to book." }] });
    if (!t.ok) return L.json(200, { replies: [{ text: "Your slot is not booked yet. Tap the box below to show you're not a robot." }], check: { sitekey: t.sitekey } });
  }
  // One open booking per website visitor: a second booking moves the first one instead of taking another slot.
  if (out.events.some((e) => e.type === "booking" && !e.replaces)) {
    const [mine] = await L.db(`bookings?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&status=eq.confirmed&date_iso=gte.${L.istTodayIso()}&select=date_iso,slot&limit=1`);
    if (mine) out.events = out.events.map((e) => (e.type === "booking" && !e.replaces ? Object.assign({}, e, { replaces: mine }) : e));
  }
  if (!(await L.applyCalendarEvents(client, contact, out.events, src))) {
    const back = bot.slotTaken(out.state, busy);
    out = Object.assign({}, out, { replies: back.replies, state: back.state, events: [] });
    out.lead = Object.assign({}, out.lead, { status: back.state.lead.status });
  }
  const cfg = client.config || {};
  const h = humanize(out.replies, { setup: client.niche, business: cfg.business || client.name, persona: cfg.persona, firstContact: !sess, userText: text, contact, turn: out.state.turns, nowMs: Date.now() });
  // The visitor was just told a person is coming (a complaint): now somebody really hears of it.
  if (h.handoff && !out.state.minor && !out.events.some((e) => e.type === "handoff")) out.events.push({ type: "handoff", text: `⚠️ Unhappy visitor: "${text.slice(0, 160)}"` });
  for (const e of out.events) if (["notify_owner", "handoff", "forward_to_owner"].includes(e.type)) {
    if (await L.rateHit(`chat:alert:${client.id}:${visitor}`, 3600, 3)) { // max 3 owner alerts per visitor per hour
      await L.alertOwner(client, e.text + " (website)");
      if (e.type === "handoff") await Push.handoff(client, contact, e.text); // A134 owner app push
    }
  }
  await Promise.all([
    L.db("sessions?on_conflict=client_id,contact", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: { client_id: client.id, contact, state: out.state, updated_at: new Date().toISOString() } }),
    out.state.minor ? L.forgetMinor(client, contact) : L.saveLead(client, contact, out.lead, prev), // A351
  ]);
  const replies = mirror ? await mirrorLanguage(h.replies, mirror, { apiKey: process.env.GROQ_API_KEY, router: { url: process.env.LLM_ROUTER_URL, key: process.env.LLM_ROUTER_KEY } }) : h.replies;
  // A87: website chats are logged like WhatsApp, so the owner sees them (and every AI answer) in the inbox.
  if (!out.state.minor) await L.db("messages", { method: "POST", prefer: "return=minimal", body: [{ client_id: client.id, contact, direction: "in", author: "customer", body: text },
    ...replies.map((r) => ({ client_id: client.id, contact, direction: "out", author: AI.authorOf(out), body: r.text }))] }).catch(() => {});
  return L.json(200, { replies });
}

// Database, engine or model failure: a polite reply in the visitor's language (page.js shows `replies`), one ops alert,
// and nothing internal in the body (audit 13 Dec 2026: before this the visitor got a raw 502 and Akhil heard nothing).
const DOWN = { // proof-read by a Telugu and a Hindi speaker before go-live (same queue as K188)
  en: "Sorry, our chat has a problem right now. Please try again in a few minutes, or call or WhatsApp us directly.",
  te: "క్షమించండి, మా చాట్‌లో ఇప్పుడు సమస్య ఉంది. కొన్ని నిమిషాల తర్వాత మళ్ళీ ప్రయత్నించండి, లేదా మాకు నేరుగా కాల్ లేదా WhatsApp చేయండి.",
  hi: "माफ़ कीजिए, हमारी चैट में अभी दिक्कत है। कुछ मिनट बाद फिर कोशिश करें, या हमें सीधे कॉल या WhatsApp करें।",
};
exports.handler = async (event) => {
  try { return await handle(event); } catch (err) {
    console.error("chat", String((err && err.message) || err).slice(0, 120)); // status + table only (L.db never logs the body)
    await L.opsAlert("chat", err);
    let lang = "en";
    try { const b = JSON.parse(event.body || "{}"); const d = ["te", "hi"].includes(b.lang) ? b.lang : detectLanguage(String(b.text || "")); if (DOWN[d]) lang = d; } catch (e) { /* keep en */ }
    return L.json(503, { error: "unavailable", replies: [{ text: DOWN[lang] }] });
  }
};
exports.ask = null; // tests inject a fake model here
