// POST /apps/api/resume {provider, order_id, claim, take}: finishes a payment whose page closed. The browser kept the order it
// started and the signed claim that came with it (claim.mjs), so the buyer types nothing. The payment company is asked again
// every time. The answer always says where the order stands, and the page never guesses from a status code alone:
//   paid: true + unlock        the payment is in: the same signed unlock the pay page gives
//   status "open"              no payment on this order
//   status "pending"           on its way, or the bank is still confirming
//   status "refused"           PayPal could not take it; the buyer needs a new order
//   status "refunded" | "expired"   paid, and over since
//   status "not_ours"          the claim does not fit (or our signing key changed)
//   anything else (502, 503, no answer)   we don't know, and the page says exactly that
import { json, readJson, limited, keys, unlockKey, product, rzp, issue, paidBody, log, capturePaypal, SUPPORT, day } from "./pay-core.mjs";
import { claimTime } from "./claim.mjs";
import { paidInFull, recordSale, isEnded } from "./sales.mjs";
import { paypalKeys, getPaypalOrder, ENDED } from "./paypal.mjs";

const ID = /^[A-Za-z0-9_]{6,40}$/;
export const TAKE_MS = 3 * 3600_000; // an approved PayPal order is only charged by a comeback this soon; later the buyer presses again
const TRYING_MS = 15 * 60_000; // a UPI request can wait in the buyer's app this long before it counts as given up
const where = (status, code = 200, more = {}) => json(code, { paid: false, status, ...more });
const refunded = (pid) => where("refunded", 410, { payment_id: pid, error: `This payment was refunded. Questions? Write to ${SUPPORT}.` });
const unsure = (who) => json(502, { error: `We could not reach ${who} just now. We will check again by ourselves.` });

// In: the browser's request. Out: a Response as listed above.
export async function resumeOrder(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "resume", 30)) return json(429, { error: "Too many checks. Please wait a minute; your payment is safe." });
  const b = await readJson(req),
    key = unlockKey(env);
  if (!key) return json(503, { error: "Payments are not switched on yet." });
  const oid = String((b && b.order_id) || ""),
    provider = b && b.provider === "paypal" ? "paypal" : "razorpay";
  const made = ID.test(oid) ? claimTime(key, provider, oid, b.claim, now) : 0;
  if (!made) return where("not_ours", 400, { error: "That order can't be continued here." });
  const at = { env, fetchImpl, ip, now, store };
  return provider === "paypal" ? resumePaypal(oid, b.take === true && now - made < TAKE_MS, at) : resumeRazorpay(oid, key, at);
}

// The payment that counts among all tries on one order: a captured one with nothing refunded, else a refunded one, else none.
async function best(pays, store) {
  const kept = [];
  for (const p of pays) if (p.status === "captured" && !(p.amount_refunded > 0) && !(await isEnded(p.id, store))) kept.push(p);
  return { good: kept[0] || null, over: kept.length ? null : pays[0] || null };
}

async function resumeRazorpay(oid, key, { env, fetchImpl, now, store }) {
  const k = keys(env);
  if (!k) return json(503, { error: "Payments are not switched on yet." });
  const [o, list] = await Promise.all([rzp(`/orders/${oid}`, k, { fetchImpl }), rzp(`/orders/${oid}/payments`, k, { fetchImpl })]);
  if (!o.ok || !list.ok || !Array.isArray(list.j.items)) return unsure("Razorpay");
  const id = String((o.j.notes && o.j.notes.item) || ""),
    item = product(id);
  if (!item || !item.unlocks) return where("not_ours", 409, { error: "That order was not for a Kalpa app." });
  const mine = list.j.items.filter((p) => p.order_id === oid && paidInFull(p, o.j, item)),
    { good, over } = await best(mine.filter((p) => p.status === "captured" || p.status === "refunded"), store);
  if (!good) {
    const coming = mine.some((p) => p.status === "authorized" || (p.status === "created" && now - p.created_at * 1000 < TRYING_MS));
    if (coming) return where("pending", 202);
    return over ? refunded(over.id) : where("open");
  }
  const r = issue(item, good.id, good, now, key);
  if (r.expired) return where("expired", 410, { payment_id: good.id, error: `This payment's ${item.days} days ended on ${day(r.exp)}.` });
  const sale = { pid: good.id, item: id, provider: "razorpay", amount: good.amount, currency: item.currency, mode: k.mode };
  await recordSale(sale, { store, env, fetchImpl, now, alertMs: 1500 });
  log("unlock_resumed", { item: id, pid: good.id, status: 200 });
  return json(200, paidBody(item, good.id, r.unlock, "Payment complete"));
}

// take: the browser asks to finish an approved payment. It does so for one order at a time and never for one that was refused.
async function resumePaypal(oid, take, at) {
  const k = paypalKeys(at.env);
  if (!k) return json(503, { error: "Payments are not switched on yet." });
  const o = await getPaypalOrder(k, oid, { fetchImpl: at.fetchImpl });
  if (o.status === 404) return where("open"); // PayPal forgets an order nobody paid
  if (!o.ok) return unsure("PayPal");
  if (ENDED.has(o.capture)) return refunded(oid);
  if (o.order_status !== "COMPLETED" && !(o.order_status === "APPROVED" && take)) return where("open");
  const headers = { "content-type": "application/json" },
    again = new Request("https://kalpalabs.dpdns.org/apps/api/paypal-capture", { method: "POST", headers, body: JSON.stringify({ order_id: oid }) });
  const r = await capturePaypal(again, at),
    j = await r.clone().json();
  if (j.payment_id && (await isEnded(j.payment_id, at.store))) return refunded(j.payment_id);
  if (r.status === 409) return where("refused");
  if (r.status === 410) return where("expired", 410, j);
  return r;
}
