// One short Telegram line to Akhil's private chat about the kit checkout (audit 17 Dec 2026, eng 50: nothing told him a kit
// was bought, yet every kit is promised by email within 24 hours). Same env names as BotBhai's ops alert
// (01-botbhai/botbhai/core/functions/_opsalert.js), set by Akhil in Netlify, never in code: OPS_ALERT_BOT_TOKEN and
// OPS_ALERT_CHAT_ID. Missing -> off, nothing is sent. Never throws.
// Privacy (DPDP): a line carries the kit, the amount, the payment ID and at most a masked email (b***@gmail.com).
// The full email stays in Razorpay (order notes), where Akhil reads it before he sends the kit.
const HOUR = 3600 * 1000;
let seen = new Map();   // kind -> time of the last ops line (per function copy)

export const istTime = (ms) => new Date(ms + 330 * 60000).toISOString().slice(11, 16);

// Bot token as BotFather gives it (digits:35 letters). Cleans the usual paste slips: quotes, spaces, a "bot" prefix.
export function cleanToken(v) {
  const t = String(v || "").trim().replace(/^["']|["']$/g, "").trim().replace(/^bot(?=\d)/i, "");
  return /^\d{5,15}:[A-Za-z0-9_-]{30,50}$/.test(t) ? t : "";
}

// What Telegram said, with the token taken out, so a failure can be read in the Netlify function log (17 Dec 2026: the
// first live sale's alert failed and the log could not say why).
const why = (status, body, token) => `http_${status}${body && body.description ? `: ${String(body.description).slice(0, 120)}` : ""}`.split(token).join("<token>");

export async function tellAkhil(text, { env = process.env, fetchImpl = fetch, timeoutMs = 5000 } = {}) {
  const raw = String(env.OPS_ALERT_BOT_TOKEN || "").trim(), chat = String(env.OPS_ALERT_CHAT_ID || "").trim();
  if (/^[-@]/.test(chat)) return { sent: false, reason: "not a private chat" }; // never a group or channel
  if (!raw || !chat) return { sent: false, reason: "off" };
  const token = cleanToken(raw);
  if (!token) return { sent: false, reason: "token_malformed", detail: "OPS_ALERT_BOT_TOKEN is not in BotFather's 123456:ABC… shape" };
  try {
    const r = await fetchImpl(`https://api.telegram.org/bot${token}/sendMessage`, {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: chat, text: String(text).slice(0, 900), disable_web_page_preview: true }),
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (r.ok) return { sent: true };
    const body = await r.json().catch(() => null);
    return { sent: false, reason: `http_${r.status}`, detail: why(r.status, body, token) };
  } catch (e) {
    return { sent: false, reason: e && e.name === "TimeoutError" ? "timeout" : "send_failed" };
  }
}

// Something went wrong that a person should look at (no buyer data): at most one line per kind an hour.
export async function opsAlert(kind, { env = process.env, fetchImpl = fetch, now = Date.now() } = {}) {
  const k = String(kind).replace(/[^a-z0-9_]/gi, "").slice(0, 40) || "error";
  if (!env.OPS_ALERT_BOT_TOKEN || !env.OPS_ALERT_CHAT_ID) return { sent: false, reason: "off" };
  const last = seen.get(k);
  if (last !== undefined && Math.abs(now - last) < HOUR) return { sent: false, reason: "throttled" };
  seen.set(k, now);
  return tellAkhil(`⚠️ kits · ${k} · ${istTime(now)} IST. Check Razorpay → Payments and the Netlify function log.`, { env, fetchImpl });
}

export const _reset = () => { seen = new Map(); };
