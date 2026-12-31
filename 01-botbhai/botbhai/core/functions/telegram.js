// A130: BotBhai on Telegram (official Bot API, free). Akhil 30 Oct 2026: WhatsApp's test number is blocked, so the
// pilot runs on Telegram + the website chat. Same engine, calendar lock, leads, inbox and humanize layer as WhatsApp.
//
// POST /.netlify/functions/telegram?client=<client uuid>   (Telegram webhook, set once with setWebhook + secret_token)
// Env (set by Akhil in Netlify, never in code): TELEGRAM_BOT_TOKEN (from @BotFather), TELEGRAM_WEBHOOK_SECRET (any long random text).
// Owner alerts go to the owner's Telegram chat when client.config.owner_telegram_chat_id is set (the owner sends /owner <code> once).
const crypto = require("crypto");
const { BotBhai } = require("../../setups/index.js");
const L = require("./_lib.js");
const Push = require("./push.js");
const { humanize, detectLanguage, mirrorLanguage } = require("../humanize.js");

function sameHash(a, b) {
  const ba = Buffer.from(String(a || "")), bb = Buffer.from(String(b || ""));
  return ba.length > 0 && ba.length === bb.length && crypto.timingSafeEqual(ba, bb);
}

const API = () => `https://api.telegram.org/bot${process.env.TELEGRAM_BOT_TOKEN}`;

function validSecret(event) {
  const want = process.env.TELEGRAM_WEBHOOK_SECRET || "";
  const got = String((event.headers || {})["x-telegram-bot-api-secret-token"] || "");
  return want.length >= 16 && got.length === want.length && crypto.timingSafeEqual(Buffer.from(got), Buffer.from(want));
}

async function tg(method, body) {
  const r = await fetch(`${API()}/${method}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout(15000) });
  if (r.ok === false) throw new Error(`telegram ${method} ${r.status}`);
  return r.json();
}

// Buttons carry the option TEXT (≤ 64 bytes, Telegram's callback limit), so a tap means exactly what the customer saw.
function keyboard(options) {
  const opts = (options || []).filter((o) => Buffer.byteLength(o) <= 62).slice(0, 10);
  if (!opts.length) return undefined;
  return { inline_keyboard: opts.map((o) => [{ text: o.slice(0, 64), callback_data: "t:" + o }]) };
}
// WhatsApp-style *bold* → Telegram HTML (safe: everything else is escaped, so stray * or _ never breaks a send).
const toHtml = (t) => String(t).slice(0, 3800).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\*([^*\n]+)\*/g, "<b>$1</b>");
const sendReply = (chatId, r) => tg("sendMessage", { chat_id: chatId, text: toHtml(r.text), parse_mode: "HTML", reply_markup: keyboard(r.options) });

async function alertOwner(client, text) {
  const ownerChat = client.config && client.config.owner_telegram_chat_id;
  if (ownerChat) return tg("sendMessage", { chat_id: ownerChat, text: String(text).slice(0, 4096) }).catch((e) => console.error("owner alert", e.message));
  return L.alertOwner(client, text); // falls back to WhatsApp when the client has it
}

// One update in, replies out. Returns the replies (tests read them).
async function handleUpdate(client, update, ctx = {}) { // ctx.sent: something already went out, so a retry would repeat it
  const cb = update.callback_query;
  const msg = update.message || (cb && cb.message);
  if (!msg || !msg.chat || msg.chat.type !== "private") return []; // no groups: one customer per chat
  const chatId = msg.chat.id; const contact = "tg:" + chatId;
  const text = String(cb ? String(cb.data || "").replace(/^t:/, "") : msg.text || "").trim().slice(0, 500);
  if (cb) await tg("answerCallbackQuery", { callback_query_id: cb.id }).catch(() => {});
  const cfg = client.config || {};

  // Owner links their Telegram once: "/owner <dashboard token's first 8 characters>". Never shown to customers.
  const own = /^\/owner\s+(\S{8})$/.exec(text);
  // Hacker checklist 12 Dec 2026: the code is 8 hex characters, so guesses are capped (5 an hour per chat, 20 an hour per business).
  if (own && client.owner_code_hash && !((await L.rateHit(`tgowner:${chatId}`, 3600, 5)) && (await L.rateHit(`tgowner-c:${client.id}`, 3600, 20)))) {
    ctx.sent = true;
    await tg("sendMessage", { chat_id: chatId, text: "Too many tries. Please wait an hour, or ask Kalpa Labs for help." }).catch(() => {});
    return [];
  }
  if (own && client.owner_code_hash && sameHash(L.keyHash(own[1].toLowerCase()), client.owner_code_hash)) {
    // Row 129 (2FA code replay, Akhil's 18 Dec 2026 pen-test reel): a code that already linked one chat can't move the
    // alerts to another chat. Anyone who saw "/owner <code>" once could otherwise take the owner's lead alerts later.
    // A new dashboard key (admin revoke + reissue) makes a new code, which links once.
    if (cfg.owner_code_used === client.owner_code_hash && cfg.owner_telegram_chat_id && cfg.owner_telegram_chat_id !== chatId) {
      ctx.sent = true;
      await tg("sendMessage", { chat_id: chatId, text: "This code was already used. To move owner alerts to this chat, ask Kalpa Labs for a new dashboard key." }).catch(() => {});
      await tg("sendMessage", { chat_id: cfg.owner_telegram_chat_id, text: "⚠️ Someone tried to move this business's owner alerts to another Telegram chat with your old code. Nothing changed. If it wasn't you, ask Kalpa Labs for a new dashboard key." }).catch(() => {});
      return [];
    }
    await L.db(`clients?id=eq.${client.id}`, { method: "PATCH", prefer: "return=minimal", body: { config: Object.assign({}, cfg, { owner_telegram_chat_id: chatId, owner_code_used: client.owner_code_hash }) } });
    ctx.sent = true;
    await tg("sendMessage", { chat_id: chatId, text: "Done ✅ Owner alerts for this business will now come to this chat." });
    return [];
  }
  if (!text) { ctx.sent = true; await tg("sendMessage", { chat_id: chatId, text: "Sorry, I can read text messages only 🙏 Type *menu* to see options." }).catch(() => {}); return []; }
  const input = text === "/start" ? "hi" : text;

  const profileName = [msg.chat.first_name, msg.chat.last_name].filter(Boolean).join(" ") || null;
  const [[sess], [prev], busy] = await Promise.all([
    L.db(`sessions?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&select=state&limit=1`),
    L.db(`leads?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&select=name,details,status,source,marketing_opt_in&limit=1`),
    L.busySlots(client.id),
  ]);
  const state0 = sess ? sess.state : BotBhai.newState();
  const known = prev && prev.details && prev.details.customer_name ? { name: prev.details.customer_name, lastService: prev.details.service || prev.details.goal } : null;
  const bot = BotBhai.createBot(client.niche, cfg);
  let out = bot.handle(state0, input, { contact, profileName, source: "telegram", busy, known });
  if (!(await L.applyCalendarEvents(client, contact, out.events, "telegram"))) { // someone took the slot a moment ago
    const back = bot.slotTaken(out.state, busy);
    out = Object.assign({}, out, { replies: back.replies, state: back.state, events: out.events.filter((e) => e.type !== "booking" && e.type !== "notify_owner") });
    out.lead = Object.assign({}, out.lead, { status: back.state.lead.status, slot: undefined });
  }
  const detected = detectLanguage(input);
  const lang = detected !== "en" ? detected : (state0.lang || "en");
  out.state.lang = lang;
  const h = humanize(out.replies, { setup: client.niche, business: cfg.business || client.name, persona: cfg.persona, firstContact: !sess, userText: input, contact, turn: out.state.turns, nowMs: Date.now() });
  // One person can't use up the free AI for every salon: after 60 messages in an hour the rules answer alone, in English.
  const aiLeft = await L.rateHit(`ai:${client.id}:${contact}`, 3600, 60);
  const replies = await mirrorLanguage(h.replies, aiLeft ? lang : "en", { apiKey: process.env.GROQ_API_KEY, router: { url: process.env.LLM_ROUTER_URL, key: process.env.LLM_ROUTER_KEY } });
  if (h.handoff && !out.state.minor) {
    out.state.humanUntil = new Date(Date.now() + ((cfg.handoff_hours || 2) * 3.6e6)).toISOString();
    out.events.push({ type: "handoff", text: `⚠️ Unhappy customer ${profileName || contact} on Telegram: "${input.slice(0, 160)}" — bot paused for this chat; please reply personally.` });
  }
  ctx.sent = true;
  for (const r of replies) await sendReply(chatId, r).catch(async (e) => { console.error("send", e.message); await L.logError(client.id, "telegram send", e); await L.opsAlert("telegram send", e); }); // the customer got nothing: we must hear of it
  for (const e of out.events) if (["notify_owner", "handoff", "forward_to_owner"].includes(e.type)) await alertOwner(client, e.text + " (Telegram)");
  for (const e of out.events) if (e.type === "handoff") await Push.handoff(client, contact, e.text); // A134 owner app push
  await Promise.all([
    L.db("sessions?on_conflict=client_id,contact", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: Object.assign(
      { client_id: client.id, contact, state: out.state, updated_at: new Date().toISOString(), last_inbound_at: new Date().toISOString() }, L.inboxStatus(out.state)) }),
    out.state.minor ? L.forgetMinor(client, contact) : L.saveLead(client, contact, out.lead, prev), // A351
    !out.state.minor && L.db("messages", { method: "POST", prefer: "return=minimal", body: [{ client_id: client.id, contact, direction: "in", author: "customer", body: input }, ...replies.map((r) => ({ client_id: client.id, contact, direction: "out", author: "bot", body: r.text }))] }),
  ]);
  return replies;
}

exports.handler = async (event) => {
  if (event.httpMethod !== "POST") return L.json(405, { error: "method" });
  if (!validSecret(event)) return L.json(401, { error: "bad secret" });
  const clientId = (event.queryStringParameters || {}).client || "";
  if (!/^[0-9a-f-]{36}$/.test(clientId)) return L.json(400, { error: "client" });
  let update; try { update = JSON.parse(event.isBase64Encoded ? Buffer.from(event.body, "base64").toString() : event.body || "{}"); } catch (e) { return L.json(200, { ok: true }); }
  if (!update || typeof update !== "object" || update.update_id == null) return L.json(200, { ok: true });
  let marked = false; const ctx = { sent: false };
  try {
    if (!(await L.firstTime("tg:" + update.update_id))) return L.json(200, { ok: true }); // Telegram retry → already handled
    marked = true;
    const [client] = await L.db(`clients?id=eq.${clientId}&active=eq.true&select=*&limit=1`);
    if (client) await handleUpdate(client, update, ctx);
  } catch (err) {
    console.error(err); await L.opsAlert("telegram", err);
    if (!ctx.sent) { if (marked) await L.forgetProcessed("tg:" + update.update_id); return L.json(500, { error: "retry" }); } // nothing went out yet: Telegram sends it again
  }
  return L.json(200, { ok: true }); // 200 fast, or Telegram retries
};
exports._keyboard = keyboard;
exports._toHtml = toHtml;
