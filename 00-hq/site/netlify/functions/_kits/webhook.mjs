// Razorpay webhook for the kit checkout (audit 17 Dec 2026: eng 41/50/117, Payments case 2). The pay page's verify call
// only runs while the buyer's tab is open; this is the server-side record that a sale happened, even when the tab closed
// or the signal dropped after paying. It writes the sale down, emails the kit (deliver.mjs) and tells Akhil on Telegram
// (alert.mjs); when the email cannot go, his Telegram line says to send the kit by hand.
// Review ask (22 Dec 2026): with REVIEWS_ASK=on and REVIEW_SECRET set, the kit email also carries the buyer's own review link.
// Rules (as written in 03-kits/delivery.md from Razorpay's webhook docs; re-read the docs page before switching it on):
//   * the raw body is checked with HMAC-SHA256 and RAZORPAY_WEBHOOK_SECRET against the X-Razorpay-Signature header;
//   * Razorpay can send the same event more than once, and both payment.captured and order.paid come for one sale, so one
//     record per payment ID and one email per buyer (memory in this copy plus Netlify Blobs when present);
//   * only a captured payment whose amount equals its order's amount, for a kit in the catalog, is a sale; anything
//     else is sent to Akhil as "needs a look", never as a sale.
// Without RAZORPAY_WEBHOOK_SECRET (Akhil sets it in Netlify after creating the webhook in Razorpay) it does nothing: 503.
import { createHmac } from "node:crypto";
import { product, sameSig, keys, rzp, cleanEmail } from "./pay-core.mjs";
import { kitLinks, mailKit } from "./deliver.mjs";
import { tellAkhil, istTime } from "./alert.mjs";
import { reviewLink } from "../_reviews/core.mjs";

export const MAX_BODY = 64_000;   // input cap: Razorpay event bodies are a few KB
const ID = /^[A-Za-z0-9_]{6,40}$/;
let memo = new Map();             // this function copy's memory of payment records and locks

const json = (status, obj) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });

export const webhookSig = (raw, secret) => createHmac("sha256", secret).update(raw).digest("hex");

export function maskEmail(e) {
  const [u, d] = String(e || "").split("@");
  return u && d ? `${u.slice(0, 1)}***@${d}` : "no email on the order";
}

// One record per payment in Netlify Blobs (plus this copy's memory): {kit, sale, mail, alert, at}. Razorpay sends the same
// event more than once, and both payment.captured and order.paid for one sale, often in the same second.
async function read(key, store) {
  if (memo.has(key)) return memo.get(key);
  try { const v = store && await store.get(key); return v ? JSON.parse(v) : null; } catch { return null; }
}

async function write(key, rec, store) {
  memo.set(key, rec);
  if (memo.size > 5000) memo = new Map([[key, rec]]);
  try { if (store) await store.set(key, JSON.stringify(rec)); } catch (e) { log("kit_store_failed", { key }); }
}

// Only one function copy may email a buyer: a create-only write in Blobs (onlyIfNew) is the lock. Without Blobs, memory.
// A lock older than LOCK_MS was left by a copy that was stopped mid-send, so it is taken over (else that buyer never gets mail).
export const LOCK_MS = 60_000;
async function claim(key, store, now = Date.now()) {
  const m = memo.get(`lock:${key}`);
  if (m && now - m < LOCK_MS) return false;
  memo.set(`lock:${key}`, now);
  if (!store) return true;
  try {
    for (let i = 0; i < 2; i++) {
      const r = await store.set(`lock:${key}`, String(now), { onlyIfNew: true });
      if (!r || r.modified !== false) return true;
      const held = Number(await store.get(`lock:${key}`));
      if (!(now - held >= LOCK_MS)) { memo.delete(`lock:${key}`); return false; }
      await store.delete(`lock:${key}`);
    }
    return false;
  } catch { return true; }   // Blobs down: better a rare second email than none
}

async function unclaim(key, store) {
  memo.delete(`lock:${key}`);
  try { if (store) await store.delete(`lock:${key}`); } catch { /* the lock only blocks a second try */ }
}

const log = (ev, o = {}) => console.log(JSON.stringify({ ev, ...o }));   // one JSON line, never the full email or a secret

// A verified payment is never answered with an error because a side job failed: the sale is written down first, then
// the kit is emailed, then Akhil is told. Each failure is logged with its reason and the answer is still 200, so
// Razorpay does not retry for 24 hours and switch the webhook off (17 Dec 2026: Telegram failed, every retry got 502).
// Everything must finish inside Razorpay's 5-second window (razorpay.com/docs/webhooks/best-practices).
// One Razorpay webhook for every Kalpa checkout (Akhil, 18 Dec 2026: "use all the existing ones in all the worlds"): this
// URL, already set up in Razorpay with RAZORPAY_WEBHOOK_SECRET, also takes app payments (notes.item, no kit) and refund and
// dispute events, and hands them, after the same signature check, to appHook (the app checkout's handler, _apps/webhook.mjs).
const HANDOFF = new Set(["refund.created", "refund.processed", "payment.dispute.lost"]);
export async function kitWebhook(req, { env = process.env, fetchImpl = fetch, store = null, now = Date.now(), clock = Date.now, appHook = null } = {}) {
  const t0 = clock();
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
  const toApps = () => appHook ? appHook(new Request(req.url, { method: "POST", headers: req.headers, body: raw })) : json(200, { result: "not_a_kit" });
  if (ev && HANDOFF.has(ev.event)) return appHook ? toApps() : json(200, { result: "ignored" });
  if (!ev || !["payment.captured", "order.paid"].includes(ev.event)) return json(200, { result: "ignored" });
  const p = (ev.payload && ev.payload.payment && ev.payload.payment.entity) || {};
  const pid = String(p.id || "");
  if (!ID.test(pid)) return json(400, { error: "No payment." });
  const pn = p.notes || {}, on = (ev.payload.order && ev.payload.order.entity && ev.payload.order.entity.notes) || {};
  if (!pn.kit && !on.kit && (pn.item || on.item)) return toApps();   // an app checkout payment: the app handler records it
  const key = `sale:${pid}`;
  const before = await read(key, store);
  if (before && (before.mail === "sent" || before.mail === "none" || (before.tries || 0) >= 3)) return json(200, { result: "duplicate" });
  if (!await claim(key, store, clock())) return json(200, { result: "duplicate" });   // the twin event is handling this payment now

  let o = ev.payload && ev.payload.order && ev.payload.order.entity;   // order.paid carries the order; payment.captured does not
  const k = keys(env, true);   // deliver a paid order even while the shop is closed to new buyers
  if (!o && ID.test(String(p.order_id || "")) && k) {
    const r = await rzp(`/orders/${p.order_id}`, k, { fetchImpl, timeoutMs: 2500 });
    if (r.ok) o = r.j;
  }
  const kit = String((o && o.notes && o.notes.kit) || (p.notes && p.notes.kit) || "");
  const item = product(kit);
  const sale = !!(item && o && o.id === p.order_id && Number.isInteger(o.amount) && p.amount === o.amount
    && p.currency === "INR" && p.status === "captured");
  const to = sale ? cleanEmail(o.notes && o.notes.email) : "";
  const links = sale ? kitLinks(kit, env) : [];
  const rec = { kit: item ? kit : null, sale, at: before ? before.at : new Date(now).toISOString(), tries: (before ? before.tries || 0 : 0) + 1,
    mail: sale ? "pending" : "none", mode: k ? k.mode : null };   // mode: reviews from test-mode sales are never shown (_reviews/api.mjs)
  await write(key, rec, store);   // written down before anything that can fail
  log(sale ? "kit_sale" : "kit_payment_review", { payment_id: pid, kit: item ? kit : null });

  if (sale) {
    // Budget: order lookup (only for payment.captured, up to 2.5 s) + email + Telegram must stay under 5 s. A short email
    // window that runs out is retried by the twin order.paid event, which needs no lookup.
    const m = await mailKit({ to, kit: item.name, links, pid, review: reviewLink(pid, env) }, { env, fetchImpl, timeoutMs: Math.max(1000, Math.min(3000, 3800 - (clock() - t0))) });
    rec.mail = m.sent ? "sent" : m.reason === "off" || m.reason === "no_links" || m.reason === "no_email" ? "none" : "failed";
    rec.mail_reason = m.sent ? null : m.reason;
    if (m.sent) log("kit_mailed", { payment_id: pid, quota_left: m.left });
    else log("kit_mail_not_sent", { payment_id: pid, reason: m.reason });
    if (!m.sent) await unclaim(key, store);   // a later event (or Razorpay's retry) may try the email again
  } else await unclaim(key, store);

  const rupees = Number.isInteger(p.amount) ? `₹${p.amount / 100}` : "amount unknown";
  const mode = k && k.mode === "test" ? " (TEST MODE)" : "";
  const done = rec.mail === "sent" ? "Kit emailed to the buyer automatically. Nothing to do."
    : `Send the kit by hand within 24 hours (auto email: ${rec.mail_reason || "off"}). Full email: Razorpay → Payments → ${pid} → Notes.`;
  const text = sale
    ? `🧾 Kit sale${mode}: ${item.name} · ${rupees} · ${pid} · buyer ${maskEmail(o.notes && o.notes.email)} · ${istTime(now)} IST.\n${done}`
    : `⚠️ Kit payment needs a look${mode}: ${pid} · ${rupees} · kit "${kit.slice(0, 40) || "?"}" · ${istTime(now)} IST.\n`
      + "The amount, order or kit did not match. Check it in Razorpay before sending anything.";
  const told = before && before.alert === "sent" && rec.mail !== "sent";   // already told "send by hand" once
  const a = told ? { sent: true } : await tellAkhil(text, { env, fetchImpl, timeoutMs: Math.max(800, 4300 - (clock() - t0)) });
  if (!a.sent && a.reason !== "off") log("ops_alert_failed", { payment_id: pid, reason: a.reason, detail: a.detail || null });
  rec.alert = a.sent ? "sent" : a.reason;
  await write(key, rec, store);
  return json(200, { result: sale ? "sale" : "review", mailed: rec.mail === "sent", alerted: !!a.sent });
}

export const _reset = () => { memo = new Map(); };
