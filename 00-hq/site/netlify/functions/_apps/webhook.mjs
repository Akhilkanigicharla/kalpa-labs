// Server-side events for the app checkout (Payments cases 2, 10 and 11; 18 Dec 2026). The pay page already unlocks while
// the buyer's tab is open; these hooks add what a tab cannot: a sale written down even when the tab closed after paying,
// and a refund or lost dispute that ends the unlock. Both always answer 200 to a correctly signed event, even when the
// Telegram line fails, so the payment company never retries for hours or switches the hook off (lesson from the 17 Dec
// kit sale, PR 103).
//
// Razorpay (POST /apps/api/webhook): HMAC-SHA256 of the raw body with RAZORPAY_WEBHOOK_SECRET in X-Razorpay-Signature.
//   payment.captured / order.paid -> sale; refund.created / refund.processed -> refunded; payment.dispute.lost -> disputed.
//   Only payments whose notes.item is an app offer count; exam kit payments (notes.kit) are left to the kit webhook.
//   Event names from razorpay.com/docs/webhooks (payments, refunds, disputes pages); re-read them before switching it on.
// PayPal (POST /apps/api/paypal-webhook): checked by PayPal's own POST /v1/notifications/verify-webhook-signature with
//   PAYPAL_WEBHOOK_ID (developer.paypal.com/api/rest/webhooks). PAYMENT.CAPTURE.COMPLETED -> sale;
//   PAYMENT.CAPTURE.REFUNDED / PAYMENT.CAPTURE.REVERSED -> refunded.
// Dodo (POST /apps/api/dodo-webhook, EU/EEA/UK buyers): Standard Webhooks signature with APP_DODO_WEBHOOK_SECRET (the secret
//   Dodo shows for this endpoint). payment.succeeded -> sale (only payments whose metadata.item is an app offer and whose product
//   is that offer's Dodo product; Tab Lifeboat's own events are left to /tlb/api/webhook); refund.succeeded -> refunded;
//   dispute.lost -> disputed. Event names from Dodo's webhook docs (also used by Tab Lifeboat, 17 Dec 2026).
import { createHmac, timingSafeEqual } from "node:crypto";
import { product } from "./pay-core.mjs";
import { recordSale, endSale, getSale } from "./sales.mjs";
import { paypalKeys, captureMatches } from "./paypal.mjs";
import { dodoKeys, dodoProduct, dodoWebhookOk, toPid, DODO_PAY_ID } from "./dodo.mjs";

export const MAX_BODY = 64_000;
const json = (status, obj) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });
const log = (ev, o = {}) => console.log(JSON.stringify({ ev, ...o }));

export const rzpSig = (raw, secret) => createHmac("sha256", secret).update(raw).digest("hex");
function same(a, b) {
  const x = Buffer.from(String(a)), y = Buffer.from(String(b));
  return x.length === y.length && timingSafeEqual(x, y);
}

async function body(req) {
  if (req.method !== "POST") return { err: json(405, { error: "Use POST." }) };
  if (Number(req.headers.get("content-length") || 0) > MAX_BODY) return { err: json(413, { error: "Too large." }) };
  const raw = await req.text();
  if (raw.length > MAX_BODY) return { err: json(413, { error: "Too large." }) };
  return { raw };
}

export async function razorpayAppWebhook(req, { env = process.env, store = null, fetchImpl = fetch, now = Date.now() } = {}) {
  const secret = String(env.RAZORPAY_WEBHOOK_SECRET || "").trim();
  if (req.method === "POST" && secret.length < 8) return json(503, { error: "Not switched on." });
  const { raw, err } = await body(req);
  if (err) return err;
  const sig = String(req.headers.get("x-razorpay-signature") || "").trim().toLowerCase();
  if (!/^[a-f0-9]{64}$/.test(sig) || !same(rzpSig(raw, secret), sig)) return json(401, { error: "Bad signature." });
  let ev;
  try { ev = JSON.parse(raw); } catch { return json(400, { error: "Not JSON." }); }
  const pl = (ev && ev.payload) || {};
  const pay = (pl.payment && pl.payment.entity) || {};
  const order = (pl.order && pl.order.entity) || {};
  const id = String((pay.notes && pay.notes.item) || (order.notes && order.notes.item) || "");
  const item = product(id);
  const pid = String(pay.id || (pl.refund && pl.refund.entity && pl.refund.entity.payment_id)
    || (pl.dispute && pl.dispute.entity && pl.dispute.entity.payment_id) || "");
  if (!/^pay_[A-Za-z0-9]{6,40}$/.test(pid)) return json(200, { result: "ignored" });
  const test = String(env.RAZORPAY_KEY_ID || "").startsWith("rzp_test_") ? "test" : "live";
  try {
    if (ev.event === "payment.captured" || ev.event === "order.paid") {
      if (!item) return json(200, { result: "not_an_app" });   // a kit or anything else: the kit webhook handles it
      const ok = pay.status === "captured" && (pay.amount === item.amount || (order.id && pay.order_id === order.id && pay.amount === order.amount) || (item.was || []).includes(pay.amount)) && pay.currency === item.currency;
      if (!ok) { log("app_payment_review", { pid, item: id }); return json(200, { result: "review" }); }
      await recordSale({ pid, item: id, provider: "razorpay", amount: pay.amount, currency: item.currency, mode: test }, { store, env, fetchImpl, now });
      return json(200, { result: "sale" });
    }
    if (ev.event === "refund.created" || ev.event === "refund.processed" || ev.event === "payment.dispute.lost") {
      // The refund payload may not carry the item; only payments the app checkout recorded (or whose notes name an app) end.
      if (!item && !await getSale(pid, store)) return json(200, { result: "not_an_app" });
      await endSale({ pid, state: ev.event === "payment.dispute.lost" ? "disputed" : "refunded", provider: "razorpay", item: item ? id : null }, { store, env, fetchImpl, now });
      return json(200, { result: "ended" });
    }
  } catch (e) {
    log("app_webhook_error", { pid, event: ev.event });   // never a retry storm over our own bug: answer 200, look at the log
    return json(200, { result: "logged" });
  }
  return json(200, { result: "ignored" });
}

const PP_HEADERS = ["paypal-auth-algo", "paypal-cert-url", "paypal-transmission-id", "paypal-transmission-sig", "paypal-transmission-time"];

// raw = the event exactly as PayPal sent it: PayPal signs those bytes, and a parsed and rewritten copy can differ (numbers, \u escapes).
async function paypalVerified(req, raw, k, webhookId, fetchImpl) {
  const h = Object.fromEntries(PP_HEADERS.map((n) => [n, String(req.headers.get(n) || "")]));
  if (PP_HEADERS.some((n) => !h[n] || h[n].length > 2000)) return false;
  try {
    const t = await fetchImpl(`${k.base}/v1/oauth2/token`, { method: "POST", signal: AbortSignal.timeout(5000),
      headers: { authorization: "Basic " + Buffer.from(`${k.id}:${k.secret}`).toString("base64"), "content-type": "application/x-www-form-urlencoded" },
      body: "grant_type=client_credentials" });
    const tj = await t.json().catch(() => ({}));
    if (!t.ok || !tj.access_token) return false;
    const r = await fetchImpl(`${k.base}/v1/notifications/verify-webhook-signature`, { method: "POST", signal: AbortSignal.timeout(6000),
      headers: { authorization: `Bearer ${tj.access_token}`, "content-type": "application/json" },
      body: `${JSON.stringify({ auth_algo: h["paypal-auth-algo"], cert_url: h["paypal-cert-url"], transmission_id: h["paypal-transmission-id"],
        transmission_sig: h["paypal-transmission-sig"], transmission_time: h["paypal-transmission-time"], webhook_id: webhookId }).slice(0, -1)},"webhook_event":${raw.trim()}}` });
    const j = await r.json().catch(() => ({}));
    return r.ok && j.verification_status === "SUCCESS";
  } catch { return false; }
}

const captureOf = (res) => {
  const up = (res.links || []).find((l) => l && l.rel === "up" && /\/v2\/payments\/captures\/[A-Z0-9]+$/.test(String(l.href)));
  return up ? String(up.href).split("/").pop() : "";
};

export async function paypalAppWebhook(req, { env = process.env, store = null, fetchImpl = fetch, now = Date.now() } = {}) {
  const k = paypalKeys(env), webhookId = String(env.PAYPAL_WEBHOOK_ID || "").trim();
  if (req.method === "POST" && (!k || !/^[A-Z0-9]{8,40}$/.test(webhookId))) return json(503, { error: "Not switched on." });
  const { raw, err } = await body(req);
  if (err) return err;
  let ev;
  try { ev = JSON.parse(raw); } catch { return json(400, { error: "Not JSON." }); }
  if (!ev || typeof ev.event_type !== "string" || !ev.resource) return json(400, { error: "Not an event." });
  if (!await paypalVerified(req, raw, k, webhookId, fetchImpl)) return json(401, { error: "Bad signature." });
  const res = ev.resource;
  try {
    if (ev.event_type === "PAYMENT.CAPTURE.COMPLETED") {
      const item = product(String(res.custom_id || ""));
      if (!item || !/^[A-Z0-9]{8,40}$/.test(String(res.id || ""))) return json(200, { result: "not_an_app" });
      const ok = res.status === "COMPLETED" && captureMatches(res, item);
      if (!ok) { log("app_payment_review", { pid: `pp_${res.id}`, item: res.custom_id }); return json(200, { result: "review" }); }
      await recordSale({ pid: `pp_${res.id}`, item: res.custom_id, provider: "paypal", amount: item.amount, currency: item.currency, mode: k.mode }, { store, env, fetchImpl, now });
      return json(200, { result: "sale" });
    }
    if (ev.event_type === "PAYMENT.CAPTURE.REFUNDED" || ev.event_type === "PAYMENT.CAPTURE.REVERSED") {
      const cid = ev.event_type === "PAYMENT.CAPTURE.REVERSED" ? String(res.id || "") : captureOf(res);
      if (!/^[A-Z0-9]{8,40}$/.test(cid)) return json(200, { result: "ignored" });
      await endSale({ pid: `pp_${cid}`, state: "refunded", provider: "paypal", item: product(String(res.custom_id || "")) ? res.custom_id : null }, { store, env, fetchImpl, now });
      return json(200, { result: "ended" });
    }
  } catch {
    log("app_webhook_error", { event: ev.event_type });
    return json(200, { result: "logged" });
  }
  return json(200, { result: "ignored" });
}

export async function dodoAppWebhook(req, { env = process.env, store = null, fetchImpl = fetch, now = Date.now() } = {}) {
  const k = dodoKeys(env), secret = String(env.APP_DODO_WEBHOOK_SECRET || "").trim();
  if (req.method === "POST" && (!k || secret.length < 16)) return json(503, { error: "Not switched on." });
  const { raw, err } = await body(req);
  if (err) return err;
  if (!(await dodoWebhookOk(env, req.headers, raw, now))) return json(401, { error: "Bad signature." });
  let ev;
  try { ev = JSON.parse(raw); } catch { return json(400, { error: "Not JSON." }); }
  const d = (ev && ev.data) || {}, type = String((ev && ev.type) || "");
  const dodoId = String(d.payment_id || "");
  if (!DODO_PAY_ID.test(dodoId)) return json(200, { result: "ignored" });
  const pid = toPid(dodoId), id = String((d.metadata && d.metadata.item) || ""), item = product(id);
  try {
    if (type === "payment.succeeded") {
      const cart = Array.isArray(d.product_cart) ? d.product_cart : [];
      if (!item || !(d.metadata && d.metadata.app === "kalpa-apps")) return json(200, { result: "not_an_app" });
      if (d.status !== "succeeded" || cart.length !== 1 || !cart[0] || cart[0].product_id !== dodoProduct(env, id)) {
        log("app_payment_review", { pid, item: id }); return json(200, { result: "review" });
      }
      const amount = Number.isSafeInteger(d.total_amount) ? d.total_amount : item.amount;
      const currency = /^[A-Z]{3}$/.test(String(d.currency || "")) ? d.currency : item.currency;
      await recordSale({ pid, item: id, provider: "dodo", amount, currency, mode: k.mode }, { store, env, fetchImpl, now });
      return json(200, { result: "sale" });
    }
    if (type === "refund.succeeded" || type === "dispute.lost") {
      // A refund event carries the refund, not the payment's metadata: only payments we recorded as app sales are ended.
      if (!(await getSale(pid, store))) return json(200, { result: "ignored" });
      await endSale({ pid, state: type === "dispute.lost" ? "disputed" : "refunded", provider: "dodo", item: item ? id : null }, { store, env, fetchImpl, now });
      return json(200, { result: "ended" });
    }
  } catch {
    log("app_webhook_error", { event: type.slice(0, 40) });
    return json(200, { result: "logged" });
  }
  return json(200, { result: "ignored" });
}
