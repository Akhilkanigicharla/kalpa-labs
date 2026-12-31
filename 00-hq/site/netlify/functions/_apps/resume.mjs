// POST /apps/api/resume {provider, order_id, claim}: finishes a payment whose page closed or lost its connection. The browser
// kept the order it started and the signed claim that came with it (claim.mjs), so the buyer types nothing. The payment company
// is asked again every time; this answers one of:
//   200 {paid: true, unlock}        the payment is in: the same signed unlock the pay page gives
//   200 {paid: false, status:"open"}  no payment on this order (yet)
//   202 {paid: false, status:"pending"}  the payment company is still confirming
//   410                               paid and refunded since
import { json, readJson, limited, keys, unlockKey, product, rzp, issue, paidBody, log, capturePaypal, SUPPORT, day } from "./pay-core.mjs";
import { claimTime } from "./claim.mjs";
import { paidInFull, recordSale, isEnded } from "./sales.mjs";
import { paypalKeys, getPaypalOrder } from "./paypal.mjs";

const ID = /^[A-Za-z0-9_]{6,40}$/;
export const TAKE_MS = 3 * 3600_000; // an approved PayPal order is only charged by a comeback this soon; later the buyer presses again
const open = () => json(200, { paid: false, status: "open" });
const refunded = (pid) => json(410, { paid: false, status: "refunded", payment_id: pid, error: `This payment was refunded. Questions? Write to ${SUPPORT}.` });

export async function resumeOrder(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "resume", 30)) return json(429, { error: "Too many checks. Please wait a minute; your payment is safe." });
  const b = await readJson(req), key = unlockKey(env);
  if (!key) return json(503, { error: "Payments are not switched on yet." });
  const oid = String((b && b.order_id) || ""), provider = b && b.provider === "paypal" ? "paypal" : "razorpay";
  const made = ID.test(oid) ? claimTime(key, provider, oid, b.claim, now) : 0;
  if (!made) return json(400, { error: "That order can't be continued here." });
  const at = { env, fetchImpl, ip, now, store };
  return provider === "paypal" ? resumePaypal(oid, made, at) : resumeRazorpay(oid, key, at);
}

async function resumeRazorpay(oid, key, { env, fetchImpl, now, store }) {
  const k = keys(env);
  if (!k) return json(503, { error: "Payments are not switched on yet." });
  const [o, list] = await Promise.all([rzp(`/orders/${oid}`, k, { fetchImpl }), rzp(`/orders/${oid}/payments`, k, { fetchImpl })]);
  if (!o.ok || !list.ok) return json(502, { error: "We could not reach Razorpay just now. We will check again by ourselves." });
  const id = String((o.j.notes && o.j.notes.item) || ""), item = product(id), pays = Array.isArray(list.j.items) ? list.j.items : [];
  if (!item || !item.unlocks) return json(409, { error: "That order was not for a Kalpa app." });
  const paid = pays.find((p) => ["captured", "refunded"].includes(p.status) && p.order_id === oid && paidInFull(p, o.j, item));
  if (!paid) return pays.some((p) => p.status === "authorized") ? json(202, { paid: false, status: "pending" }) : open();
  if (paid.status === "refunded" || paid.amount_refunded > 0 || await isEnded(paid.id, store)) return refunded(paid.id);
  const r = issue(item, paid.id, paid, now, key);
  if (r.expired) return json(410, { paid: false, status: "expired", payment_id: paid.id, error: `This payment's ${item.days} days ended on ${day(r.exp)}.` });
  await recordSale({ pid: paid.id, item: id, provider: "razorpay", amount: paid.amount, currency: item.currency, mode: k.mode }, { store, env, fetchImpl, now, alertMs: 1500 });
  log("unlock_resumed", { item: id, pid: paid.id, status: 200 });
  return json(200, paidBody(item, paid.id, r.unlock, "Payment complete"));
}

async function resumePaypal(oid, made, at) {
  const k = paypalKeys(at.env);
  if (!k) return json(503, { error: "Payments are not switched on yet." });
  const o = await getPaypalOrder(k, oid, { fetchImpl: at.fetchImpl });
  if (o.status === 404) return open(); // PayPal forgets an order nobody paid
  if (!o.ok) return json(502, { error: "We could not reach PayPal just now. We will check again by ourselves." });
  const take = o.order_status === "COMPLETED" || (o.order_status === "APPROVED" && at.now - made < TAKE_MS);
  if (!take) return open();
  const again = new Request("https://kalpalabs.dpdns.org/apps/api/paypal-capture", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ order_id: oid }) });
  const r = await capturePaypal(again, at);
  const j = await r.clone().json();
  return j.payment_id && await isEnded(j.payment_id, at.store) ? refunded(j.payment_id) : r;
}
