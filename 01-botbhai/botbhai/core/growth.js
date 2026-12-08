/*
 * A155 BotBhai growth agents (pure functions, no network). Design: docs/growth-agents.md.
 *   1. canMessage   consent gate for every outbound growth message (STOP, recorded consent, 24 h window, polite hours, 2/month marketing cap)
 *   2. leadFollowups new-customer agent: ad lead follow-up (instant, day 1, day 3, then stop)
 *   3. text         the messages in English, Telugu, Hindi, Tenglish, Hinglish (review ask: no reward, no "if happy" filter)
 *   4. postChecks / approvePost / publishable  social media agent: nothing is posted without the owner's OK on that exact text
 *   5. ownerInbox   one queue of what needs the owner (posts to approve, hot leads, held messages); idea from Chatwoot (MIT), no code copied
 * Review asks + referral timing stay in automations.js dueReminders (completed visits only, M10).
 */
"use strict";
const H = 3.6e6, D = 24 * H;
const PURPOSES = ["lead_followup", "review", "referral", "winback", "offer"];
const MARKETING = new Set(["referral", "winback", "offer"]);
const LANGS = ["en", "te", "hi", "tenglish", "hinglish"];
// Our own politeness rule (not a legal limit): proactive messages 10:00–20:00 IST; a customer who wrote in the last 30 min may be answered.
const POLITE = { from: 10, to: 20 }, JUST_WROTE = 30 * 60000, MONTH_CAP = 2;

const istHour = (ms) => new Date(ms + 330 * 60000).getUTCHours();
const isObj = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
const num = (x) => (Number.isFinite(x) ? x : 0);

function canMessage(c, purpose, nowMs) {
  if (!PURPOSES.includes(purpose)) return { ok: false, reason: "unknown_purpose" };
  if (!isObj(c)) return { ok: false, reason: "bad_contact" };
  if (c.optedOut === true) return { ok: false, reason: "opted_out" };
  const k = c.consent;
  if (!isObj(k) || k.whatsapp !== true || typeof k.source !== "string" || !k.source || !Number.isFinite(k.at)) return { ok: false, reason: "no_consent" };
  if (MARKETING.has(purpose)) {
    const m = c.marketing;
    if (!isObj(m) || m.optIn !== true) return { ok: false, reason: "no_marketing_optin" };
    const recent = (Array.isArray(m.sent) ? m.sent : []).filter((s) => Number.isFinite(s) && nowMs - s < 30 * D);
    if (recent.length >= MONTH_CAP) return { ok: false, reason: "monthly_cap" };
  }
  const since = nowMs - num(c.lastInboundMs);
  const h = istHour(nowMs);
  if ((h < POLITE.from || h >= POLITE.to) && since > JUST_WROTE) return { ok: false, reason: "quiet_hours" };
  return { ok: true, via: since < D ? "session" : "template" };
}

/** Ad lead follow-up keys due now. Caller still runs canMessage before sending. */
function leadFollowups(l, nowMs) {
  if (!isObj(l) || l.optedOut === true || !Number.isFinite(l.createdMs)) return [];
  if (["booked", "lost", "opted_out", "customer"].includes(l.status)) return [];
  if (num(l.lastInboundMs) > l.createdMs) return []; // they replied: a human or the chat bot takes over
  const sent = isObj(l.followups) ? l.followups : {}, age = nowMs - l.createdMs;
  if (age >= 0 && age <= H && !sent.instant) return ["instant"];
  if (age >= D && age < 2 * D && !sent.day1) return ["day1"];
  if (age >= 3 * D && age < 4 * D && !sent.day3) return ["day3"];
  return [];
}

const T = {
  instant: {
    en: "Hi {name}, thanks for your interest in {business}! What would you like to know? Reply here any time.",
    te: "నమస్తే {name}, {business} పై ఆసక్తి చూపినందుకు ధన్యవాదాలు! మీకు ఏం తెలుసుకోవాలి? ఇక్కడే రిప్లై చేయండి.",
    hi: "नमस्ते {name}, {business} में रुचि के लिए धन्यवाद! आप क्या जानना चाहेंगे? यहीं जवाब दीजिए.",
    tenglish: "Namaste {name}, {business} meeda interest chupinanduku thanks! Meeku emi telusukovali? Ikkade reply cheyandi.",
    hinglish: "Namaste {name}, {business} mein interest ke liye thanks! Aap kya jaanna chahenge? Yahin reply kijiye.",
  },
  day1: {
    en: "Hi {name}, {business} here. Shall I book a time for you? Reply with a day. Reply STOP to stop messages.",
    te: "నమస్తే {name}, {business} నుండి. మీకు టైమ్ బుక్ చేయమంటారా? ఒక రోజు పంపండి. మెసేజ్‌లు ఆపాలంటే STOP పంపండి.",
    hi: "नमस्ते {name}, {business} से. क्या आपके लिए समय बुक कर दूँ? कोई दिन भेजिए. मैसेज रोकने के लिए STOP भेजें.",
    tenglish: "Namaste {name}, {business} nundi. Meeku time book cheyamantara? Oka day pampandi. Messages aapalante STOP pampandi.",
    hinglish: "Namaste {name}, {business} se. Kya aapke liye time book kar doon? Koi din bhejiye. Messages rokne ke liye STOP bhejiye.",
  },
  day3: {
    en: "Last note from {business}: if you still want to visit, just reply and we'll fix a time. Reply STOP and we won't message again.",
    te: "{business} నుండి చివరి మెసేజ్: ఇంకా రావాలనుకుంటే రిప్లై చేయండి, టైమ్ ఫిక్స్ చేస్తాం. STOP పంపితే మళ్లీ మెసేజ్ చేయం.",
    hi: "{business} से आख़िरी संदेश: अगर अब भी आना चाहें तो जवाब दीजिए, हम समय तय कर देंगे. STOP भेजें तो दोबारा संदेश नहीं आएगा.",
    tenglish: "{business} nundi last message: inka ravalanukunte reply cheyandi, time fix chestam. STOP pampite malli message cheyam.",
    hinglish: "{business} se last message: agar abhi bhi aana chahen to reply kijiye, hum time fix kar denge. STOP bhejiye to dobara message nahi aayega.",
  },
  referral: {
    en: "Thanks for choosing {business}! Know someone who'd like us? Share code {code}. Reply STOP to stop offers.",
    te: "{business} ని ఎంచుకున్నందుకు ధన్యవాదాలు! మీ స్నేహితులకు కోడ్ {code} షేర్ చేయండి. ఆఫర్లు ఆపాలంటే STOP పంపండి.",
    hi: "{business} चुनने के लिए धन्यवाद! किसी दोस्त को पसंद आएगा? कोड {code} शेयर कीजिए. ऑफ़र रोकने के लिए STOP भेजें.",
    tenglish: "{business} ni enchukunnanduku thanks! Mee friends ki code {code} share cheyandi. Offers aapalante STOP pampandi.",
    hinglish: "{business} chunne ke liye thanks! Kisi dost ko pasand aayega? Code {code} share kijiye. Offers rokne ke liye STOP bhejiye.",
  },
  review: {
    en: "Thank you for visiting {business}. Could you share your honest review here? {link}",
    te: "{business} కి వచ్చినందుకు ధన్యవాదాలు. మీ నిజమైన అభిప్రాయం ఇక్కడ రాయగలరా? {link}",
    hi: "{business} आने के लिए धन्यवाद. क्या आप यहाँ अपना सच्चा रिव्यू लिख सकते हैं? {link}",
    tenglish: "{business} ki vachinanduku thanks. Mee honest review ikkada rayagalara? {link}",
    hinglish: "{business} aane ke liye thanks. Kya aap yahan apna honest review likh sakte hain? {link}",
  },
};
function text(key, lang, vars) {
  const set = T[key]; if (!set) return "";
  const v = isObj(vars) ? vars : {};
  return (set[lang] || set.en).replace(/\{(\w+)\}/g, (_, k) => String(v[k] == null ? "" : v[k]).slice(0, 80)).replace(/\s+([,!.?])/g, "$1").replace(/  +/g, " ");
}

// ---------- social media agent
const RERA_NO = /RERA[^\n]{0,25}?\b(No\.?|Number|Reg(istration)?\.?)\s*[:\-#]?\s*[A-Z0-9][A-Z0-9\/\-]{5,}/i;
const HEALTH = /(lose|loss of)\s+\d+\s*kg|guarantee|100\s*%\s*result|cure[sd]?\b|permanent(ly)?\s+(fat|weight)/i;
function postChecks(p) {
  const blocked = [], cap = isObj(p) && typeof p.caption === "string" ? p.caption.trim() : "";
  if (!cap) blocked.push("empty");
  if (cap.length > 2200) blocked.push("too_long"); // Instagram caption limit
  if (isObj(p) && p.vertical === "real_estate" && cap && !RERA_NO.test(cap)) blocked.push("rera_number_missing"); // RERA Act 2016 s.11(2)
  if (isObj(p) && p.vertical === "gym" && HEALTH.test(cap)) blocked.push("health_claim"); // ASCI: no unproven health promises
  return { blocked };
}
function hash(p) { // FNV-1a over what the owner saw
  let h = 0x811c9dc5; const s = `${p.caption}\u0000${p.media || ""}`;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(16);
}
function approvePost(p, who, nowMs) {
  if (!/^(owner|staff):\S+$/.test(String(who || ""))) throw new Error("only the owner or staff can approve a post");
  const c = postChecks(p); if (c.blocked.length) throw new Error("post held: " + c.blocked.join(", "));
  return Object.assign({}, p, { state: "approved", approvedBy: who, approvedAt: nowMs, approvedHash: hash(p) });
}
function publishable(p) {
  if (!isObj(p) || p.state !== "approved" || !p.approvedBy) return { ok: false, reason: "needs_owner_ok" };
  if (p.approvedHash !== hash(p)) return { ok: false, reason: "changed_after_approval" };
  if (postChecks(p).blocked.length) return { ok: false, reason: "held" };
  return { ok: true };
}

// ---------- owner growth inbox
function ownerInbox(rows) {
  const items = (Array.isArray(rows) ? rows : []).filter((r) => isObj(r) && (
    (r.kind === "post" && r.state === "draft") || (r.kind === "lead" && r.status === "new" && r.hot === true) || r.kind === "blocked"));
  items.sort((a, b) => num(b.at) - num(a.at));
  return {
    counts: { approve: items.filter((r) => r.kind === "post").length, hot_leads: items.filter((r) => r.kind === "lead").length, held: items.filter((r) => r.kind === "blocked").length },
    items,
  };
}

module.exports = { PURPOSES, LANGS, canMessage, leadFollowups, text, postChecks, approvePost, publishable, ownerInbox };
