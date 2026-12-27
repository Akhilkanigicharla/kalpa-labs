// Inbound AI Audio Calling & Lead-Conversion Agent (Option 1, 27 Dec 2026).
// POST /.netlify/functions/voice-call
//   { action: "turn", sessionId, transcript?, audioBase64?, mimeType?, history?, business? }
//   { action: "lead", name, phone, need, product?, bestTime?, consent: true, business?, summary? }
// Free stack: Groq Whisper STT (fallback when browser Web Speech is absent) + Groq/OpenRouter LLM + Telegram Hot Lead alert.
import Minor from "../../../../01-botbhai/botbhai/core/minor.js";
import { detectLang, SYSTEM } from "./chat.mjs";

const SITE = process.env.URL || "https://kalpalabs.dpdns.org";
const MAX_TRANSCRIPT = 500;
const MAX_AUDIO_B64 = 1_500_000; // ~1.1 MB max audio clip
const RATE_HITS = new Map();
const LEAD_HITS = new Map();
const LANG_HINT = {
  en: "Reply in natural spoken English (1-2 short sentences).",
  te: "Reply in natural spoken Telugu script (1-2 short sentences).",
  hi: "Reply in natural spoken Hindi Devanagari (1-2 short sentences).",
  "te-latn": "Reply in natural casual Tenglish using English letters (1-2 short sentences).",
  "hi-latn": "Reply in natural casual Hinglish using English letters (1-2 short sentences).",
};

const BIZ_PROFILES = {
  kalpa: "Kalpa Labs (AI assistants, Map Story, Chart Story, Exam Kits, Tab Lifeboat, Ledger Peaks FinOps).",
  salon: "BotBhai Demo Salon (haircuts, facials, bridal makeup, 10 AM-9 PM IST, instant appointment booking).",
  gym: "BotBhai Demo Gym (strength, cardio, personal training, 5 AM-10 PM IST, free 1-day trial booking).",
  realestate: "BotBhai Demo Realty (2BHK/3BHK Hyderabad flats & plots, site-visit scheduling).",
};

function json(status, body) {
  return {
    statusCode: status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
    body: JSON.stringify(body),
  };
}

function ipOf(event) {
  return String((event.headers && event.headers["x-nf-client-connection-ip"]) || "anon").trim();
}

function allowRate(map, key, maxPerWindow, windowMs) {
  const now = Date.now();
  const list = (map.get(key) || []).filter((t) => now - t < windowMs);
  if (list.length >= maxPerWindow) return false;
  list.push(now);
  map.set(key, list);
  return true;
}

export function extractLeadHints(text) {
  const s = String(text || "");
  const phoneMatch = s.match(/(?:\+?91[\s-]?)?[6-9]\d{9}\b|\+\d{10,14}\b/);
  const emailMatch = s.match(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i);
  return {
    phone: phoneMatch ? phoneMatch[0].replace(/[\s-]/g, "") : "",
    email: emailMatch ? emailMatch[0].toLowerCase() : "",
  };
}

async function transcribeGroq(audioBase64, mimeType = "audio/webm") {
  const key = process.env.GROQ_API_KEY || "";
  if (!key) return "";
  const buf = Buffer.from(audioBase64, "base64");
  const form = new FormData();
  const ext = mimeType.includes("mp4") ? "mp4" : mimeType.includes("wav") ? "wav" : "webm";
  form.append("file", new Blob([buf], { type: mimeType }), `call.${ext}`);
  form.append("model", "whisper-large-v3-turbo");
  const res = await fetch("https://api.groq.com/openai/v1/audio/transcriptions", {
    method: "POST",
    headers: { Authorization: `Bearer ${key}` },
    body: form,
    signal: AbortSignal.timeout(15000),
  });
  if (!res.ok) return "";
  const data = await res.json();
  return String(data.text || "").trim().slice(0, MAX_TRANSCRIPT);
}

async function callFreeLlm(messages) {
  const routes = [
    { key: process.env.GROQ_API_KEY, url: "https://api.groq.com/openai/v1/chat/completions", model: "qwen/qwen3.8-27b" },
    { key: process.env.GROQ_API_KEY, url: "https://api.groq.com/openai/v1/chat/completions", model: "openai/gpt-oss-20b" },
    { key: process.env.OPENROUTER_API_KEY, url: "https://openrouter.ai/api/v1/chat/completions", model: "z-ai/glm-5.3:free" },
  ];
  for (const r of routes) {
    if (!r.key) continue;
    try {
      const res = await fetch(r.url, {
        method: "POST",
        headers: { Authorization: `Bearer ${r.key}`, "Content-Type": "application/json" },
        body: JSON.stringify({ model: r.model, messages, max_tokens: 180, temperature: 0.4 }),
        signal: AbortSignal.timeout(14000),
      });
      if (!res.ok) continue;
      const data = await res.json();
      const out = String(data?.choices?.[0]?.message?.content || "").replace(/[*#_`]/g, "").trim();
      if (out) return out;
    } catch {
      // Try next free model route
    }
  }
  return "";
}

async function notifyTelegramLead(lead) {
  const tok = process.env.TELEGRAM_BOT_TOKEN || "";
  const chat = process.env.CEO_CHAT_ID || "1905524851";
  if (!tok || !chat) return false;
  const text = [
    `📞 HOT VOICE LEAD (${lead.business})`,
    `Name: ${lead.name}`,
    `Phone: ${lead.phone}`,
    `Product/Need: ${lead.product} — ${lead.need}`,
    lead.bestTime ? `Best time: ${lead.bestTime}` : "",
    lead.summary ? `Call note: ${lead.summary.slice(0, 260)}` : "",
    "Opt-in: YES (explicit consent on /call/)",
  ].filter(Boolean).join("\n");
  try {
    const res = await fetch(`https://api.telegram.org/bot${tok}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: chat, text, disable_web_page_preview: true }),
      signal: AbortSignal.timeout(8000),
    });
    return res.ok;
  } catch {
    return false;
  }
}

export async function handleVoiceCall(body, ip = "anon") {
  const action = String(body?.action || "turn");
  const bizKey = BIZ_PROFILES[body?.business] ? body.business : "kalpa";

  if (action === "lead") {
    if (!allowRate(LEAD_HITS, ip, 3, 86_400_000)) {
      return json(429, { ok: false, error: "Too many lead requests today. Akhil already has your earlier request." });
    }
    const name = String(body?.name || "").trim().slice(0, 80);
    const phone = String(body?.phone || "").replace(/[^\d+]/g, "").slice(0, 16);
    const need = String(body?.need || "").trim().slice(0, 240);
    const product = String(body?.product || bizKey).trim().slice(0, 60);
    const bestTime = String(body?.bestTime || "").trim().slice(0, 60);
    const summary = String(body?.summary || "").trim().slice(0, 400);
    if (body?.consent !== true) return json(400, { ok: false, error: "Explicit opt-in consent is required." });
    if (name.length < 2) return json(400, { ok: false, error: "Please enter your name." });
    if (phone.replace(/\D/g, "").length < 10) return json(400, { ok: false, error: "Please enter a valid 10-digit phone or WhatsApp number." });
    if (need.length < 3) return json(400, { ok: false, error: "Please share briefly what you need." });
    const lead = { name, phone, need, product, bestTime, summary, business: bizKey };
    const alerted = await notifyTelegramLead(lead);
    try {
      const form = new URLSearchParams({ "form-name": "contact", name, phone, product, message: `[VOICE CALL] ${need} | ${summary}` });
      await fetch(`${SITE}/`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: form.toString(), signal: AbortSignal.timeout(6000) });
    } catch {
      // Non-fatal if form endpoint is unreachable in local/test mode
    }
    return json(200, { ok: true, alerted, message: "Thank you! Your request is saved. Akhil will call or WhatsApp you within 1 working day." });
  }

  if (!allowRate(RATE_HITS, ip, 20, 60_000)) {
    return json(429, { ok: false, error: "Please wait a few seconds before speaking again." });
  }
  let transcript = String(body?.transcript || "").trim().slice(0, MAX_TRANSCRIPT);
  if (!transcript && typeof body?.audioBase64 === "string" && body.audioBase64.length > 0) {
    if (body.audioBase64.length > MAX_AUDIO_B64) return json(413, { ok: false, error: "Audio clip is too large. Please keep turns under 20 seconds." });
    transcript = await transcribeGroq(body.audioBase64, String(body?.mimeType || "audio/webm"));
  }
  if (!transcript) return json(400, { ok: false, error: "No speech heard. Please speak again." });

  const lang = body?.lang && LANG_HINT[body.lang] ? body.lang : detectLang(transcript);
  if (Minor && typeof Minor.isMinor === "function" && Minor.isMinor(transcript)) {
    return json(200, { ok: true, transcript, lang, reply: "Please ask a parent or guardian to contact Kalpa Labs for you.", hints: {} });
  }

  const history = Array.isArray(body?.history)
    ? body.history.slice(-6).filter((m) => m && (m.role === "user" || m.role === "assistant") && typeof m.content === "string")
      .map((m) => ({ role: m.role, content: m.content.slice(0, 300) }))
    : [];
  const voiceSys = `${SYSTEM}\n\nVOICE CALL MODE (${BIZ_PROFILES[bizKey]}): You are on a LIVE audio phone call. ${LANG_HINT[lang]} Keep replies under 35 words so they sound natural when spoken aloud. Qualify the caller's need, then politely ask for their name and phone/WhatsApp number so Akhil can follow up.`;
  const reply = (await callFreeLlm([{ role: "system", content: voiceSys }, ...history, { role: "user", content: transcript }]))
    || "Thanks for calling Kalpa Labs. Please share your name and WhatsApp number in the form below and Akhil will call you back today.";

  return json(200, { ok: true, transcript, lang, reply, hints: extractLeadHints(transcript) });
}

export async function handler(event) {
  if (event.httpMethod !== "POST") return json(405, { ok: false, error: "Method not allowed" });
  try {
    const body = JSON.parse(event.body || "{}");
    return await handleVoiceCall(body, ipOf(event));
  } catch {
    return json(400, { ok: false, error: "Invalid JSON payload" });
  }
}
