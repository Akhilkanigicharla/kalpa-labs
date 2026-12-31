// Kalpa Labs Company-Wide Inbound AI Audio Concierge & Brain Enquiry Router (27 Dec 2026).
// POST /.netlify/functions/voice-call
//   { action: "turn", sessionId, transcript?, audioBase64?, mimeType?, history?, business? }
//   { action: "lead", name, email, phone, need, product?, bestTime?, consent: true, business?, summary? }
// Free stack: Groq Whisper STT + Groq/OpenRouter LLM + Gemini 2.5 Flash Neural TTS (Telugu/Hindi/English)
// + Company Brain routing (Oracle Brain webhook + Brevo optional email + Telegram Brain card).
import Minor from "../../../../01-botbhai/botbhai/core/minor.js";
import { detectLang, SYSTEM } from "./chat.mjs";

const SITE = process.env.URL || "https://kalpalabs.dpdns.org";
const MAX_TRANSCRIPT = 500;
const MAX_AUDIO_B64 = 1_500_000;
const RATE_HITS = new Map();
const LEAD_HITS = new Map();
const EMAIL_RE = /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i;

const LANG_HINT = {
  en: "Reply in natural spoken English (1-3 short sentences).",
  te: "Reply in natural spoken Telugu script (1-3 short sentences).",
  hi: "Reply in natural spoken Hindi Devanagari (1-3 short sentences).",
  "te-latn": "Reply in natural casual Tenglish using English letters (1-3 short sentences).",
  "hi-latn": "Reply in natural casual Hinglish using English letters (1-3 short sentences).",
};

const PRODUCT_GUIDES = {
  kalpa: { name: "Kalpa Labs Suite", url: "https://kalpalabs.dpdns.org/", teach: "Explore all Kalpa Labs tools: Map Story, Chart Story, Exam Kits, Tab Lifeboat Pro, Ledger Peaks, Agent Team, and BotBhai." },
  "map-story": { name: "Map Story & Chart Story", url: "https://kalpalabs.dpdns.org/map-story/", teach: "Turn any history or data brief into broadcast-style animated map or chart reels in minutes: one-time purchase, no subscription." },
  kits: { name: "Exam Kits & Study Tracker", url: "https://kalpalabs.dpdns.org/kits/app/", teach: "Track TGPSC, TG TET, UPSC, SSC, and GATE CS syllabi free on your phone with daily revision plans and progress tracking." },
  botbhai: { name: "BotBhai Business AI", url: "https://kalpalabs.dpdns.org/botbhai/", teach: "5-language AI booking and enquiry assistant for salons, gyms, and real estate teams. It starts with a free 14-day pilot." },
  "tab-lifeboat": { name: "Tab Lifeboat Pro", url: "https://kalpalabs.dpdns.org/tab-lifeboat/", teach: "100% local Chrome extension that auto-saves and restores tab groups after crashes with zero cloud tracking." },
  "ledger-peaks": { name: "Ledger Peaks AI FinOps", url: "https://kalpalabs.dpdns.org/", teach: "Audit your OpenAI, Anthropic, and Gemini API spend locally in your browser to cut wasted token costs." },
  "agent-team": { name: "Agent Team Pack", url: "https://kalpalabs.dpdns.org/agent-team/", teach: "Ready-to-run multi-agent templates and checklists to automate research, quality gates, and marketing workflows." },
};

function json(status, body) {
  return { statusCode: status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }, body: JSON.stringify(body) };
}

function ipOf(event) { return String((event.headers && event.headers["x-nf-client-connection-ip"]) || "anon").trim(); }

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
  return { phone: phoneMatch ? phoneMatch[0].replace(/[\s-]/g, "") : "", email: emailMatch ? emailMatch[0].toLowerCase() : "" };
}

export function buildFollowupEmail(lead) {
  const g = PRODUCT_GUIDES[lead.product] || PRODUCT_GUIDES.kalpa;
  return {
    to: lead.email,
    subject: `Your Kalpa Labs guide: ${g.name}`,
    text: [
      `Hi ${lead.name},`,
      "",
      `Thanks for calling Kalpa Labs about ${g.name}.`,
      g.teach,
      `Start here: ${g.url}`,
      "",
      `Your enquiry: ${lead.need}`,
      lead.bestTime ? `Requested callback window: ${lead.bestTime}` : "",
      "Akhil from Kalpa Labs (Hyderabad) will follow up within 1 working day (IST).",
      "",
      "Kalpa Labs (hustlerlobo29@gmail.com)",
    ].filter(Boolean).join("\n"),
  };
}

export function pcm16ToWavBase64(pcmBase64, sampleRate = 24000) {
  const pcm = Buffer.from(pcmBase64, "base64"), hdr = Buffer.alloc(44);
  hdr.write("RIFF", 0); hdr.writeUInt32LE(36 + pcm.length, 4); hdr.write("WAVE", 8); hdr.write("fmt ", 12);
  hdr.writeUInt32LE(16, 16); hdr.writeUInt16LE(1, 20); hdr.writeUInt16LE(1, 22); hdr.writeUInt32LE(sampleRate, 24);
  hdr.writeUInt32LE(sampleRate * 2, 28); hdr.writeUInt16LE(2, 32); hdr.writeUInt16LE(16, 34);
  hdr.write("data", 36); hdr.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([hdr, pcm]).toString("base64");
}

async function synthesizeNeuralVoice(text, lang) {
  const key = process.env.GEMINI_API_KEY || "";
  if (!key || !text) return "";
  const style = lang === "te" || lang === "te-latn"
    ? "Speak warmly and naturally in an Indian Telugu/Hyderabad voice:"
    : lang === "hi" || lang === "hi-latn"
      ? "Speak warmly and naturally in an Indian Hindi voice:"
      : "Speak warmly and naturally in an Indian English voice:";
  try {
    const res = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key=${encodeURIComponent(key)}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          contents: [{ parts: [{ text: `${style} ${text.slice(0, 320)}` }] }],
          generationConfig: {
            responseModalities: ["AUDIO"],
            speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: "Kore" } } },
          },
        }),
        signal: AbortSignal.timeout(12000),
      },
    );
    if (!res.ok) return "";
    const data = await res.json();
    const inline = data?.candidates?.[0]?.content?.parts?.[0]?.inlineData;
    if (!inline?.data) return "";
    return String(inline.mimeType || "").includes("wav") ? inline.data : pcm16ToWavBase64(inline.data, 24000);
  } catch {
    return "";
  }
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

async function routeThroughBrain(lead, followupEmail) {
  let brainAccepted = false;
  let emailSent = false;
  let telegramSent = false;

  const brainUrl = process.env.BRAIN_INBOX_URL || "";
  if (brainUrl) {
    try {
      const res = await fetch(brainUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(process.env.BRAIN_INBOX_TOKEN ? { Authorization: `Bearer ${process.env.BRAIN_INBOX_TOKEN}` } : {}) },
        body: JSON.stringify({ source: "voice-call", lead, followupEmail }),
        signal: AbortSignal.timeout(6000),
      });
      brainAccepted = res.ok;
    } catch { /* non-fatal */ }
  }

  if (process.env.BREVO_API_KEY && process.env.BRAIN_AUTO_EMAIL === "1" && lead.email) {
    try {
      const res = await fetch("https://api.brevo.com/v3/smtp/email", {
        method: "POST",
        headers: { "api-key": process.env.BREVO_API_KEY, "Content-Type": "application/json" },
        body: JSON.stringify({
          sender: { name: "Kalpa Labs", email: process.env.BREVO_SENDER_EMAIL || "hustlerlobo29@gmail.com" },
          to: [{ email: lead.email, name: lead.name }],
          subject: followupEmail.subject,
          textContent: followupEmail.text,
        }),
        signal: AbortSignal.timeout(8000),
      });
      emailSent = res.ok;
    } catch { /* non-fatal */ }
  }

  const tok = process.env.TELEGRAM_BOT_TOKEN || "";
  const chat = process.env.CEO_CHAT_ID || "1905524851";
  if (tok && chat) {
    const text = [
      `🧠 BRAIN VOICE ENQUIRY (${lead.product})`,
      `Name: ${lead.name} | Email: ${lead.email}`,
      `Phone: ${lead.phone}`,
      `Need: ${lead.need}`,
      lead.bestTime ? `Best time: ${lead.bestTime}` : "",
      `Follow-up email: ${emailSent ? "SENT via Brevo" : "QUEUED for Brain/Akhil"} (${followupEmail.subject})`,
      lead.summary ? `Call note: ${lead.summary.slice(0, 220)}` : "",
    ].filter(Boolean).join("\n");
    try {
      const res = await fetch(`https://api.telegram.org/bot${tok}/sendMessage`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ chat_id: chat, text, disable_web_page_preview: true }),
        signal: AbortSignal.timeout(8000),
      });
      telegramSent = res.ok;
    } catch { /* non-fatal */ }
  }
  return { brainAccepted, emailSent, telegramSent };
}

export async function handleVoiceCall(body, ip = "anon") {
  const action = String(body?.action || "turn");
  const topic = PRODUCT_GUIDES[body?.product || body?.business] ? (body?.product || body?.business) : "kalpa";

  if (action === "lead") {
    const name = String(body?.name || "").trim().slice(0, 80);
    const email = String(body?.email || "").trim().toLowerCase().slice(0, 120);
    const phone = String(body?.phone || "").replace(/[^\d+]/g, "").slice(0, 16);
    const need = String(body?.need || "").trim().slice(0, 240);
    const bestTime = String(body?.bestTime || "").trim().slice(0, 60);
    const summary = String(body?.summary || "").trim().slice(0, 400);
    if (body?.consent !== true) return json(400, { ok: false, error: "Explicit opt-in consent is required." });
    if (name.length < 2) return json(400, { ok: false, error: "Please enter your name." });
    if (!EMAIL_RE.test(email)) return json(400, { ok: false, error: "Please enter a valid email address so we can send your guide." });
    if (phone.replace(/\D/g, "").length < 10) return json(400, { ok: false, error: "Please enter a valid 10-digit phone or WhatsApp number." });
    if (need.length < 3) return json(400, { ok: false, error: "Please share briefly what you need." });
    if (!allowRate(LEAD_HITS, ip, 3, 86_400_000)) { // only enquiries that reached us count, so this sentence is true
      return json(429, { ok: false, error: "Too many enquiries today. We already have your earlier request." });
    }

    const lead = { name, email, phone, need, product: topic, bestTime, summary };
    const followupEmail = buildFollowupEmail(lead);
    const routed = await routeThroughBrain(lead, followupEmail);
    let formSaved = false;
    try {
      const form = new URLSearchParams({ "form-name": "contact", name, email, phone, product: topic, message: `[BRAIN VOICE] ${need} | ${summary}` });
      const res = await fetch(`${SITE}/`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: form.toString(), signal: AbortSignal.timeout(6000) });
      formSaved = res.ok;
    } catch { /* counted below */ }
    if (!routed.brainAccepted && !routed.telegramSent && !formSaved) { // nobody at Kalpa Labs would ever read it: say so
      LEAD_HITS.get(ip)?.pop();
      console.error(JSON.stringify({ at: "voice-call", event: "lead_not_delivered", product: topic })); // no personal details in the log
      return json(503, { ok: false, error: "Sorry, we could not send your enquiry. Your answers are still here: please try again in a minute, or write to hustlerlobo29@gmail.com." });
    }
    const guide = routed.emailSent ? "Your guide is in your mail and " : "";
    return json(200, { ok: true, routed, followupSubject: followupEmail.subject, message: `Sent! ${guide}Akhil will follow up within 1 working day.` });
  }

  if (!allowRate(RATE_HITS, ip, 20, 60_000)) return json(429, { ok: false, error: "Please wait a few seconds before speaking again." });
  let transcript = String(body?.transcript || "").trim().slice(0, MAX_TRANSCRIPT);
  if (!transcript && typeof body?.audioBase64 === "string" && body.audioBase64.length > 0) {
    if (body.audioBase64.length > MAX_AUDIO_B64) return json(413, { ok: false, error: "Audio clip is too large. Keep turns under 20 seconds." });
    transcript = await transcribeGroq(body.audioBase64, String(body?.mimeType || "audio/webm"));
  }
  if (!transcript) return json(400, { ok: false, error: "No speech heard. Please speak again." });

  const lang = body?.lang && LANG_HINT[body.lang] ? body.lang : detectLang(transcript);
  if (Minor && typeof Minor.isMinor === "function" && Minor.isMinor(transcript)) {
    return json(200, { ok: true, transcript, lang, reply: "Please ask a parent or guardian to contact Kalpa Labs for you.", audioWavBase64: "", hints: {} });
  }

  const history = Array.isArray(body?.history)
    ? body.history.slice(-6).filter((m) => m && (m.role === "user" || m.role === "assistant") && typeof m.content === "string")
      .map((m) => ({ role: m.role, content: m.content.slice(0, 300) }))
    : [];
  const g = PRODUCT_GUIDES[topic];
  const voiceSys = `${SYSTEM}\n\nKALPA LABS VOICE CONCIERGE & TEACHER (Topic: ${g.name}. ${g.teach}): You are on a LIVE audio call for ALL of Kalpa Labs. ${LANG_HINT[lang]} Teach the caller clearly in under 40 spoken words, then invite them to share their name, email, and WhatsApp number below so the Kalpa Company Brain can email them the exact guide and arrange a callback.`;
  const reply = (await callFreeLlm([{ role: "system", content: voiceSys }, ...history, { role: "user", content: transcript }]))
    || `${g.teach} Share your name, email, and WhatsApp below so we can email your guide and schedule a callback.`;
  const audioWavBase64 = await synthesizeNeuralVoice(reply, lang);

  return json(200, { ok: true, transcript, lang, reply, audioWavBase64, hints: extractLeadHints(transcript) });
}

export async function handler(event) {
  if (event.httpMethod !== "POST") return json(405, { ok: false, error: "Method not allowed" });
  try {
    return await handleVoiceCall(JSON.parse(event.body || "{}"), ipOf(event));
  } catch {
    return json(400, { ok: false, error: "Invalid JSON payload" });
  }
}
