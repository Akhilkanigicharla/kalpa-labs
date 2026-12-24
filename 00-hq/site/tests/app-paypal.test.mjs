// Tests for the app checkout's PayPal path, sale records, refunds and webhooks (18 Dec 2026). PayPal, Razorpay and Telegram
// are faked; no network. Run: node --test 00-hq/site/tests/app-paypal.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { createPaypal, capturePaypal, restoreUnlock, checkUnlock, verifyPayment, signature, payPage, paypalReady, liveFor, product } from "../netlify/functions/_apps/pay-core.mjs";
import { razorpayAppWebhook, paypalAppWebhook, rzpSig } from "../netlify/functions/_apps/webhook.mjs";
import { getSale, recordSale, endSale, _reset } from "../netlify/functions/_apps/sales.mjs";
import { _resetToken, value } from "../netlify/functions/_apps/paypal.mjs";

const UK = "u".repeat(40);
const PP = { PAYPAL_CLIENT_ID: "A".repeat(40), PAYPAL_CLIENT_SECRET: "S".repeat(40), APP_UNLOCK_SECRET: UK };
const RZ = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: UK, RAZORPAY_WEBHOOK_SECRET: "whsec_test_value_1234" };
const NOW = Date.UTC(2026, 11, 18, 6);
let n = 0;
const ip = () => `10.7.0.${++n}`;
const post = (url, body, headers = {}) => new Request(`https://kalpalabs.dpdns.org${url}`, { method: "POST", headers: { "content-type": "application/json", ...headers }, body: typeof body === "string" ? body : JSON.stringify(body) });
const J = (obj, status = 200) => new Response(JSON.stringify(obj), { status });

beforeEach(() => { _reset(); _resetToken(); });
// 24 Dec 2026: the photo offers ship paused until /apps/photo/ is live (app-pay.test.mjs checks that); the PayPal flow is
// still tested with them switched on.
for (const id of ["photo-in", "photo-intl"]) product(id).on_sale = true;

// PayPal, faked: one $4.99 order for photo-intl. capture() can be told to fail, pend, or answer "already captured".
function fakePaypal({ capture = "ok", custom = "photo-intl", value: v = "4.99", currency = "USD", captureStatus = "COMPLETED", verify = "SUCCESS" } = {}) {
  const calls = [];
  const cap = { id: "8AB12345CD678901E", status: captureStatus, amount: { currency_code: currency, value: v }, custom_id: custom, create_time: "2026-12-18T06:00:00Z" };
  const order = { id: "5O190127TN364715T", status: "COMPLETED", purchase_units: [{ custom_id: custom, payments: { captures: [cap] } }] };
  const f = async (url, init = {}) => {
    calls.push({ url, init });
    const path = url.replace(/^https:\/\/api-m\.(sandbox\.)?paypal\.com/, "");
    if (path === "/v1/oauth2/token") return J({ access_token: "tok", expires_in: 3600 });
    if (path === "/v2/checkout/orders" && init.method === "POST") {
      const b = JSON.parse(init.body);
      return J({ id: "5O190127TN364715T", status: "PAYER_ACTION_REQUIRED", _sent: b,
        links: [{ rel: "payer-action", href: "https://www.sandbox.paypal.com/checkoutnow?token=5O190127TN364715T" }] }, 200);
    }
    if (path.endsWith("/capture")) {
      if (capture === "fail") return J({ name: "INTERNAL_SERVER_ERROR" }, 500);
      if (capture === "again") return J({ name: "UNPROCESSABLE_ENTITY", details: [{ issue: "ORDER_ALREADY_CAPTURED" }] }, 422);
      if (capture === "pending") return J({ ...order, purchase_units: [{ custom_id: custom, payments: { captures: [{ ...cap, status: "PENDING" }] } }] });
      return J(order, 201);
    }
    if (path === "/v2/checkout/orders/5O190127TN364715T") return J(order);
    if (path.startsWith("/v2/payments/captures/")) return path.endsWith(cap.id) ? J(cap) : J({ name: "RESOURCE_NOT_FOUND" }, 404);
    if (path === "/v1/notifications/verify-webhook-signature") return J({ verification_status: verify });
    return J({}, 404);
  };
  f.calls = calls;
  return f;
}

test("PayPal is off until its keys and the unlock secret are set; the pay page then shows the off line and no button", async () => {
  const p = product("photo-intl");
  assert.equal(paypalReady({}), false); assert.equal(liveFor(p, RZ), false); assert.equal(paypalReady(PP), true);
  const r = await createPaypal(post("/apps/api/paypal-order", { item: "photo-intl", age: "yes" }), { env: RZ, fetchImpl: fakePaypal(), ip: ip() });
  assert.equal(r.status, 503); assert.match((await r.json()).error, /outside India open soon/);
  const html = await payPage("photo-intl", { env: RZ }).text();
  assert.match(html, /outside India open soon/); assert.doesNotMatch(html, /id="pay"/);
  const on = await payPage("photo-intl", { env: PP }).text();
  assert.match(on, /Pay \$4\.99 with PayPal/); assert.doesNotMatch(on, /checkout\.razorpay\.com\/v1\/checkout\.js/, "no Razorpay script on a PayPal page");
});

test("PayPal order: amount, currency and item from the catalog; return pages are always this site's; rupee offers refused", async () => {
  const f = fakePaypal();
  const r = await createPaypal(post("/apps/api/paypal-order", { item: "photo-intl", age: "yes", amount: 1, return_url: "https://evil.example" }), { env: PP, fetchImpl: f, ip: ip() });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(new URL(j.approve).hostname, "www.sandbox.paypal.com");
  const sent = JSON.parse(f.calls.find((c) => c.url.endsWith("/v2/checkout/orders")).init.body);
  assert.equal(sent.intent, "CAPTURE");
  assert.deepEqual(sent.purchase_units[0].amount, { currency_code: "USD", value: "4.99" });
  assert.equal(sent.purchase_units[0].custom_id, "photo-intl");
  assert.equal(sent.payment_source.paypal.experience_context.return_url, "https://kalpalabs.dpdns.org/apps/pay/photo-intl/?pp=return");
  assert.equal(sent.payment_source.paypal.experience_context.shipping_preference, "NO_SHIPPING");
  assert.ok(!JSON.stringify(j).includes(PP.PAYPAL_CLIENT_SECRET));
  assert.equal((await createPaypal(post("/apps/api/paypal-order", { item: "photo-in", age: "yes" }), { env: PP, fetchImpl: f, ip: ip() })).status, 400);
  assert.equal((await createPaypal(post("/apps/api/paypal-order", { item: "photo-intl" }), { env: PP, fetchImpl: f, ip: ip() })).status, 400);
  assert.equal((await createPaypal(post("/apps/api/paypal-order", { item: "kids-pack", age: "yes" }), { env: PP, fetchImpl: f, ip: ip() })).status, 409);
  assert.equal(value(999), "9.99");
});

test("PayPal order: an approve link on any other host is never handed to the browser", async () => {
  const f = async (url, init) => url.endsWith("/v1/oauth2/token") ? J({ access_token: "t" })
    : J({ id: "5O190127TN364715T", links: [{ rel: "payer-action", href: "https://paypal.com.evil.example/x" }] });
  const r = await createPaypal(post("/apps/api/paypal-order", { item: "photo-intl", age: "yes" }), { env: PP, fetchImpl: f, ip: ip() });
  assert.equal(r.status, 502);
});

test("PayPal capture: a completed $4.99 capture gives a signed 30-day unlock, records the sale once, and repeats are safe", async () => {
  const f = fakePaypal();
  const r = await capturePaypal(post("/apps/api/paypal-capture", { order_id: "5O190127TN364715T" }), { env: PP, fetchImpl: f, ip: ip(), now: NOW });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.paid, true); assert.equal(j.unlock.pid, "pp_8AB12345CD678901E"); assert.equal(j.unlock.item, "photo");
  assert.equal(j.unlock.exp, Date.parse("2026-12-18T06:00:00Z") + 30 * 86400000);
  assert.equal(f.calls.find((c) => c.url.endsWith("/capture")).init.headers["paypal-request-id"], "cap-5O190127TN364715T");
  assert.equal((await getSale("pp_8AB12345CD678901E")).state, "paid");
  const again = await capturePaypal(post("/apps/api/paypal-capture", { order_id: "5O190127TN364715T" }), { env: PP, fetchImpl: fakePaypal({ capture: "again" }), ip: ip(), now: NOW });
  assert.equal(again.status, 200, "an already captured order is read back, not charged twice");
  const ok = await checkUnlock(post("/apps/api/unlock", { unlock: j.unlock }), { env: PP, fetchImpl: fakePaypal(), ip: ip(), now: NOW });
  assert.equal((await ok.json()).ok, true);
});

test("PayPal capture: wrong amount, currency or item, pending, failures and bad IDs never unlock", async () => {
  const cases = [[{ value: "0.01" }, 409], [{ currency: "EUR" }, 409], [{ custom: "photo-in" }, 409], [{ custom: "nope" }, 409],
    [{ captureStatus: "DECLINED" }, 409], [{ capture: "pending" }, 202], [{ capture: "fail" }, 502]];
  for (const [opt, status] of cases) {
    const r = await capturePaypal(post("/apps/api/paypal-capture", { order_id: "5O190127TN364715T" }), { env: PP, fetchImpl: fakePaypal(opt), ip: ip(), now: NOW });
    assert.equal(r.status, status, JSON.stringify(opt));
    assert.equal((await r.json()).unlock, undefined);
  }
  assert.equal((await capturePaypal(post("/apps/api/paypal-capture", { order_id: "../x" }), { env: PP, fetchImpl: fakePaypal(), ip: ip() })).status, 400);
  assert.equal((await capturePaypal(post("/apps/api/paypal-capture", { order_id: "5O190127TN364715T" }), { env: RZ, fetchImpl: fakePaypal(), ip: ip() })).status, 503);
});

test("restore with a pp_ payment ID asks PayPal again; a refunded capture is refused", async () => {
  const r = await restoreUnlock(post("/apps/api/restore", { payment_id: "pp_8AB12345CD678901E", unlocks: "photo" }), { env: PP, fetchImpl: fakePaypal(), ip: ip(), now: NOW });
  assert.equal(r.status, 200); assert.equal((await r.json()).unlock.pid, "pp_8AB12345CD678901E");
  const ref = await restoreUnlock(post("/apps/api/restore", { payment_id: "pp_8AB12345CD678901E", unlocks: "photo" }), { env: PP, fetchImpl: fakePaypal({ captureStatus: "REFUNDED" }), ip: ip(), now: NOW });
  assert.equal(ref.status, 410);
  const other = await restoreUnlock(post("/apps/api/restore", { payment_id: "pp_8AB12345CD678901E", unlocks: "kids-pack" }), { env: PP, fetchImpl: fakePaypal(), ip: ip(), now: NOW });
  assert.equal(other.status, 409);
});

// Razorpay faked for verify and restore.
const rzp = ({ status = "captured", amount_refunded = 0 } = {}) => async (url) => {
  if (url.includes("/orders/")) return J({ id: "order_ABC123", amount: 9900, currency: "INR", notes: { item: "photo-in" } });
  if (url.includes("/payments/")) return J({ id: "pay_XYZ789", order_id: "order_ABC123", amount: 9900, currency: "INR", status, amount_refunded, created_at: Math.floor(NOW / 1000) });
  return J({}, 404);
};
async function rzpUnlock() {
  const b = { razorpay_order_id: "order_ABC123", razorpay_payment_id: "pay_XYZ789" };
  b.razorpay_signature = signature(b.razorpay_order_id, b.razorpay_payment_id, RZ.RAZORPAY_KEY_SECRET);
  const r = await verifyPayment(post("/apps/api/verify", b), { env: RZ, fetchImpl: rzp(), ip: ip(), now: NOW });
  return (await r.json()).unlock;
}
const hook = (ev) => { const raw = JSON.stringify(ev); return post("/apps/api/webhook", raw, { "x-razorpay-signature": rzpSig(raw, RZ.RAZORPAY_WEBHOOK_SECRET) }); };

test("verify writes the sale down before answering; the alert failing or being slow never blocks it", async () => {
  const slowTelegram = async (url) => { if (url.includes("api.telegram.org")) await new Promise((r) => setTimeout(r, 5000)); return rzp()(url); };
  const env = { ...RZ, OPS_ALERT_BOT_TOKEN: `1234567890:AA${"x".repeat(33)}`, OPS_ALERT_CHAT_ID: "42" };   // BotFather shape, made up
  const b = { razorpay_order_id: "order_ABC123", razorpay_payment_id: "pay_XYZ789" };
  b.razorpay_signature = signature(b.razorpay_order_id, b.razorpay_payment_id, RZ.RAZORPAY_KEY_SECRET);
  const t0 = Date.now();
  const r = await verifyPayment(post("/apps/api/verify", b), { env, fetchImpl: slowTelegram, ip: ip(), now: NOW });
  assert.equal(r.status, 200);
  assert.ok(Date.now() - t0 < 3000, "a slow Telegram does not hold the buyer");
  const s = await getSale("pay_XYZ789");
  assert.equal(s.state, "paid"); assert.equal(s.alert, "slow");
});

test("Razorpay webhook: bad signature 401, off without the secret, kit payments ignored, app sale recorded", async () => {
  const sale = { event: "payment.captured", payload: { payment: { entity: { id: "pay_ABC999", amount: 9900, currency: "INR", status: "captured", notes: { item: "photo-in" } } } } };
  assert.equal((await razorpayAppWebhook(post("/apps/api/webhook", JSON.stringify(sale), { "x-razorpay-signature": "0".repeat(64) }), { env: RZ })).status, 401);
  assert.equal((await razorpayAppWebhook(hook(sale), { env: { ...RZ, RAZORPAY_WEBHOOK_SECRET: "" } })).status, 503);
  const kit = { event: "payment.captured", payload: { payment: { entity: { id: "pay_KIT111", amount: 19900, currency: "INR", status: "captured", notes: { kit: "ssc-cgl" } } } } };
  assert.equal((await (await razorpayAppWebhook(hook(kit), { env: RZ })).json()).result, "not_an_app");
  assert.equal(await getSale("pay_KIT111"), null);
  const r = await razorpayAppWebhook(hook(sale), { env: RZ, now: NOW });
  assert.equal(r.status, 200); assert.equal((await r.json()).result, "sale");
  assert.equal((await getSale("pay_ABC999")).state, "paid");
  const odd = { ...sale, payload: { payment: { entity: { ...sale.payload.payment.entity, id: "pay_ODD222", amount: 100 } } } };
  assert.equal((await (await razorpayAppWebhook(hook(odd), { env: RZ })).json()).result, "review");
  assert.equal(await getSale("pay_ODD222"), null);
});

test("Razorpay refund ends the unlock: /apps/api/unlock says refunded and restore refuses; a kit refund is left alone", async () => {
  const u = await rzpUnlock();
  assert.equal((await (await checkUnlock(post("/apps/api/unlock", { unlock: u }), { env: RZ, fetchImpl: rzp(), ip: ip(), now: NOW })).json()).ok, true);
  const refund = { event: "refund.processed", payload: { refund: { entity: { id: "rfnd_1", payment_id: "pay_XYZ789" } }, payment: { entity: { id: "pay_XYZ789", notes: { item: "photo-in" } } } } };
  assert.equal((await (await razorpayAppWebhook(hook(refund), { env: RZ })).json()).result, "ended");
  const c = await (await checkUnlock(post("/apps/api/unlock", { unlock: u }), { env: RZ, fetchImpl: rzp(), ip: ip(), now: NOW })).json();
  assert.equal(c.ok, false); assert.equal(c.refunded, true);
  assert.equal((await restoreUnlock(post("/apps/api/restore", { payment_id: "pay_XYZ789", unlocks: "photo" }), { env: RZ, fetchImpl: rzp(), ip: ip(), now: NOW })).status, 410);
  // a late "captured" event never turns a refunded sale back into paid
  await recordSale({ pid: "pay_XYZ789", item: "photo-in", provider: "razorpay", amount: 9900, currency: "INR" }, { env: {} });
  assert.equal((await getSale("pay_XYZ789")).state, "refunded");
  const kitRefund = { event: "refund.created", payload: { refund: { entity: { payment_id: "pay_KIT333" } }, payment: { entity: { id: "pay_KIT333", notes: { kit: "ssc-cgl" } } } } };
  assert.equal((await (await razorpayAppWebhook(hook(kitRefund), { env: RZ })).json()).result, "not_an_app");
});

test("Razorpay partial refund seen at restore also ends the unlock", async () => {
  const r = await restoreUnlock(post("/apps/api/restore", { payment_id: "pay_XYZ789", unlocks: "photo" }), { env: RZ, fetchImpl: rzp({ amount_refunded: 5000 }), ip: ip(), now: NOW });
  assert.equal(r.status, 410);
});

test("PayPal webhook: verified by PayPal's own check; capture recorded, refund ends it, unverified events refused", async () => {
  const env = { ...PP, PAYPAL_WEBHOOK_ID: "1JE4291016473214C" };
  const heads = { "paypal-auth-algo": "SHA256withRSA", "paypal-cert-url": "https://api.sandbox.paypal.com/v1/notifications/certs/CERT-1",
    "paypal-transmission-id": "t1", "paypal-transmission-sig": "sig", "paypal-transmission-time": "2026-12-18T06:00:00Z" };
  const done = { event_type: "PAYMENT.CAPTURE.COMPLETED", resource: { id: "8AB12345CD678901E", status: "COMPLETED", custom_id: "photo-intl", amount: { currency_code: "USD", value: "4.99" } } };
  assert.equal((await paypalAppWebhook(post("/apps/api/paypal-webhook", done, heads), { env: PP })).status, 503);
  assert.equal((await paypalAppWebhook(post("/apps/api/paypal-webhook", done, heads), { env, fetchImpl: fakePaypal({ verify: "FAILURE" }) })).status, 401);
  assert.equal((await paypalAppWebhook(post("/apps/api/paypal-webhook", done, {}), { env, fetchImpl: fakePaypal() })).status, 401);
  assert.equal((await (await paypalAppWebhook(post("/apps/api/paypal-webhook", done, heads), { env, fetchImpl: fakePaypal(), now: NOW })).json()).result, "sale");
  assert.equal((await getSale("pp_8AB12345CD678901E")).state, "paid");
  const refund = { event_type: "PAYMENT.CAPTURE.REFUNDED", resource: { id: "1XY", status: "COMPLETED", custom_id: "photo-intl",
    links: [{ rel: "up", href: "https://api.sandbox.paypal.com/v2/payments/captures/8AB12345CD678901E" }] } };
  assert.equal((await (await paypalAppWebhook(post("/apps/api/paypal-webhook", refund, heads), { env, fetchImpl: fakePaypal(), now: NOW })).json()).result, "ended");
  assert.equal((await getSale("pp_8AB12345CD678901E")).state, "refunded");
});

test("sale records hold no buyer data", async () => {
  await recordSale({ pid: "pay_PRIV001", item: "photo-in", provider: "razorpay", amount: 9900, currency: "INR" }, { env: {} });
  await endSale({ pid: "pay_PRIV002", state: "disputed", provider: "razorpay" }, { env: {} });
  for (const pid of ["pay_PRIV001", "pay_PRIV002"]) {
    const s = JSON.stringify(await getSale(pid));
    assert.doesNotMatch(s, /@|email|phone|card|name/i);
  }
});

test("a refund made in the Razorpay dashboard ends the unlock with no webhook event; asked at most twice a day", async () => {
  const u = await rzpUnlock();
  let asked = 0;
  const refunded = async (url) => { if (url.includes("/payments/")) asked++; return rzp({ status: "refunded", amount_refunded: 9900 })(url); };
  const c = await (await checkUnlock(post("/apps/api/unlock", { unlock: u }), { env: RZ, fetchImpl: refunded, ip: ip(), now: NOW })).json();
  assert.equal(c.ok, false); assert.equal(c.refunded, true);
  assert.equal((await getSale("pay_XYZ789")).state, "refunded");
  _reset();
  const u2 = await rzpUnlock();
  let calls = 0;
  const paid = async (url) => { if (url.includes("/payments/")) calls++; return rzp()(url); };
  for (let i = 0; i < 3; i++) assert.equal((await (await checkUnlock(post("/apps/api/unlock", { unlock: u2 }), { env: RZ, fetchImpl: paid, ip: ip(), now: NOW + i * 1000 })).json()).ok, true);
  assert.equal(calls, 1, "one Razorpay call, then the answer is reused for 12 hours");
  await checkUnlock(post("/apps/api/unlock", { unlock: u2 }), { env: RZ, fetchImpl: paid, ip: ip(), now: NOW + 13 * 3600_000 });
  assert.equal(calls, 2);
});

test("when Razorpay is slow or down, a paid buyer's unlock still works and the check answers within about 3 seconds", async () => {
  const u = await rzpUnlock();
  const hang = (url) => url.includes("/payments/") ? new Promise(() => {}) : rzp()(url);
  const t0 = Date.now();
  const c = await (await checkUnlock(post("/apps/api/unlock", { unlock: u }), { env: RZ, fetchImpl: hang, ip: ip(), now: NOW })).json();
  assert.equal(c.ok, true); assert.ok(Date.now() - t0 < 3500);
  const down = async (url) => url.includes("/payments/") ? new Response("oops", { status: 500 }) : rzp()(url);
  assert.equal((await (await checkUnlock(post("/apps/api/unlock", { unlock: u }), { env: RZ, fetchImpl: down, ip: ip(), now: NOW })).json()).ok, true);
});

test("a PayPal refund made in PayPal's dashboard ends the unlock too", async () => {
  const r = await capturePaypal(post("/apps/api/paypal-capture", { order_id: "5O190127TN364715T" }), { env: PP, fetchImpl: fakePaypal(), ip: ip(), now: NOW });
  const { unlock } = await r.json();
  const c = await (await checkUnlock(post("/apps/api/unlock", { unlock }), { env: PP, fetchImpl: fakePaypal({ captureStatus: "REFUNDED" }), ip: ip(), now: NOW })).json();
  assert.equal(c.refunded, true);
});
