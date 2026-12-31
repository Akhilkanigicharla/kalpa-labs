// One short Telegram line to Akhil the moment someone asks for a reply, so no request waits for the next morning's check
// (FORM-CHECKS 4 and 11, 24 Dec 2026). Uses the same private ops chat as the kit sale alert; off when its env is not set.
// Privacy (DPDP): the line never carries the name, number or note. Akhil reads those in Netlify, where they already are.
import { tellAkhil, istTime } from "../_kits/alert.mjs";

const WANTS = { salon: "BotBhai pilot", salon_pilot: "BotBhai pilot", starter: "BotBhai starter pack", kits: "exam or money kits", deals: "Telugu Deals", other: "something else" };
const GAP = 60 * 1000, DAY = 24 * 3600 * 1000, MAX_A_DAY = 40;   // a flood of entries can't flood his phone (per function copy)
let sent = [];

export async function leadAlert(body, { env = process.env, fetchImpl = fetch, now = Date.now() } = {}) {
  const p = body && body.payload;
  if (!p || p.form_name !== "contact") return { sent: false, reason: "not_contact" };
  sent = sent.filter((t) => now - t < DAY);
  if (sent.length >= MAX_A_DAY || (sent.length && now - sent[sent.length - 1] < GAP)) return { sent: false, reason: "throttled" };
  const d = p.data || {}, wants = Object.hasOwn(WANTS, d.interest) ? WANTS[d.interest] : WANTS.other;
  const from = String(d.notes || "").startsWith("[chat]") ? "website chat" : "contact form";
  const r = await tellAkhil(`🌱 New request (${from}): ${wants} · ${istTime(now)} IST. Reply within the hour if you can. Details: Netlify → Forms → contact.`, { env, fetchImpl });
  if (r.sent) sent.push(now); else console.log(JSON.stringify({ ev: "lead_alert_failed", reason: r.reason }));
  return r;
}

export const _reset = () => { sent = []; };
