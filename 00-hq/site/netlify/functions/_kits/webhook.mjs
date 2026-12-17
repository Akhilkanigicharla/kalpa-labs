// Razorpay webhook for the kit checkout (audit 17 Dec 2026: eng 41/50/117, Payments case 2). The pay page's verify call
// only runs while the buyer's tab is open; this is the server-side record that a sale happened, even when the tab closed
// or the signal dropped after paying. It tells Akhil on Telegram (alert.mjs), who then sends the kit by email.
// Rules (as written in 03-kits/delivery.md from Razorpay's webhook docs; re-read the docs page before switching it on):
//   * the raw body is checked with HMAC-SHA256 and RAZORPAY_WEBHOOK_SECRET against the X-Razorpay-Signature header;
//   * Razorpay can send the same event more than once, and both payment.captured and order.paid come for one sale, so one
//     line per payment ID (memory in this copy plus Netlify Blobs when present);
//   * only a captured payment whose amount equals its order's amount, for a kit in the catalog, is a sale; anything
//     else is sent to Akhil as "needs a look", never as a sale.
// Without RAZORPAY_WEBHOOK_SECRET (Akhil sets it in Netlify after creating the webhook in Razorpay) it does nothing: 503.
import { createHmac } from "node:crypto";
import { product, sameSig, keys, rzp } from "./pay-core.mjs";
import { tellAkhil, istTime } from "./alert.mjs";

export const MAX_BODY = 64_000;   // input cap: Razorpay event bodies are a few KB
const ID = /^[A-Za-z0-9_]{6,40}$/;
let seen = new Set();             // payment IDs already told, per function copy

const json = (status, obj) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });

export const webhookSig = (raw, secret) => createHmac("sha256", secret).update(raw).digest("hex");

export function maskEmail(e) {
  const [u, d] = String(e || "").split("@");
  return u && d ? `${u.slice(0, 1)}***@${d}` : "no email on the order";
}

async function told(key, store) {
  if (seen.has(key)) return true;
  try { return !!(store && await store.get(key)); } catch { return false; }
}

async function mark(key, store) {
  seen.add(key);
  if (seen.size > 5000) seen = new Set([key]);
  try { if (store) await store.set(key, new Date().toISOString()); } catch { /* memory still stops most repeats */ }
}

export async function kitWebhook(req, { env = process.env, fetchImpl = fetch, store = null, now = Date.now() } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  const secret = String(env.RAZORPAY_WEBHOOK_SECRET || "").trim();
  if (secret.length < 8) return json(503, { error: "Not switched on." });
  if (Number(req.headers.get("content-length") || 0) > MAX_BODY) return json(413, { error: "Too large." });
  const raw = await req.text();
  if (raw.length > MAX_BODY) return json(413, { error: "Too large." });
  const sig = String(req.headers.get("x-razorpay-signature") || "").trim().toLowerCase();
  if (!/^[a-f0-9]{64}$/.test(sig) || !sameSig(webhookSig(raw, secret), sig)) return json(401, { error: "Bad signature." });
  let ev;
  try { ev = JSON.parse(raw); } catch { return json(400, { error: "Not JSON." }); }
  if (!ev || !["payment.captured", "order.paid"].includes(ev.event)) return json(200, { result: "ignored" });
  const p = (ev.payload && ev.payload.payment && ev.payload.payment.entity) || {};
  const pid = String(p.id || "");
  if (!ID.test(pid)) return json(400, { error: "No payment." });
  const key = `pay:${pid}`;
  if (await told(key, store)) return json(200, { result: "duplicate" });
  let o = ev.payload && ev.payload.order && ev.payload.order.entity;   // order.paid carries the order; payment.captured does not
  const k = keys(env);
  if (!o && ID.test(String(p.order_id || "")) && k) {
    const r = await rzp(`/orders/${p.order_id}`, k, { fetchImpl });
    if (r.ok) o = r.j;
  }
  const kit = String((o && o.notes && o.notes.kit) || (p.notes && p.notes.kit) || "");
  const item = product(kit);
  const sale = !!(item && o && o.id === p.order_id && Number.isInteger(o.amount) && p.amount === o.amount
    && p.currency === "INR" && p.status === "captured");
  const rupees = Number.isInteger(p.amount) ? `₹${p.amount / 100}` : "amount unknown";
  const mode = k && k.mode === "test" ? " (TEST MODE)" : "";
  const text = sale
    ? `🧾 Kit sale${mode}: ${item.name} · ${rupees} · ${pid} · buyer ${maskEmail(o.notes && o.notes.email)} · ${istTime(now)} IST.\n`
      + `Send the kit within 24 hours. Full email: Razorpay → Payments → ${pid} → Notes.`
    : `⚠️ Kit payment needs a look${mode}: ${pid} · ${rupees} · kit "${kit.slice(0, 40) || "?"}" · ${istTime(now)} IST.\n`
      + "The amount, order or kit did not match. Check it in Razorpay before sending anything.";
  console.log(JSON.stringify({ ev: sale ? "kit_sale" : "kit_payment_review", payment_id: pid, kit: item ? kit : null }));
  const sent = await tellAkhil(text, { env, fetchImpl });
  if (!sent.sent && sent.reason !== "off") return json(502, { error: "Alert not sent; Razorpay will retry." });   // retried later, not lost
  await mark(key, store);
  return json(200, { result: sale ? "sale" : "review", alerted: sent.sent });
}

export const _reset = () => { seen = new Set(); };
