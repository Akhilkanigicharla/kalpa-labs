/*
 * BotBhai WhatsApp Flows booking form (A285, PLAN P1-M2-01) · Kalpa Labs
 * One native form instead of 4 chat turns: pick a service → a day → a time → type your name.
 * Shape follows Meta's "book-appointment" endpoint example (MIT); the logic is our own engine:
 * every list the form shows comes from replaying the same BotBhai chat steps, so the form can never
 * offer a closed day, a full slot or a service the chat would refuse. The chat steps stay as fallback.
 *
 * Facts (fetched 4 Dec 2026, developers.facebook.com/documentation/business-messaging/whatsapp/flows/ +
 * AWS End User Messaging "Dynamic Flows" + docs.360dialog.com): endpoint crypto = RSA-OAEP(SHA-256) AES key,
 * AES-128-GCM body with the 16-byte tag at the end, reply encrypted with the bit-flipped IV, base64 text;
 * HTTP 421 = cannot decrypt, 432 = bad X-Hub-Signature-256, 427 = flow token no longer valid;
 * ping → {data:{status:"active"}}; client error → {data:{acknowledged:true}}; Flow JSON 7.3 recommended,
 * data API 3.0; send as interactive type "flow", flow_message_version "3", CTA ≤ 20 chars, no emoji.
 * Pure functions only (no network): the endpoint is core/functions/flow.js, the webhook side is whatsapp.js.
 */
const crypto = require("crypto");

const SCREENS = ["CHOOSE", "DAY", "TIME", "NAME"];
const DAYS_AHEAD = 14;
const TOKEN_DAYS = 7;

// The form fits setups whose steps are: one choice list → date → slot → name (salon, gym, coaching-style).
// Real estate (purpose, BHK, budget, area) and the exam-kit quiz stay in chat.
function supports(setupCfg) {
  const f = (setupCfg && setupCfg.steps || []).map((s) => s.field);
  return !setupCfg.quiz && f.length === 4 && f[1] === "date" && f[2] === "slot" && f[3] === "name" && setupCfg.steps[0].type !== "text";
}

// Replays chat answers through the real engine. Returns the last turn with every event kept.
function replay(bot, newState, texts, ctx, start) {
  let state = Object.assign(newState(), start || {}); let out = null; const events = [];
  for (const t of texts) { out = bot.handle(state, t, ctx); state = out.state; events.push(...out.events); }
  return Object.assign({}, out, { events });
}
const lastOptions = (out) => { const r = out && out.replies && out.replies[out.replies.length - 1]; return (r && r.options) || []; };
const ddmm = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
const isoDay = (s) => typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s);
const item = (v, title) => ({ id: String(v).slice(0, 200), title: String(title || v).slice(0, 30) });
const istIso = (ms) => new Date(ms + 330 * 60000).toISOString().slice(0, 10);

function choices(bot, newState, ctx) { return lastOptions(replay(bot, newState, ["book"], ctx)); }

// Open days in the next two weeks that still have at least one free time for this choice.
function days(bot, newState, ctx, choice, nowMs) {
  const out = [];
  for (let i = 0; i < DAYS_AHEAD; i++) {
    const iso = istIso(nowMs + i * 864e5);
    const r = replay(bot, newState, ["book", choice, ddmm(iso)], ctx);
    if (r.state.data.date_iso === iso && lastOptions(r).length) out.push(item(iso, r.state.data.date));
  }
  return out;
}
function times(bot, newState, ctx, choice, iso) {
  const r = replay(bot, newState, ["book", choice, ddmm(iso)], ctx);
  return r.state.data.date_iso === iso ? lastOptions(r).map((t) => item(t)) : [];
}

/**
 * One endpoint request (already decrypted) → the screen to show. env = { bot, newState, ctx, nowMs }.
 * ctx.busy must hold the client's booked slots so full times drop out.
 */
function screenFor(req, env) {
  const { bot, newState, ctx, nowMs } = env;
  const d = req.data || {};
  if (req.action === "ping") return { data: { status: "active" } };
  if (d.error) return { data: { acknowledged: true } };
  const chooseScreen = (err) => ({ screen: "CHOOSE", data: Object.assign({ options: choices(bot, newState, ctx).map((o) => item(o)) }, err ? { error_message: err } : {}) });
  if (req.action !== "data_exchange") return chooseScreen(); // INIT and BACK start from the top
  const all = choices(bot, newState, ctx);
  if (!all.includes(d.choice)) return chooseScreen("Please pick one option.");
  if (req.screen === "CHOOSE") {
    const list = days(bot, newState, ctx, d.choice, nowMs);
    return list.length ? { screen: "DAY", data: { choice: d.choice, days: list } } : chooseScreen("No free time in the next 2 weeks. Please message us.");
  }
  if (req.screen === "DAY") {
    const list = isoDay(d.day) ? times(bot, newState, ctx, d.choice, d.day) : [];
    if (list.length) return { screen: "TIME", data: { choice: d.choice, day: d.day, times: list } };
    return { screen: "DAY", data: { choice: d.choice, days: days(bot, newState, ctx, d.choice, nowMs), error_message: "That day just filled up. Please pick another." } };
  }
  return chooseScreen();
}

// The form answers (from the webhook's nfm_reply) → the same texts a customer would type in chat.
function answers(responseJson) {
  let r; try { r = typeof responseJson === "string" ? JSON.parse(responseJson) : responseJson; } catch (e) { return null; }
  if (!r || typeof r !== "object") return null;
  const name = typeof r.name === "string" ? r.name.trim().slice(0, 60) : "";
  if (typeof r.choice !== "string" || !isoDay(r.day) || typeof r.slot !== "string" || !name) return null;
  return { token: r.flow_token, texts: ["book", r.choice.slice(0, 200), ddmm(r.day), r.slot.slice(0, 40), name] };
}

// Flow token: who the form belongs to, signed, 7-day life. The number is hashed, never sent in clear.
const hashOf = (contact) => crypto.createHash("sha256").update(String(contact)).digest("hex").slice(0, 16);
const sigOf = (body, secret) => crypto.createHmac("sha256", secret).update(body).digest("base64url").slice(0, 32);
function makeToken(clientId, contact, secret, nowMs) {
  const body = `bb1.${clientId}.${hashOf(contact)}.${nowMs + TOKEN_DAYS * 864e5}`;
  return `${body}.${sigOf(body, secret)}`;
}
function readToken(token, secret, nowMs, contact) {
  if (!secret || typeof token !== "string" || token.length > 200) return null;
  const p = token.split("."); if (p.length !== 5 || p[0] !== "bb1") return null;
  const body = p.slice(0, 4).join("."); const want = sigOf(body, secret);
  if (p[4].length !== want.length || !crypto.timingSafeEqual(Buffer.from(p[4]), Buffer.from(want))) return null;
  if (!(Number(p[3]) > nowMs)) return null;
  if (contact !== undefined && p[2] !== hashOf(contact)) return null;
  return { clientId: p[1] };
}

// Endpoint crypto (Meta's scheme, see header).
function decrypt(body, privatePem, passphrase) {
  const aesKey = crypto.privateDecrypt({ key: crypto.createPrivateKey(passphrase ? { key: privatePem, passphrase } : privatePem), padding: crypto.constants.RSA_PKCS1_OAEP_PADDING, oaepHash: "sha256" }, Buffer.from(body.encrypted_aes_key, "base64"));
  const data = Buffer.from(body.encrypted_flow_data, "base64"); const iv = Buffer.from(body.initial_vector, "base64");
  const d = crypto.createDecipheriv("aes-128-gcm", aesKey, iv); d.setAuthTag(data.subarray(-16));
  const json = JSON.parse(Buffer.concat([d.update(data.subarray(0, -16)), d.final()]).toString("utf8"));
  return { json, aesKey, iv };
}
function encrypt(obj, aesKey, iv) {
  const c = crypto.createCipheriv("aes-128-gcm", aesKey, Buffer.from(iv.map((b) => ~b & 0xff)));
  return Buffer.concat([c.update(JSON.stringify(obj), "utf8"), c.final(), c.getAuthTag()]).toString("base64");
}

// The interactive message that opens the form (sent next to the chat question, never instead of it).
function message(to, { flowId, token, text, cta }) {
  return { messaging_product: "whatsapp", recipient_type: "individual", to, type: "interactive", interactive: {
    type: "flow", body: { text: (text || "Or book in one go with the form 👇").slice(0, 1024) },
    action: { name: "flow", parameters: { flow_message_version: "3", flow_id: String(flowId), flow_token: token, flow_cta: (cta || "Book now").replace(/[^\p{L}\p{N} .,&'-]/gu, "").slice(0, 20), flow_action: "data_exchange" } } } };
}

module.exports = { SCREENS, supports, replay, screenFor, answers, makeToken, readToken, decrypt, encrypt, message, hashOf, flowJson: () => require("./flow.json") };
