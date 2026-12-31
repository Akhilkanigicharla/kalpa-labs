// The app checkout's own record of sales and refunds (18 Dec 2026, Akhil: "build, deploy and maintain like real production
// grade enterprise level apps"). Same rule as the kit sale step (PR 103): the sale is written down first, the buyer gets
// the unlock next, and the Telegram line to Akhil comes last and can never stop a sale.
// One record per payment ID in Netlify Blobs (store "app-sales"), with this function copy's memory as a fallback:
//   sale:<pid>  {item, provider, amount, currency, at, state: "paid" | "refunded" | "disputed", alert}
// "refunded" and "disputed" end the unlock (Payments case 10 and 11): /apps/api/unlock and /apps/api/restore refuse it.
// No email, phone, name or card is ever stored here; the payment company keeps those.
import { tellAkhil, istTime } from "../_kits/alert.mjs";

let memo = new Map();
export const PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;   // Razorpay payment IDs, PayPal capture IDs with a pp_ prefix, Dodo payment IDs with dd_ (dodo.mjs)

export async function getSale(pid, store) {
  if (!PID.test(String(pid || ""))) return null;
  if (memo.has(pid)) return memo.get(pid);
  try { const v = store && await store.get(`sale:${pid}`); return v ? JSON.parse(v) : null; } catch { return null; }
}

async function put(pid, rec, store) {
  memo.set(pid, rec);
  if (memo.size > 5000) memo = new Map([[pid, rec]]);
  try { if (store) await store.set(`sale:${pid}`, JSON.stringify(rec)); } catch { log("app_store_failed", { pid }); }
}

const log = (ev, o = {}) => console.log(JSON.stringify({ ev, ...o }));   // one JSON line; never a secret or buyer data

// tellAkhil never throws; this also caps how long a buyer-facing call waits for Telegram.
const quick = (p, ms) => Promise.race([p, new Promise((r) => { const t = setTimeout(() => r({ sent: false, reason: "slow" }), ms); if (t.unref) t.unref(); })]);

export const money = (amount, currency) => currency === "INR" ? `₹${amount / 100}` : currency === "USD" ? `$${(amount / 100).toFixed(2)}` : `${amount / 100} ${currency}`;

// The amount is checked against the order our own server made, not against today's price: a price change must not lock out earlier buyers.
export const paidInFull = (p, o, item) => Number.isInteger(o.amount) && o.amount > 0 && p.amount === o.amount && p.currency === item.currency && (!o.currency || o.currency === p.currency);

// What Akhil owes by hand after a sale (A633, 31 Dec 2026: the line said "Nothing to do" for a sale with a setup call or a
// made-for-you video). Each entry is what that offer's own page promises the buyer; everything else unlocks by itself.
// No buyer details: the buyer's email stays with the payment company, found there by the payment ID.
export const OWED = [
  { match: /^qr-stand$/, head: "📦 Stand order",
    todo: "Printed stand to make: shop, review link, UPI ID and delivery address are in Razorpay → Payments → this payment → Notes. Email the print proof from the support address; post within 3 working days of the buyer's OK.",
    refund: "If the stand is not printed yet, don't print or post it." },
  { match: /^agentteam-setup-/, head: "📞 Setup call owed",
    todo: "A 20-minute setup call is owed within 14 days of this payment. The buyer was asked to email the support address with this payment ID and times that suit them; answer within one working day. No email from them in 2 days? Write first: their email is with the payment company, under this payment ID.",
    refund: "The setup call is no longer owed. If one is booked, cancel it." },
  { match: /^mapstory-video-/, head: "🎬 Video owed",
    todo: "One made-for-you map video is owed within 24 hours of the buyer's brief, with one free change. The buyer writes the brief on their order page. Check that the Map Story orders run made it; if that run is not working, make the video by hand.",
    refund: "The video is no longer owed. If it is not made yet, don't make it." },
];
// In: a sale's item name, like "agentteam-setup-in". Out: its row of OWED (head, todo, refund), or null when nothing is owed by hand.
export const owed = (item) => OWED.find((o) => o.match.test(String(item || ""))) || null;

// Write a sale down (idempotent: the same payment seen by verify, restore and the webhook is one record), then tell Akhil
// once. A refunded or disputed record is never turned back into "paid" by a late or repeated event.
export async function recordSale({ pid, item, provider, amount, currency, mode }, { store = null, env = process.env, fetchImpl = fetch, now = Date.now(), alertMs = 4000 } = {}) {
  if (!PID.test(String(pid || ""))) return { recorded: false };
  const before = await getSale(pid, store);
  if (before && before.state !== "paid") return { recorded: false, state: before.state };
  const rec = before || { item, provider, amount, currency, at: new Date(now).toISOString(), state: "paid", alert: null };
  if (!before) { await put(pid, rec, store); log("app_sale", { pid, item, provider }); }
  if (rec.alert !== "sent") {
    const test = mode === "test" || mode === "sandbox" ? " (TEST MODE)" : "";
    const due = owed(item);
    const todo = due ? due.todo : "Unlocked in the buyer's browser automatically. Nothing to do.";
    const a = await quick(tellAkhil(`${due ? due.head : "🧾 App sale"}${test}: ${item} · ${money(amount, currency)} via ${provider} · ${pid} · ${istTime(now)} IST.\n`
      + todo, { env, fetchImpl }), alertMs);
    rec.alert = a.sent ? "sent" : a.reason;
    if (!a.sent && a.reason !== "off") log("ops_alert_failed", { pid, reason: a.reason });
    await put(pid, rec, store);
  }
  return { recorded: true, state: "paid" };
}

// A refund or a lost dispute ends the unlock. Recorded even when the sale itself was never seen (webhook order can vary).
export async function endSale({ pid, state, provider, item = null }, { store = null, env = process.env, fetchImpl = fetch, now = Date.now(), alertMs = 3000 } = {}) {
  if (!PID.test(String(pid || "")) || !["refunded", "disputed"].includes(state)) return { ended: false };
  const before = await getSale(pid, store);
  if (before && before.state === state) return { ended: true, duplicate: true };
  const rec = { ...(before || { item, provider, amount: null, currency: null, at: new Date(now).toISOString() }), state, ended_at: new Date(now).toISOString() };
  await put(pid, rec, store);
  log("app_sale_ended", { pid, state, provider });
  const a = await quick(tellAkhil(`↩️ App ${state === "refunded" ? "refund" : "dispute lost"}: ${rec.item || "?"} · ${pid} · ${istTime(now)} IST.\n`
    + (owed(rec.item) ? owed(rec.item).refund + " The unlock for this payment has stopped." : "The unlock for this payment now stops working. Nothing to do."), { env, fetchImpl }), alertMs);
  if (!a.sent && a.reason !== "off") log("ops_alert_failed", { pid, reason: a.reason });
  return { ended: true };
}

// When the payment company was last asked about this payment (so an unlock check asks at most once per CHECK_MS).
export const CHECK_MS = 12 * 3600_000;
const checked = new Map();
export async function lastChecked(pid, store) {
  if (checked.has(pid)) return checked.get(pid);
  try { const v = store && await store.get(`chk:${pid}`); return v ? Number(v) || 0 : 0; } catch { return 0; }
}
export async function noteChecked(pid, store, now = Date.now()) {
  checked.set(pid, now);
  if (checked.size > 5000) checked.clear();
  try { if (store) await store.set(`chk:${pid}`, String(now)); } catch { /* memory still stops repeats in this copy */ }
}

export async function isEnded(pid, store) {
  const r = await getSale(pid, store);
  return !!(r && r.state !== "paid");
}

export async function appStore() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "app-sales", consistency: "strong" }); }
  catch { return null; }   // no Blobs (local tests): memory only
}

export const _reset = () => { memo = new Map(); checked.clear(); };
