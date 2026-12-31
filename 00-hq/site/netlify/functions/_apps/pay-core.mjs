// App checkout with Razorpay Standard Checkout (Akhil, 12 Dec 2026: yes to Photo Studio ₹99 / $4.99, Telugu naming kit ₹199,
// kids family pack $9.99). Same flow and checks as the exam kits checkout (branch fix/kits-sale-ready, _kits/pay-core.mjs);
// kept separate until that branch is merged, then the two can share one core.
// Flow (Razorpay docs, payment-gateway/quick-integration/integration-steps, read 10 and 12 Dec 2026):
//   1. GET  /apps/pay/:item/     page with the 18+ tick and a Pay button (checkout.js only on this page, own CSP + nonce)
//   2. POST /apps/api/order      {item, age:"yes"} -> Razorpay Orders API; amount + currency from catalog.json, never the browser
//   3. checkout.js modal         buyer pays; Razorpay returns razorpay_payment_id, razorpay_order_id, razorpay_signature
//   4. POST /apps/api/verify     HMAC-SHA256(order_id|payment_id, key_secret) == signature, then order + payment are fetched:
//                                only a captured payment of the right amount and currency for that order counts.
//   5. The page saves the server-signed unlock in this browser (localStorage "kalpa-unlock:<unlocks>") and sends the buyer back.
//   6. POST /apps/api/unlock     the app asks the server whether a stored unlock is real (audit 17 Dec 2026, fix 1): the
//                                signature is HMAC-SHA256 over item|payment id|end date with APP_UNLOCK_SECRET, which never
//                                leaves the server, so an unlock typed into the browser by hand is refused.
//   7. POST /apps/api/restore    {payment_id, unlocks}: a buyer whose tab closed, who cleared data or changed phone gets the
//                                same signed unlock back; Razorpay is asked again (captured, amount, currency, item of its order).
// Keys: RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET and APP_UNLOCK_SECRET (32+ random characters), all set by Akhil in Netlify
// (Functions scope). Until APP_UNLOCK_SECRET is set, the checkout takes no money ("Payments open soon"), because an unlock it
// gave could not be told from a typed one. No database: Razorpay keeps the order (notes) and payment.
import { createHmac, timingSafeEqual, randomBytes } from "node:crypto";
import CATALOG from "./catalog.json" with { type: "json" };
export const TERMS_VERSION = "draft-0.3-2026-12-13"; // legal read 13 Dec: the pay box also accepts the Terms, Refund and Delivery pages
import { PID, paidInFull, recordSale, isEnded, endSale, lastChecked, noteChecked, CHECK_MS } from "./sales.mjs";
import { paypalKeys, createPaypalOrder, capturePaypalOrder, getCapture, captureMatches, ENDED, NOT_TAKEN } from "./paypal.mjs";
import { makeClaim } from "./claim.mjs"; import { dodoKeys, dodoProduct, viaDodoCountry, createDodoCheckout, getDodoPayment, dodoState, toPid, fromPid, DODO_PAY_ID } from "./dodo.mjs";

const API = "https://api.razorpay.com/v1";
export const SUPPORT = "hustlerlobo29@gmail.com"; // the support email Akhil chose for buyers (4 Dec 2026)
const ID = /^[A-Za-z0-9_]{6,40}$/;
const DAY = 86400000;
const hits = new Map(); // per function copy: bucket:ip -> timestamps
export const LIMIT = 20; // order or verify tries a minute per visitor IP (Indian mobile networks share IPs, so not lower)
export const PAGE_LIMIT = 60;

export function product(id) {
  return Object.prototype.hasOwnProperty.call(CATALOG.items, id) ? CATALOG.items[id] : null;
}

export function price(p) {
  const v = p.amount / 100;
  return p.currency === "INR" ? `₹${Number.isInteger(v) ? v : v.toFixed(2)}` : p.currency === "USD" ? `$${v.toFixed(2)}` : `${v.toFixed(2)} ${p.currency}`;
}
export const offLine = (p) => (!p.on_sale && p.paused) || p.off || "This is not on sale yet."; // paused: app not on the site yet (24 Dec 2026)
export function keys(env) {
  const id = (env.RAZORPAY_KEY_ID || "").trim(), secret = (env.RAZORPAY_KEY_SECRET || "").trim();
  return /^rzp_(test|live)_[A-Za-z0-9]+$/.test(id) && secret ? { id, secret, mode: id.startsWith("rzp_live_") ? "live" : "test" } : null;
}

export function limited(ip, now = Date.now(), bucket = "order", max = LIMIT) {
  const k = `${bucket}:${ip || "?"}`, t = (hits.get(k) || []).filter((x) => now - x < 60_000);
  t.push(now); hits.set(k, t);
  if (hits.size > 5000) hits.clear();
  return t.length > max;
}

export function signature(orderId, paymentId, secret) {
  return createHmac("sha256", secret).update(`${orderId}|${paymentId}`).digest("hex");
}

// The unlock's signing key. APP_UNLOCK_SECRET (32+ characters) when Akhil sets one; otherwise a key derived from the Razorpay
// key secret already in Netlify (Akhil, 18 Dec 2026: "use all the existing ones in all the worlds"), so the apps need no
// new secret. The derived key is an HMAC of a fixed label, so the Razorpay secret itself never signs or leaves the server.
// If the Razorpay keys are ever rotated, signed unlocks stop checking; buyers get theirs back with "Restore" and the payment ID.
export function unlockKey(env) {
  const k = (env.APP_UNLOCK_SECRET || "").trim();
  if (k.length >= 32) return k;
  const rk = keys(env);
  return rk ? createHmac("sha256", rk.secret).update("kalpa-app-unlock-v1").digest("hex") : null;
}

// Money is taken only when the item's payment company and the unlock key are both set. Rupee offers go through Razorpay,
// every other currency through PayPal (buyers outside India). PayPal stays off until Akhil sets its keys.
export const viaPaypal = (p) => p.currency !== "INR";
export const ready = (env) => !!(keys(env) && unlockKey(env));
export const paypalReady = (env) => !!(paypalKeys(env) && unlockKey(env));
export const liveFor = (p, env) => (viaPaypal(p) ? paypalReady(env) : ready(env));
// EU, EEA and UK buyers of a non-rupee offer pay through Dodo (seller of record, handles their VAT; 22 Dec 2026, Akhil: "Yes, use
// Dodo"). Off until APP_DODO_ON=yes, DODO_API_KEY and that offer's APP_DODO_PRODUCT_<OFFER> are set (see dodo.mjs).
export const dodoReady = (env, id) => !!(dodoKeys(env) && unlockKey(env) && dodoProduct(env, id));
export const viaDodo = (p, country) => viaPaypal(p) && viaDodoCountry(country);
// Who sells offer id to a buyer in this country, and whether they can right now: {via: "razorpay"|"paypal"|"dodo", live}.
// EU, EEA and UK buyers always use Dodo; other buyers abroad use it only while PayPal is not set up.
export function sellerOf(id, country, env) {
  const p = product(id), dodo = viaDodo(p, country) || (viaPaypal(p) && !paypalReady(env) && dodoReady(env, id));
  return { via: dodo ? "dodo" : viaPaypal(p) ? "paypal" : "razorpay", live: dodo ? dodoReady(env, id) : liveFor(p, env) };
}

export function unlockSig(u, key) {
  return createHmac("sha256", key).update(`kalpa-app-unlock-v2|${u.item}|${u.pid}|${u.exp}`).digest("hex");
}

// Catalog item that gives this unlock (several offers can unlock the same thing, e.g. photo-in and photo-intl).
export const byUnlock = (unlocks) => Object.values(CATALOG.items).find((x) => x.unlocks === unlocks) || null;

// One JSON line per checkout event, for the Netlify function log: no email, phone or card, only what links a payment to an unlock.
export function log(evt, f = {}) {
  console.log(JSON.stringify({ evt, item: f.item || null, pid: f.pid || null, status: f.status ?? null }));
}

function same(a, b) {
  const x = Buffer.from(String(a), "utf8"), y = Buffer.from(String(b), "utf8");
  return x.length === y.length && timingSafeEqual(x, y);
}

export async function rzp(path, k, { method = "GET", body, fetchImpl = fetch, timeoutMs = 8000 } = {}) {
  try {
    const r = await fetchImpl(`${API}${path}`, {
      method, signal: AbortSignal.timeout(timeoutMs),
      headers: { authorization: "Basic " + Buffer.from(`${k.id}:${k.secret}`).toString("base64"), "content-type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    const j = await r.json().catch(() => ({}));
    return { ok: r.ok, status: r.status, j };
  } catch {
    return { ok: false, status: 0, j: {} };
  }
}

export const json = (status, obj) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });

export async function readJson(req) {
  if (!(req.headers.get("content-type") || "").includes("application/json")) return null;
  const t = await req.text();
  if (t.length > 2000) return null;
  try { const v = JSON.parse(t); return v && typeof v === "object" ? v : null; } catch { return null; }
}

export async function createOrder(req, { env = process.env, fetchImpl = fetch, ip } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "order")) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const b = await readJson(req);
  const id = b && String(b.item || ""), p = b && product(id);
  if (!p) return json(400, { error: "Unknown item." });
  if (!p.on_sale) return json(409, { error: offLine(p) });
  if (p.kind === "stand") return json(400, { error: "Order the printed stand on its own page: /apps/stand/" });
  if (viaPaypal(p)) return json(400, { error: "This offer is paid with PayPal." });
  const k = keys(env);
  if (!k || !unlockKey(env)) return json(503, { error: "Payments are not switched on yet. Please try again later." });
  if (b.age !== "yes") return json(400, { error: "Please tick the box first (18+, and the terms)." });
  const receipt = `app-${id}-${Date.now().toString(36)}`.slice(0, 40);
  const r = await rzp("/orders", k, { method: "POST", fetchImpl, body: {
    amount: p.amount, currency: p.currency, receipt, notes: { item: id, item_name: p.name, age_consent: "yes", terms_accepted: TERMS_VERSION, accepted_at: new Date().toISOString() } } });
  if (!r.ok || !ID.test(r.j.id || "") || r.j.amount !== p.amount) {
    console.error("razorpay order failed", r.status, r.j && r.j.error && r.j.error.code);
    log("order_failed", { item: id, status: r.status });
    return json(502, { error: "We could not start the payment. Nothing was charged. Please try again in a minute." });
  }
  log("order", { item: id, status: 200 });
  return json(200, { order_id: r.j.id, claim: makeClaim(unlockKey(env), "razorpay", r.j.id), amount: p.amount, currency: p.currency, key: k.id, name: "Kalpa Labs", description: p.name });
}

export const day = (ms) => new Date(ms).toISOString().slice(0, 10);

// The signed unlock for a captured payment. The days count from when the buyer paid (Razorpay's created_at, unix seconds),
// not from this check, so sending the same payment reply (or restoring) later can't stretch a 30-day unlock for ever.
export function issue(item, pid, payment, now, key) {
  const paidAt = Number.isFinite(payment.created_at) && payment.created_at > 0 ? payment.created_at * 1000 : now;
  const unlock = { item: item.unlocks, pid, exp: item.days ? paidAt + item.days * DAY : 0 };
  if (unlock.exp && unlock.exp <= now) return { expired: true, exp: unlock.exp };
  unlock.sig = unlockSig(unlock, key);
  return { unlock };
}

export function paidBody(item, pid, unlock, how) {
  const until = unlock.exp ? day(unlock.exp) : "";
  return { paid: true, payment_id: pid, unlock, back: item.app, app_name: item.app_name, item_name: item.name, until,
    message: `${how} for ${item.name}. Payment ID: ${pid}. Keep it in case you change phones.` };
}

export async function verifyPayment(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "verify")) return json(429, { error: "Too many tries. Please wait a minute; your payment is safe with Razorpay." });
  const k = keys(env), uk = unlockKey(env);
  if (!k || !uk) return json(503, { error: "Payments are not switched on yet." });
  const b = await readJson(req);
  const oid = b && String(b.razorpay_order_id || ""), pid = b && String(b.razorpay_payment_id || ""), sig = b && String(b.razorpay_signature || "");
  if (!b || !ID.test(oid) || !ID.test(pid) || !/^[a-f0-9]{64}$/.test(sig)) return json(400, { error: "That payment reply was not complete." });
  if (!same(signature(oid, pid, k.secret), sig)) return json(400, { error: `We could not confirm this payment. If money left your account, write to ${SUPPORT} with your payment ID.` });
  const [o, p] = await Promise.all([rzp(`/orders/${oid}`, k, { fetchImpl }), rzp(`/payments/${pid}`, k, { fetchImpl })]);
  const id = o.ok ? String((o.j.notes && o.j.notes.item) || "") : "", item = id && product(id);
  if (!item || !item.unlocks || !p.ok || p.j.order_id !== oid || !paidInFull(p.j, o.j, item)) {
    console.error("razorpay verify mismatch", o.status, p.status);
    log("verify_mismatch", { item: id, pid, status: 502 });
    return json(502, { error: `Your payment reached Razorpay but we could not check it just now. Write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  if (p.j.status !== "captured") {
    log("verify_pending", { item: id, pid, status: p.j.status });
    return json(202, { paid: false, status: p.j.status, payment_id: pid,
      message: `Razorpay has your payment and is confirming it. Keep this page open and tap "Check again" in a minute, or write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  const r = issue(item, pid, p.j, now, uk);
  if (r.expired) {
    log("verify_expired", { item: id, pid, status: 410 });
    return json(410, { paid: false, payment_id: pid,
      error: `This payment's ${item.days} days ended on ${day(r.exp)}. Questions? Write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  // Written down before the buyer's unlock goes back; the alert to Akhil waits at most 1.5 s and never blocks the sale.
  await recordSale({ pid, item: id, provider: "razorpay", amount: p.j.amount, currency: item.currency, mode: k.mode }, { store, env, fetchImpl, now, alertMs: 1500 });
  log("unlock_issued", { item: id, pid, status: 200 });
  return json(200, paidBody(item, pid, r.unlock, "Payment complete"));
}

// POST /apps/api/unlock {unlock}: is this stored unlock one the server signed, and still running? Never needs Razorpay.
// A refund made in the Razorpay or PayPal dashboard ends the unlock even without a refund webhook event (Akhil, 18 Dec 2026:
// "use all the existing ones": no new webhook just for refunds). An unlock check asks the payment company about the payment
// at most once per CHECK_MS (12 h) per payment, with a short wait; if it can't answer, the signed unlock still counts.
// The buyer's check never waits more than ms on the payment company; a slow answer counts as "not refunded" this time.
const capped = (p, ms) => Promise.race([p.catch(() => false), new Promise((r) => { const t = setTimeout(() => r(false), ms); if (t.unref) t.unref(); })]);
async function refundedNow(pid, { env, fetchImpl, store, now }) {
  if (now - await lastChecked(pid, store) < CHECK_MS) return false;
  let ended = false, asked = false;
  if (pid.startsWith("dd_")) {
    const k = dodoKeys(env);
    if (!k) return false;
    const r = await getDodoPayment(k, fromPid(pid), { fetchImpl, timeoutMs: 2500 });
    asked = r.ok;
    const st = r.ok ? dodoState(r.pay, String((r.pay.metadata && r.pay.metadata.item) || ""), String((r.pay.product_cart && r.pay.product_cart[0] && r.pay.product_cart[0].product_id) || "")) : "";
    if (st === "refunded" || st === "disputed") {
      await noteChecked(pid, store, now);
      await endSale({ pid, state: st, provider: "dodo" }, { store, env, fetchImpl, now, alertMs: 1500 });
      return true;
    }
  } else if (pid.startsWith("pay_")) {
    const k = keys(env);
    if (!k) return false;
    const r = await rzp(`/payments/${pid}`, k, { fetchImpl, timeoutMs: 2500 });
    asked = r.ok;
    ended = r.ok && (r.j.status === "refunded" || Number(r.j.amount_refunded) > 0);
  } else {
    const k = paypalKeys(env);
    if (!k) return false;
    const r = await getCapture(k, pid.slice(3), { fetchImpl });
    asked = r.ok;
    ended = r.ok && ENDED.has(r.capture.status);
  }
  if (asked) await noteChecked(pid, store, now);
  if (ended) await endSale({ pid, state: "refunded", provider: pid.startsWith("pay_") ? "razorpay" : "paypal" }, { store, env, fetchImpl, now, alertMs: 1500 });
  return ended;
}

export async function checkUnlock(req, { env = process.env, ip, now = Date.now(), store = null, fetchImpl = fetch } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "unlock", PAGE_LIMIT)) return json(429, { error: "Too many checks. Please wait a minute." });
  const key = unlockKey(env);
  if (!key) return json(503, { ok: false, error: "Unlocks are not switched on yet." });
  const b = await readJson(req), u = b && b.unlock;
  const shape = u && typeof u === "object" && typeof u.item === "string" && /^[a-z-]{2,30}$/.test(u.item)
    && PID.test(String(u.pid)) && Number.isSafeInteger(u.exp) && u.exp >= 0 && /^[a-f0-9]{64}$/.test(String(u.sig));
  if (!shape) return json(400, { ok: false, error: "That unlock is not complete." });
  const item = byUnlock(u.item);
  // A real unlock for a timed offer always has an end date; exp 0 ("no end") is only for lifetime offers.
  if (!item || (item.days > 0) !== (u.exp > 0) || !same(unlockSig(u, key), u.sig)) {
    log("unlock_refused", { item: u.item, pid: u.pid, status: 200 });
    return json(200, { ok: false });
  }
  if (u.exp && u.exp <= now) return json(200, { ok: false, expired: true, exp: u.exp });
  if (await isEnded(u.pid, store) || await capped(refundedNow(u.pid, { env, fetchImpl, store, now }), 3000)) {
    log("unlock_ended", { item: u.item, pid: u.pid, status: 200 });
    return json(200, { ok: false, refunded: true });
  }
  return json(200, { ok: true, item: u.item, exp: u.exp });
}

// POST /apps/api/restore {payment_id, unlocks}: the same signed unlock again, after Razorpay confirms the payment once more.
export async function restoreUnlock(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "restore", 10)) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const b = await readJson(req);
  const pid = b && String(b.payment_id || "").trim(), want = b && String(b.unlocks || "");
  if (!PID.test(pid || "")) return json(400, { error: "A payment ID starts with pay_ (Razorpay email), pp_ (shown after a PayPal payment) or dd_ (shown after a Dodo payment)." });
  if (!byUnlock(want)) return json(400, { error: "Unknown app." });
  if (await isEnded(pid, store)) return json(410, { paid: false, payment_id: pid, error: `This payment was refunded, so the unlock has ended. Questions? Write to ${SUPPORT}.` });
  if (pid.startsWith("pp_")) return restorePaypal(pid, want, { env, fetchImpl, now, store });
  if (pid.startsWith("dd_")) return confirmDodoPid(pid, { want, env, fetchImpl, now, store, how: "Restored" });
  const k = keys(env), uk = unlockKey(env);
  if (!k || !uk) return json(503, { error: "Restoring is not switched on yet. Please write to " + SUPPORT + " with your payment ID." });
  const p = await rzp(`/payments/${pid}`, k, { fetchImpl });
  if (p.status === 400 || p.status === 404) return json(404, { error: `We could not find that payment ID. Check it in the Razorpay email, or write to ${SUPPORT}.` });
  const oid = p.ok ? String(p.j.order_id || "") : "";
  const o = ID.test(oid) ? await rzp(`/orders/${oid}`, k, { fetchImpl }) : { ok: false, status: p.status, j: {} };
  const id = o.ok ? String((o.j.notes && o.j.notes.item) || "") : "", item = id && product(id);
  if (!p.ok || !o.ok) {
    log("restore_failed", { pid, status: p.status || o.status });
    return json(502, { error: `We could not reach Razorpay just now. Please try again in a minute, or write to ${SUPPORT} with your payment ID.` });
  }
  if (!item || item.unlocks !== want || !paidInFull(p.j, o.j, item)) {
    log("restore_mismatch", { item: id, pid, status: 409 });
    return json(409, { error: `That payment was not for this app. Questions? Write to ${SUPPORT} with your payment ID.` });
  }
  if (p.j.status === "refunded" || (Number.isInteger(p.j.amount_refunded) && p.j.amount_refunded > 0)) {
    log("restore_refunded", { item: id, pid, status: 410 });
    return json(410, { paid: false, payment_id: pid, error: `This payment was refunded, so the unlock has ended. Questions? Write to ${SUPPORT}.` });
  }
  if (p.j.status !== "captured") {
    return json(202, { paid: false, payment_id: pid, message: `Razorpay is still confirming this payment. Try again in a few minutes, or write to ${SUPPORT}.` });
  }
  const r = issue(item, pid, p.j, now, uk);
  if (r.expired) return json(410, { paid: false, payment_id: pid, error: `This payment's ${item.days} days ended on ${day(r.exp)}.` });
  await recordSale({ pid, item: id, provider: "razorpay", amount: p.j.amount, currency: item.currency, mode: k.mode }, { store, env, fetchImpl, now, alertMs: 1500 });
  log("unlock_restored", { item: id, pid, status: 200 });
  return json(200, paidBody(item, pid, r.unlock, "Restored"));
}

// ---------- PayPal (buyers outside India). Off until PAYPAL_CLIENT_ID / PAYPAL_CLIENT_SECRET are set in Netlify.
const secs = (iso) => { const t = Date.parse(String(iso || "")); return Number.isFinite(t) ? Math.floor(t / 1000) : 0; };
const ORIGIN = "https://kalpalabs.dpdns.org";

// POST /apps/api/paypal-order {item, age:"yes"} -> {approve}: the PayPal page where the buyer pays. Amount and currency come
// from catalog.json only. The return and cancel pages are always this site's own pay page, never one the browser names.
export async function createPaypal(req, { env = process.env, fetchImpl = fetch, ip, origin = ORIGIN, country = "" } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "order")) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const b = await readJson(req);
  const id = b && String(b.item || ""), p = b && product(id);
  if (!p) return json(400, { error: "Unknown item." });
  if (!p.on_sale) return json(409, { error: offLine(p) });
  if (!viaPaypal(p)) return json(400, { error: "This offer is paid with Razorpay." });
  // EU, EEA and UK: their VAT is due from the first sale, which only Dodo (seller of record) handles for us.
  if (viaDodoCountry(country)) return json(409, { error: "From the EU, EEA or UK, please pay on this page with Dodo Payments. Reload the page to see it." });
  const k = paypalKeys(env);
  if (!k || !unlockKey(env)) return json(503, { error: p.off || "Payments are not switched on yet. Please try again later." });
  if (b.age !== "yes") return json(400, { error: "Please tick the box first (18+, and the terms)." });
  const invoice = `app-${id}-${Date.now().toString(36)}-${randomBytes(3).toString("hex")}`.slice(0, 120);
  const r = await createPaypalOrder(k, p, id, { origin, fetchImpl, invoice, sheet: b.sheet === true });
  if (!r.ok) {
    log("paypal_order_failed", { item: id, status: r.status });
    return json(502, { error: "We could not start the PayPal payment. Nothing was charged. Please try again in a minute." });
  }
  log("paypal_order", { item: id, status: 200 });
  return json(200, { order_id: r.order_id, claim: makeClaim(unlockKey(env), "paypal", r.order_id), approve: r.approve });
}

// POST /apps/api/paypal-capture {order_id}: after the buyer approved on PayPal and came back. Captures once, checks the
// amount, currency and item, writes the sale down, then returns the signed unlock (pid = "pp_" + PayPal capture ID).
export async function capturePaypal(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "verify")) return json(429, { error: "Too many tries. Please wait a minute; your payment is safe with PayPal." });
  const k = paypalKeys(env), uk = unlockKey(env);
  if (!k || !uk) return json(503, { error: "Payments are not switched on yet." });
  const b = await readJson(req);
  const oid = b && String(b.order_id || "");
  if (!/^[A-Z0-9]{8,40}$/.test(oid)) return json(400, { error: "That PayPal reply was not complete." });
  const r = await capturePaypalOrder(k, oid, { fetchImpl });
  if (!r.ok) {
    log("paypal_capture_failed", { pid: oid, status: r.status });
    return json(r.status === 404 ? 404 : 502, { error: `We could not confirm the PayPal payment just now. If money left your account, write to ${SUPPORT} with PayPal order ${oid}.` });
  }
  const id = r.custom_id, item = product(id), c = r.capture;
  if (!item || !viaPaypal(item)) return json(409, { error: `That PayPal payment was not for a Kalpa app. Questions? Write to ${SUPPORT}.` });
  if (!c && r.order_status !== "COMPLETED") return json(409, { error: NOT_TAKEN });
  if (!c || c.status === "PENDING") {
    log("paypal_pending", { item: id, pid: oid, status: c ? c.status : r.order_status });
    return json(202, { paid: false, status: "pending", payment_id: oid,
      message: `PayPal has your payment and is still confirming it. Tap "Check again" in a few minutes, or write to ${SUPPORT} with PayPal order ${oid}.` });
  }
  if (!captureMatches(c, item)) {
    log("paypal_mismatch", { item: id, pid: oid, status: c.status });
    return json(409, { error: `PayPal did not confirm this payment (${String(c.status || "unknown").toLowerCase()}). Nothing unlocked. Questions? Write to ${SUPPORT} with PayPal order ${oid}.` });
  }
  const pid = `pp_${c.id}`;
  const out = issue(item, pid, { created_at: secs(c.create_time) }, now, uk);
  if (out.expired) return json(410, { paid: false, payment_id: pid, error: `This payment's ${item.days} days ended on ${day(out.exp)}.` });
  await recordSale({ pid, item: id, provider: "paypal", amount: item.amount, currency: item.currency, mode: k.mode }, { store, env, fetchImpl, now, alertMs: 1500 });
  log("unlock_issued", { item: id, pid, status: 200 });
  return json(200, paidBody(item, pid, out.unlock, "Payment complete"));
}

async function restorePaypal(pid, want, { env, fetchImpl, now, store }) {
  const k = paypalKeys(env), uk = unlockKey(env);
  if (!k || !uk) return json(503, { error: `Restoring PayPal payments is not switched on yet. Please write to ${SUPPORT} with your payment ID.` });
  const r = await getCapture(k, pid.slice(3), { fetchImpl });
  if (r.status === 404) return json(404, { error: `We could not find that payment ID. Check it, or write to ${SUPPORT}.` });
  if (!r.ok) return json(502, { error: `We could not reach PayPal just now. Please try again in a minute, or write to ${SUPPORT} with your payment ID.` });
  const c = r.capture, item = product(String(c.custom_id || ""));
  if (!item || item.unlocks !== want) return json(409, { error: `That payment was not for this app. Questions? Write to ${SUPPORT} with your payment ID.` });
  if (ENDED.has(c.status)) return json(410, { paid: false, payment_id: pid, error: `This payment was refunded, so the unlock has ended. Questions? Write to ${SUPPORT}.` });
  if (!captureMatches(c, item)) return json(202, { paid: false, payment_id: pid, message: `PayPal is still confirming this payment. Try again in a few minutes, or write to ${SUPPORT}.` });
  const out = issue(item, pid, { created_at: secs(c.create_time) }, now, uk);
  if (out.expired) return json(410, { paid: false, payment_id: pid, error: `This payment's ${item.days} days ended on ${day(out.exp)}.` });
  await recordSale({ pid, item: c.custom_id, provider: "paypal", amount: item.amount, currency: item.currency, mode: k.mode }, { store, env, fetchImpl, now, alertMs: 1500 });
  log("unlock_restored", { item: c.custom_id, pid, status: 200 });
  return json(200, paidBody(item, pid, out.unlock, "Restored"));
}

// ---------- Dodo Payments (buyers in the EU, EEA and UK; seller of record). Off until set up, see dodo.mjs.

// POST /apps/api/dodo-checkout {item, age:"yes", waive:"yes"} -> {checkout_url}: Dodo's page, where the buyer pays (price and VAT
// from the Dodo product, which matches catalog.json). waive = "deliver now, and I lose my 14-day right to cancel" (EU CRD
// Art 16(m), UK CCRs reg 37), ticked before paying; it rides on the payment's metadata as the record.
export async function createDodo(req, { env = process.env, fetchImpl = fetch, ip, origin = ORIGIN } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "order")) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const b = await readJson(req);
  const id = b && String(b.item || ""), p = b && product(id);
  if (!p) return json(400, { error: "Unknown item." });
  if (!p.on_sale) return json(409, { error: offLine(p) });
  if (!viaPaypal(p)) return json(400, { error: "This offer is paid with Razorpay." });
  const k = dodoKeys(env), prod = dodoProduct(env, id);
  if (!k || !prod || !unlockKey(env)) return json(503, { error: "Paying from the EU, EEA or UK opens soon. Nothing was charged." });
  if (b.age !== "yes" || b.waive !== "yes") return json(400, { error: "Please tick both boxes first." });
  const r = await createDodoCheckout(k, prod, id, { origin, fetchImpl });
  if (!r.ok) {
    log("dodo_checkout_failed", { item: id, status: r.status });
    return json(502, { error: "We could not open the Dodo checkout. Nothing was charged. Please try again in a minute." });
  }
  log("dodo_checkout", { item: id, status: 200 });
  return json(200, { checkout_url: r.url });
}

// The one check behind confirm and restore: Dodo is asked for the payment, and only "succeeded" for this offer's own Dodo
// product counts. Our payment ID is "dd_" + Dodo's ID without its "pay_" (dodo.mjs), so it never looks like Razorpay's.
async function confirmDodoPid(pid, { want = "", env, fetchImpl, now, store, how }) {
  const k = dodoKeys(env), uk = unlockKey(env);
  if (!k || !uk) return json(503, { error: `Dodo payments are not switched on yet. Please write to ${SUPPORT} with your payment ID.` });
  const r = await getDodoPayment(k, fromPid(pid), { fetchImpl });
  if (r.status === 400 || r.status === 404) return json(404, { error: `We could not find that payment ID. Check it, or write to ${SUPPORT}.` });
  if (!r.ok) {
    log("dodo_check_failed", { pid, status: r.status });
    return json(502, { error: `We could not reach Dodo just now. Please try again in a minute, or write to ${SUPPORT} with payment ID ${pid}.` });
  }
  const pay = r.pay, id = String((pay.metadata && pay.metadata.item) || ""), item = product(id);
  if (!item || !viaPaypal(item) || (want && item.unlocks !== want)) return json(409, { error: `That payment was not for this app. Questions? Write to ${SUPPORT} with your payment ID.` });
  const st = dodoState(pay, id, dodoProduct(env, id));
  if (st === "mismatch") { log("dodo_mismatch", { item: id, pid, status: 409 }); return json(409, { error: `That payment was not for this app. Questions? Write to ${SUPPORT} with your payment ID.` }); }
  if (st === "refunded" || st === "disputed") {
    await endSale({ pid, state: st, provider: "dodo", item: id }, { store, env, fetchImpl, now, alertMs: 1500 });
    return json(410, { paid: false, payment_id: pid, error: `This payment was refunded, so the unlock has ended. Questions? Write to ${SUPPORT}.` });
  }
  if (st === "pending") return json(202, { paid: false, payment_id: pid, message: `Dodo is still confirming this payment. Tap "Check again" in a few minutes, or write to ${SUPPORT} with payment ID ${pid}.` });
  if (st !== "paid") return json(409, { error: `Dodo did not confirm this payment (${String(pay.status || "unknown").replace(/_/g, " ")}). Nothing unlocked, and nothing more was charged. Questions? Write to ${SUPPORT}.` });
  const out = issue(item, pid, { created_at: secs(pay.created_at) }, now, uk);
  if (out.expired) return json(410, { paid: false, payment_id: pid, error: `This payment's ${item.days} days ended on ${day(out.exp)}.` });
  const amount = Number.isSafeInteger(pay.total_amount) ? pay.total_amount : item.amount;
  const currency = /^[A-Z]{3}$/.test(String(pay.currency || "")) ? pay.currency : item.currency;
  await recordSale({ pid, item: id, provider: "dodo", amount, currency, mode: k.mode }, { store, env, fetchImpl, now, alertMs: 1500 });
  log(how === "Restored" ? "unlock_restored" : "unlock_issued", { item: id, pid, status: 200 });
  return json(200, paidBody(item, pid, out.unlock, how));
}

// POST /apps/api/dodo-confirm {payment_id}: after the buyer paid on Dodo and came back (Dodo adds payment_id to the return link).
export async function confirmDodo(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "verify")) return json(429, { error: "Too many tries. Please wait a minute; your payment is safe with Dodo." });
  const b = await readJson(req);
  const dodoId = b && String(b.payment_id || "");
  if (!DODO_PAY_ID.test(dodoId)) return json(400, { error: "That Dodo reply was not complete." });
  return confirmDodoPid(toPid(dodoId), { env, fetchImpl, now, store, how: "Payment complete" });
}

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// ---------- the checkout look (pro design pass, 18 Dec 2026), shared with the QR stand page (stand.mjs) ----------
// Modelled on a hosted checkout: order summary first, one form, one full-width pay button, a trust line under it.
// The page carries its own critical CSS (the Kalpa tokens, copied from 00-hq/design/tokens.css, and the site's own fonts),
// so it never falls back to a default serif and browser-default controls when /apps/tokens.css is slow or missing.
// Icons: inline SVG, 24 px grid, 1.75 stroke, round caps (drawn for Kalpa).
const svg = (d) => `<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
export const ICON = {
  back: svg('<path d="M15 5l-7 7 7 7"/>'),
  down: svg('<path d="M6 9l6 6 6-6"/>'),
  lock: svg('<rect x="4.5" y="10.5" width="15" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>'),
  check: svg('<path d="M5 12.5l4.5 4.5L19 7.5"/>'),
  clock: svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>'),
  restore: svg('<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3"/><path d="M4.5 4.5v4h4"/>'),
  mail: svg('<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="M4 7l8 6 8-6"/>'),
  truck: svg('<path d="M3.5 6.5h10v10h-10z"/><path d="M13.5 10h4l3 3.5v3h-7"/><circle cx="7.5" cy="17.5" r="1.75"/><circle cx="17" cy="17.5" r="1.75"/>'),
};
const TOKENS_LIGHT = "--bg:#FAFAF8;--panel:#FFFFFF;--fg:#1E2A1F;--muted:#5A6152;--rule:#E5E5E1;--soft:#F1F1EE;--accent:#2F6A3A;--accent-fg:#FFFFFF;--gold:#C38E12;--ok:#2C7A43;--warn:#A06400;--bad:#B13A2D;--hero:#1D3A25;--hero-fg:#F4EEDC";
const TOKENS_DARK = "--bg:#0F1912;--panel:#16231A;--fg:#ECE7D8;--muted:#A8B39B;--rule:#2A3A2D;--soft:#1D2C21;--accent:#8FCB8C;--accent-fg:#0F1912;--gold:#E8B64A;--ok:#6FD08F;--warn:#E8B64A;--bad:#F07A6B;--hero:#17301F;--hero-fg:#F4EEDC";
// Inline tokens come first and /apps/tokens.css (the same values) after, so either one alone gives the designed page.
export const CHECKOUT_TOKENS = `<style>
:root{${TOKENS_LIGHT};--f-display:"Rozha One","Noto Serif",Georgia,serif;--f-body:"Anek Latin","Anek Telugu",ui-sans-serif,-apple-system,"Segoe UI",Roboto,sans-serif;--f-mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;--r-s:8px;--r-m:12px;--r-l:18px;--shadow:0 1px 0 color-mix(in srgb,var(--fg) 6%,transparent),0 10px 24px -18px color-mix(in srgb,var(--accent) 55%,transparent);color-scheme:light}
@media (prefers-color-scheme: dark) and (max-width: 0px){:root{${TOKENS_DARK};color-scheme:dark}}
</style>
<link rel="preload" href="/fonts/anek-latin-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>`;
export const CHECKOUT_CSS = `@font-face{font-family:"Rozha One";src:url(/fonts/rozha-one-latin-400-normal.woff) format("woff");font-weight:400;font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-400-normal.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-600-normal.woff) format("woff");font-weight:500 600;font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-700-normal.woff) format("woff");font-weight:700;font-display:swap}
*{box-sizing:border-box}[hidden]{display:none!important}html{-webkit-text-size-adjust:100%}
.links{display:flex;flex-wrap:wrap;gap:0 16px;margin:0 0 4px}.links a{display:inline-flex;align-items:center;min-height:44px;color:var(--accent)}
body{margin:0;background:var(--bg);color:var(--fg);font:400 16px/1.5 var(--f-body);-webkit-font-smoothing:antialiased}
a{color:var(--accent)}p{margin:0}
.i{width:20px;height:20px;flex:none}
:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.top{background:var(--panel);border-bottom:1px solid var(--rule)}
.top-in{max-width:560px;margin:0 auto;padding:4px 20px;min-height:56px;display:flex;align-items:center;justify-content:space-between;gap:12px}
.back{display:inline-flex;align-items:center;gap:4px;min-height:44px;margin-left:-6px;padding:0 6px;border-radius:var(--r-s);color:var(--fg);font-weight:600;font-size:15px;text-decoration:none}
.sec{display:inline-flex;align-items:center;gap:6px;color:var(--muted);font-weight:600;font-size:13px;white-space:nowrap}.sec .i{width:16px;height:16px;color:var(--ok)}
main{max-width:560px;margin:0 auto;padding:20px 20px 48px}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-l);box-shadow:var(--shadow);padding:20px}
h1,h2{font-family:var(--f-display);font-weight:400;line-height:1.2;margin:0}h1{font-size:24px}h2{font-size:20px}
.sum .for{color:var(--muted);font-size:14px;font-weight:600;margin:0 0 4px}
.price{display:flex;align-items:baseline;gap:8px;margin:16px 0 0;font:400 40px/1 var(--f-display);font-variant-numeric:lining-nums tabular-nums}
.price small{font:600 14px/1.2 var(--f-body);color:var(--muted)}
.what{color:var(--muted);margin:12px 0 0;max-width:62ch}
.ticks{list-style:none;margin:16px 0 0;padding:16px 0 0;border-top:1px solid var(--rule);display:grid;gap:8px}
.ticks li{display:flex;align-items:flex-start;gap:12px}.ticks .i{color:var(--ok);margin-top:2px}
.step{margin-top:24px}
label.tick{display:flex;align-items:center;gap:12px;min-height:56px;padding:12px 16px;border:1px solid var(--rule);border-radius:var(--r-m);background:var(--panel);font-weight:600;cursor:pointer}
label.tick:has(input:checked){border-color:var(--accent);background:color-mix(in srgb,var(--accent) 8%,var(--panel))}
input[type=checkbox]{appearance:none;-webkit-appearance:none;width:22px;height:22px;flex:none;margin:0;border:2px solid var(--muted);border-radius:6px;background:var(--panel);display:grid;place-content:center;cursor:pointer}
input[type=checkbox]::before{content:"";width:12px;height:12px;background:var(--accent-fg);clip-path:polygon(14% 44%,0 65%,50% 100%,100% 16%,80% 0,43% 62%);transform:scale(0);transition:transform .15s cubic-bezier(.2,.8,.2,1)}
input[type=checkbox]:checked{background:var(--accent);border-color:var(--accent)}input[type=checkbox]:checked::before{transform:scale(1)}
.btn{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:52px;margin:16px 0 0;padding:12px 20px;border:1px solid var(--rule);border-radius:999px;background:var(--panel);color:var(--accent);font:700 17px/1.2 var(--f-body);text-decoration:none;cursor:pointer;transition:background-color .15s cubic-bezier(.2,.8,.2,1)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-fg)}
@media (hover:hover){.btn:hover{background:var(--soft)}.btn.primary:hover{background:color-mix(in srgb,var(--accent) 86%,var(--fg))}}
.btn:disabled,.btn.primary:disabled{background:var(--soft);border-color:var(--rule);color:var(--muted);cursor:not-allowed}
.why{display:none;margin:8px 0 0;font-size:14px;color:var(--muted);text-align:center}
#buy:has(#age:not(:checked)) .why{display:block}
#msg,#rmsg{min-height:24px;margin:12px 0 0}.bad{color:var(--bad);font-weight:600}.ok{color:var(--ok);font-weight:700}.mute{color:var(--muted)}
.trust{display:flex;align-items:flex-start;gap:8px;margin:16px 0 0;color:var(--muted);font-size:14px}.trust .i{width:18px;height:18px;margin-top:1px;color:var(--ok)}
.trust b{color:var(--fg);font-weight:600}
.notice{display:flex;align-items:flex-start;gap:12px;margin:20px 0 0;padding:16px;border-radius:var(--r-m);background:var(--soft)}.notice .i{color:var(--warn);margin-top:2px}
.notice b{font-weight:600}
.restore{margin:24px 0 0;border-top:1px solid var(--rule)}
.restore summary{display:flex;align-items:center;gap:8px;min-height:48px;list-style:none;cursor:pointer;color:var(--accent);font-weight:600}
.restore summary::-webkit-details-marker{display:none}.restore summary .i:last-child{margin-left:auto;transition:transform .15s cubic-bezier(.2,.8,.2,1)}
.restore[open] summary .i:last-child{transform:rotate(180deg)}
.restore > p{color:var(--muted);font-size:15px;margin:0 0 16px}
label.f,label[for]{display:block;font-weight:600;font-size:15px;margin:0 0 8px}
input[type=text],input[type=email],input[type=tel],input[type=url],textarea{width:100%;min-height:48px;padding:12px;border:1px solid var(--rule);border-radius:var(--r-m);background:var(--bg);color:var(--fg);font:400 16px/1.3 var(--f-body)}
input:focus-visible,textarea:focus-visible{outline:3px solid var(--gold);outline-offset:1px;border-color:var(--accent)}
#rpid{font-family:var(--f-mono);font-variant-numeric:slashed-zero}
.help{display:flex;align-items:flex-start;gap:8px;margin:24px 0 0;color:var(--muted);font-size:15px}.help .i{margin-top:2px}
.help a{display:inline-flex;align-items:center;min-height:44px;margin:-12px 0;overflow-wrap:anywhere}
.foot{display:flex;flex-wrap:wrap;gap:0 20px;margin:32px 0 0;padding:16px 0 0;border-top:1px solid var(--rule)}
.foot a{display:inline-flex;align-items:center;min-height:44px;color:var(--muted);font-size:14px}
.done{border-color:var(--ok)}.done .mark{display:inline-grid;place-items:center;width:48px;height:48px;margin:0 0 16px;border-radius:50%;background:var(--ok);color:var(--accent-fg)}
.done .mark .i{width:28px;height:28px;stroke-width:2.5}
.done .ticks{border-top:0;padding-top:0}
.skel{display:inline-block;vertical-align:middle;height:12px;width:40%;border-radius:6px;background:linear-gradient(90deg,var(--rule),var(--soft) 50%,var(--rule));background-size:200% 100%;animation:s 1.2s linear infinite}
@keyframes s{to{background-position:-200% 0}}@media (prefers-reduced-motion:reduce){.skel{animation:none}input[type=checkbox]::before,.btn,.restore summary .i{transition:none}}`;
// one row of footer links, 44 px tall (brief rule 14); no address, nothing internal
export const CHECKOUT_FOOT = `<nav class="foot" aria-label="Kalpa Labs"><a href="/">Kalpa Labs</a><a href="/privacy">Privacy notice</a></nav>`;

export function payPage(id, { env = process.env, nonce = randomBytes(16).toString("base64"), ip, country = "" } = {}) {
  if (ip && limited(ip, Date.now(), "page", PAGE_LIMIT)) return new Response("Too many requests. Please wait a minute.",
    { status: 429, headers: { "content-type": "text/plain; charset=utf-8", "retry-after": "60" } });
  const p = product(id);
  if (!p) return new Response(`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Not found · Kalpa Labs</title>${CHECKOUT_TOKENS}<style>${CHECKOUT_CSS}</style></head><body><main><h1>Not found</h1><p class="what">This checkout page does not exist.</p><a class="btn primary" href="/">Kalpa Labs home</a></main></body></html>`,
    { status: 404, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
  if (p.kind === "stand") return new Response(null, { status: 302, headers: { location: "/apps/stand/", "cache-control": "no-store" } });
  const { via: seller, live } = sellerOf(id, country, env), dd = seller === "dodo", pp = seller === "paypal", on = p.on_sale && live, cost = price(p);
  const gone = !p.on_sale && !!p.paused, anyLive = (ready(env) || paypalReady(env) || !!dodoKeys(env)) && !gone, back = gone ? "/" : p.app;
  const why = !p.on_sale ? `<p id="off"><b>${esc(offLine(p))}</b></p>`
    : dd ? `<p id="off"><b>Paying from the EU, EEA or UK opens soon.</b> Nothing is charged until then.</p>`
    : pp && p.off ? `<p id="off"><b>${esc(p.off)}</b></p>` : `<p id="off"><b>Payments open soon.</b> Please check back shortly.</p>`;
  const via = dd ? "Dodo Payments" : pp ? "PayPal" : "Razorpay";
  // What you get: the catalog's own line plus facts the page already promises (length, one payment, restore by payment ID).
  const ticks = [p.days ? `Works on this ${p.device || "phone"} for ${p.days} days` : "Yours to keep, no end date", "One payment, no subscription",
    `Bring it back on another ${p.device || "phone"} with your payment ID`].map((t) => `<li>${ICON.check}<span>${t}</span></li>`).join("");
  // Kalpa design system: tokens (staged at /apps/tokens.css by stage_apps.sh, and inline above), the site's own fonts, tap feedback.
  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>Pay for ${esc(p.name)} · Kalpa Labs</title>
${CHECKOUT_TOKENS}
<link rel="stylesheet" href="/apps/tokens.css"><link rel="stylesheet" href="/tap.css"><link rel="stylesheet" href="/motion.css">
<style>
${CHECKOUT_CSS}
</style></head><body>
<header class="top"><div class="top-in"><a class="back" id="back" href="${esc(back)}">${ICON.back}${esc(gone ? "Kalpa Labs home" : p.app_name)}</a>${on ? `<span class="sec">${ICON.lock}Secure checkout</span>` : ""}</div></header>
<main>
<div id="buy">
<section class="card sum" aria-labelledby="itemH">${p.name.includes(p.app_name) ? "" : `<p class="for">${esc(p.app_name)}</p>`}<h1 id="itemH">${esc(p.name)}</h1>
<p class="price">${cost}</p>
<p class="what">${esc(p.what)}</p>
<ul class="ticks">${ticks}</ul></section>
${on ? `<div class="step"><p class="links"><a href="/terms">Terms</a><a href="/refunds">Refund and cancellation policy</a><a href="/shipping">Delivery policy</a><a href="/privacy">Privacy notice</a></p>
<label class="tick"><span class="kl-m-box"><input type="checkbox" id="age"><svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" d="M3.5 8.5l3 3 6-6.5"/></svg></span><span>I am 18 or older${p.unlocks === "kids-pack" ? ", and I am the parent or guardian" : ""}, and I agree to the Terms, Refund and cancellation policy and Delivery policy above.</span></label>
${dd ? `<label class="tick"><span class="kl-m-box"><input type="checkbox" id="waive"><svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" d="M3.5 8.5l3 3 6-6.5"/></svg></span><span>I want my purchase delivered now, and I understand that I lose my 14-day right to cancel once delivery starts.</span></label>` : ""}
<button id="pay" class="btn primary" type="button" disabled>Pay ${cost} with ${via}</button>
<p class="why">Tick ${dd ? "both boxes" : "the box"} above to pay.</p>
<p class="trust">${ICON.lock}<span><b>Secured by ${via}.</b> ${dd ? "Dodo Payments sells this to buyers in the EU, EEA and UK for us and handles the VAT; its page shows the final price, with any VAT, before you pay. We never see your card." : pp ? "Pay with a PayPal account or a card on PayPal's page. We never see your card." : "Payments are handled by Razorpay; we never see your card or UPI PIN."}</span></p></div>`
    : `<div class="notice">${ICON.clock}${why}</div><a class="btn" href="${esc(back)}">${gone ? "Kalpa Labs home" : `Back to ${esc(p.app_name)}`}</a>`}
<p id="msg" role="status" aria-live="polite"></p></div>
<section class="card done" id="done" hidden aria-labelledby="doneH">
<span class="mark" aria-hidden="true">${ICON.check}</span><h2 id="doneH" tabindex="-1">Payment complete</h2>
<p id="doneWhat" class="what"></p>
<p class="what">Paid <b id="doneAmt">${esc(cost)}</b></p>
<ul class="ticks"><li>${ICON.mail}<span>Receipt: ${via} emails it to you.</span></li>
<li>${ICON.restore}<span>Your payment ID: <b id="donePid"></b>. Keep it: it brings the unlock back on another phone or browser.</span></li>
<li>${ICON.check}<span>Added ${esc(p.app_name)} to your iPhone Home Screen? Open it there and use "Paid already? Restore" with this payment ID.</span></li></ul>
<a class="btn primary" id="next" href="${esc(back)}">${esc(p.next || `Open ${p.app_name}`)}</a></section>
${anyLive ? `<details class="restore" id="rs"><summary>${ICON.restore}Paid already? Restore it here${ICON.down}</summary>
<p>For a new phone, another browser, cleared data, or a page that closed after paying.</p>
<label for="rpid">Payment ID (starts with pay_ in the Razorpay email, or pp_ or dd_, shown after a PayPal or Dodo payment)</label>
<input type="text" id="rpid" autocomplete="off" autocapitalize="off" spellcheck="false" inputmode="text" maxlength="44" placeholder="pay_">
<button id="rbtn" class="btn" type="button">Restore</button><p id="rmsg" role="status" aria-live="polite"></p></details>` : ""}
<p class="help">${ICON.mail}<span>Something wrong? Write to <a href="mailto:${SUPPORT}">${SUPPORT}</a> with your payment ID.</span></p>
${CHECKOUT_FOOT}
</main>
<script nonce="${nonce}" src="/tap.js" defer></script><script nonce="${nonce}" src="/motion.js" defer></script>
${on && !pp && !dd ? `<script nonce="${nonce}" src="https://checkout.razorpay.com/v1/checkout.js" defer></script>` : ""}
${anyLive ? `<script nonce="${nonce}">
(function(){var item=${JSON.stringify(id)},unl=${JSON.stringify(p.unlocks)},age=document.getElementById("age"),pay=document.getElementById("pay"),msg=document.getElementById("msg"),busy=false,pending=null;
function say(el,t,cls){el.className=cls||"";el.textContent=t}
function wait(el){el.className="";var k=document.createElement("span");k.className="skel";k.setAttribute("aria-hidden","true");var w=document.createElement("span");w.className="mute";w.textContent=" Working…";el.replaceChildren(k,w)}
function post(u,b){return fetch(u,{method:"POST",signal:AbortSignal.timeout?AbortSignal.timeout(20000):undefined,headers:{"content-type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json().catch(function(){return {error:"Unexpected reply. Please try again."}}).then(function(j){j._s=r.status;return j})})}
function fmt(ms){try{return new Date(ms).toLocaleDateString(undefined,{day:"numeric",month:"short",year:"numeric"})}catch(e){return new Date(ms).toISOString().slice(0,10)}}
function success(v,fresh){try{localStorage.setItem("kalpa-unlock:"+v.unlock.item,JSON.stringify(v.unlock))}catch(e){}${p.extension ? `try{chrome.runtime.sendMessage(${JSON.stringify(p.extension)},{type:"app-unlock",unlock:v.unlock},function(){void chrome.runtime.lastError})}catch(e){}` : ""}
 document.getElementById("buy").hidden=true;var rs=document.getElementById("rs");if(rs)rs.hidden=true;document.getElementById("back").hidden=true;
 document.getElementById("doneWhat").textContent=(v.unlock.exp?${JSON.stringify("Unlocked " + (p.where || "in this browser") + " until ")}+fmt(v.unlock.exp)+".":${JSON.stringify("Unlocked " + (p.where || "in this browser") + ".")})+${JSON.stringify(p.done_note ? " " + p.done_note : "")};
 document.getElementById("donePid").textContent=v.payment_id;var d=document.getElementById("done");d.hidden=false;document.getElementById("doneH").focus();
 var M=window.KlMotion;if(fresh&&M){M.count(document.getElementById("doneAmt"),${p.amount / 100},{prefix:${JSON.stringify(p.currency === "INR" ? "₹" : p.currency === "USD" ? "$" : "")},suffix:${JSON.stringify(p.currency === "INR" || p.currency === "USD" ? "" : " " + p.currency)},decimals:${p.currency === "INR" && p.amount % 100 === 0 ? 0 : 2}});M.confetti(d.querySelector(".mark")||d)}}
${on && pp ? `age.addEventListener("change",function(){pay.disabled=!age.checked||busy});
var q=new URLSearchParams(location.search),tok=q.get("token")||"";
function cap(){busy=true;pay.disabled=true;wait(msg);post("/apps/api/paypal-capture",{order_id:tok}).then(function(v){busy=false;
 if(v.paid&&v.unlock){history.replaceState(null,"",location.pathname);success(v,true)}
 else if(v.message){say(msg,v.message,"");pay.textContent="Check again";pay.disabled=false;pending=tok}
 else{say(msg,v.error||"We could not confirm the PayPal payment. Write to ${SUPPORT} with PayPal order "+tok+".","bad");pay.disabled=!age.checked}})
 .catch(function(){busy=false;pending=tok;say(msg,"Network problem while confirming. Tap Check again. PayPal order: "+tok+".","bad");pay.textContent="Check again";pay.disabled=false})}
if(q.get("pp")==="return"&&/^[A-Z0-9]{8,40}$/.test(tok))cap();
else if(q.get("pp")==="cancel"){history.replaceState(null,"",location.pathname);say(msg,"Payment cancelled on PayPal. Nothing was charged. You can try again.","")}
pay.addEventListener("click",function(){if(busy)return;if(pending){cap();return}if(!age.checked)return;if(!navigator.onLine){say(msg,"You seem to be offline. Connect to the internet and try again.","bad");return}
busy=true;pay.disabled=true;wait(msg);
post("/apps/api/paypal-order",{item:item,age:"yes"}).then(function(o){if(o.error||!o.approve){busy=false;pay.disabled=!age.checked;say(msg,o.error||"Could not start the payment. Nothing was charged.","bad");return}
var w=document.createElement("span");w.className="mute";w.textContent="Opening PayPal…";msg.replaceChildren(w);location.assign(o.approve)})
.catch(function(){busy=false;pay.disabled=!age.checked;say(msg,"Network problem. Nothing was charged. Please try again.","bad")})});` : ""}
${on && dd ? `var wv=document.getElementById("waive");function ok2(){return age.checked&&wv.checked}
age.addEventListener("change",function(){pay.disabled=(!ok2()&&!pending)||busy});wv.addEventListener("change",function(){pay.disabled=(!ok2()&&!pending)||busy});
var q=new URLSearchParams(location.search),did=q.get("payment_id")||"";
function conf(){busy=true;pay.disabled=true;wait(msg);post("/apps/api/dodo-confirm",{payment_id:did}).then(function(v){busy=false;
 if(v.paid&&v.unlock){history.replaceState(null,"",location.pathname);success(v,true)}
 else if(v.message){say(msg,v.message,"");pay.textContent="Check again";pay.disabled=false;pending=did}
 else{say(msg,v.error||"We could not confirm the Dodo payment. Write to ${SUPPORT} with Dodo payment "+did+".","bad");pay.disabled=!ok2()}})
 .catch(function(){busy=false;pending=did;say(msg,"Network problem while confirming. Tap Check again. Dodo payment: "+did+".","bad");pay.textContent="Check again";pay.disabled=false})}
if(q.get("dd")==="return"&&/^pay_[A-Za-z0-9]{6,40}$/.test(did)){if(q.get("status")&&q.get("status")!=="succeeded"&&q.get("status")!=="processing"){history.replaceState(null,"",location.pathname);say(msg,"The payment on Dodo did not go through. Nothing was charged for this try. You can try again.","")}else conf()}
pay.addEventListener("click",function(){if(busy)return;if(pending){conf();return}if(!ok2())return;if(!navigator.onLine){say(msg,"You seem to be offline. Connect to the internet and try again.","bad");return}
busy=true;pay.disabled=true;wait(msg);
post("/apps/api/dodo-checkout",{item:item,age:"yes",waive:"yes"}).then(function(o){if(o.error||!o.checkout_url){busy=false;pay.disabled=!ok2();say(msg,o.error||"Could not start the payment. Nothing was charged.","bad");return}
var w=document.createElement("span");w.className="mute";w.textContent="Opening Dodo Payments…";msg.replaceChildren(w);location.assign(o.checkout_url)})
.catch(function(){busy=false;pay.disabled=!ok2();say(msg,"Network problem. Nothing was charged. Please try again.","bad")})});` : ""}
${on && !pp && !dd ? `age.addEventListener("change",function(){pay.disabled=(!age.checked&&!pending)||busy});
function done(){busy=false;pay.disabled=!age.checked}
function check(r){pending=null;wait(msg);post("/apps/api/verify",r).then(function(v){busy=false;
 if(v.paid&&v.unlock){success(v,true)}
 else if(v.message){pending=r;say(msg,v.message,"");pay.textContent="Check again";pay.disabled=false}
 else{say(msg,v.error||"We could not confirm the payment. Write to ${SUPPORT} with your payment ID: "+r.razorpay_payment_id,"bad")}})
 .catch(function(){busy=false;say(msg,"Network problem while confirming. Your payment ID is "+r.razorpay_payment_id+". Tap Check again, or write to ${SUPPORT}.","bad");pending=r;pay.textContent="Check again";pay.disabled=false})}
pay.addEventListener("click",function(){if(busy)return;if(pending){busy=true;pay.disabled=true;check(pending);return}if(!age.checked)return;if(!navigator.onLine){say(msg,"You seem to be offline. Connect to the internet and try again.","bad");return}
if(typeof Razorpay!=="function"){say(msg,"The payment window did not load. Check your internet and reload this page.","bad");return}
busy=true;pay.disabled=true;wait(msg);
post("/apps/api/order",{item:item,age:"yes"}).then(function(o){if(o.error||!o.order_id){say(msg,o.error||"Could not start the payment. Nothing was charged.","bad");done();return}
var rz=new Razorpay({key:o.key,amount:o.amount,currency:o.currency,name:o.name,description:o.description,order_id:o.order_id,notes:{item:item},theme:{color:"#2f6b3a"},
modal:{ondismiss:function(){if(busy){say(msg,"Payment cancelled. Nothing was charged. You can try again.","");done()}}},handler:check});
rz.on("payment.failed",function(e){var d=e&&e.error&&e.error.description;say(msg,"Payment failed"+(d?": "+d:"")+". Nothing was charged for this try. You can try again with another method.","bad");done()});
rz.open()}).catch(function(){say(msg,"Network problem. Nothing was charged. Please try again.","bad");done()})});` : ""}
var rb=document.getElementById("rbtn"),ri=document.getElementById("rpid"),rm=document.getElementById("rmsg"),rbusy=false;
rb.addEventListener("click",function(){if(rbusy)return;var v=ri.value.trim();
 if(!/^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/.test(v)){say(rm,"A payment ID starts with pay_ (in the Razorpay email), or pp_ or dd_ (shown after a PayPal or Dodo payment).","bad");ri.focus();return}
 rbusy=true;rb.disabled=true;wait(rm);
 post("/apps/api/restore",{payment_id:v,unlocks:unl}).then(function(j){rbusy=false;rb.disabled=false;if(j.paid&&j.unlock){success(j)}else{say(rm,j.error||j.message||"We could not restore it. Please try again.","bad")}})
 .catch(function(){rbusy=false;rb.disabled=false;say(rm,"Network problem. Please check your internet and try again.","bad")})});
})();
</script>` : ""}
</body></html>`;
  const csp = ["default-src 'none'", `script-src 'nonce-${nonce}' https://checkout.razorpay.com`, "style-src 'self' 'unsafe-inline' https://checkout.razorpay.com",
    "img-src 'self' data: https://*.razorpay.com", "font-src 'self' https://*.razorpay.com", "connect-src 'self' https://*.razorpay.com",
    "frame-src https://api.razorpay.com https://checkout.razorpay.com", "base-uri 'none'", "form-action 'none'", "object-src 'none'", "frame-ancestors 'none'"].join("; ");
  return new Response(html, { status: 200, headers: {
    "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "content-security-policy": csp, "x-robots-tag": "noindex",
    "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "x-frame-options": "DENY", "cross-origin-opener-policy": "same-origin-allow-popups",
    "strict-transport-security": "max-age=31536000", "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=(self \"https://api.razorpay.com\" \"https://checkout.razorpay.com\")" } });
}
