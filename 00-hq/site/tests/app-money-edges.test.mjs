// Money edges of the app checkout found in the check round of 25 Dec 2026: a price change, a refused PayPal card, an ended PayPal
// login, and PayPal's signature over the bytes it sent. Every payment company is faked.
import test, { beforeEach } from "node:test";
import assert from "node:assert/strict";
import { capturePaypal, product, restoreUnlock, verifyPayment, signature } from "../netlify/functions/_apps/pay-core.mjs";
import { _reset } from "../netlify/functions/_apps/sales.mjs";
import { captureMatches, _resetToken } from "../netlify/functions/_apps/paypal.mjs";
import { paypalAppWebhook } from "../netlify/functions/_apps/webhook.mjs";

const RZ = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: "u".repeat(40) };
const PP = { APP_UNLOCK_SECRET: "u".repeat(40), PAYPAL_CLIENT_ID: "A".repeat(40), PAYPAL_CLIENT_SECRET: "B".repeat(40), PAYPAL_WEBHOOK_ID: "WH12345678" };
const J = (o, status = 200) => new Response(JSON.stringify(o), { status });
let n = 0;
const ip = () => `10.8.0.${++n}`;
const post = (body, headers = {}) => new Request("https://kalpa.test/x", { method: "POST", headers: { "content-type": "application/json", ...headers }, body: typeof body === "string" ? body : JSON.stringify(body) });
beforeEach(() => { _reset(); _resetToken(); });

const razorpay = (amount, paid = amount) => async (url) => url.includes("/orders/")
  ? J({ id: "order_OLD1", amount, currency: "INR", notes: { item: "mapstory-in" } })
  : J({ id: "pay_OLD12345", order_id: "order_OLD1", amount: paid, currency: "INR", status: "captured", created_at: 1798170000 });

test("a buyer who paid the old price still gets and restores the unlock after a price change", async () => {
  const old = product("mapstory-in").amount - 10000;
  const reply = { razorpay_order_id: "order_OLD1", razorpay_payment_id: "pay_OLD12345", razorpay_signature: signature("order_OLD1", "pay_OLD12345", RZ.RAZORPAY_KEY_SECRET) };
  assert.equal((await verifyPayment(post(reply), { env: RZ, fetchImpl: razorpay(old), ip: ip() })).status, 200);
  _reset();
  const back = { payment_id: "pay_OLD12345", unlocks: "mapstory" };
  assert.equal((await restoreUnlock(post(back), { env: RZ, fetchImpl: razorpay(old), ip: ip() })).status, 200);
  assert.equal((await restoreUnlock(post(back), { env: RZ, fetchImpl: razorpay(old, 100), ip: ip() })).status, 409, "less than our own order asked for is still refused");
});

test("PayPal: an earlier price counts only when the catalog lists it", () => {
  const paid = { id: "8AB12345CD678901E", status: "COMPLETED", amount: { currency_code: "USD", value: "4.99" } };
  assert.equal(captureMatches(paid, { amount: 900, currency: "USD" }), false);
  assert.equal(captureMatches(paid, { amount: 900, currency: "USD", was: [499] }), true);
});

const paypal = (answers) => { const seen = []; const f = async (url, init = {}) => { const path = new URL(url).pathname; seen.push({ path, body: init.body }); return answers(path, seen); }; f.seen = seen; return f; };

test("PayPal: a refused card is told at once that nothing was charged, never 'still confirming'", async () => {
  const f = paypal((path) => path === "/v1/oauth2/token" ? J({ access_token: "t", expires_in: 3600 })
    : path.endsWith("/capture") ? J({ name: "UNPROCESSABLE_ENTITY", details: [{ issue: "INSTRUMENT_DECLINED" }] }, 422)
      : J({ id: "5O190127TN364715T", status: "APPROVED", purchase_units: [{ custom_id: "mapstory-intl" }] }));
  const r = await capturePaypal(post({ order_id: "5O190127TN364715T" }), { env: PP, fetchImpl: f, ip: ip() });
  assert.equal(r.status, 409);
  assert.match((await r.json()).error, /nothing was charged/);
});

test("PayPal: when it ends our login early we log in again and the sale goes through", async () => {
  let refused = 0;
  const f = paypal((path) => {
    if (path === "/v1/oauth2/token") return J({ access_token: "t", expires_in: 3600 });
    if (!refused++) return J({ error: "invalid_token" }, 401);
    return J({ id: "5O190127TN364715T", status: "COMPLETED", purchase_units: [{ custom_id: "mapstory-intl", payments: { captures: [{ id: "8AB12345CD678901E", status: "COMPLETED",
      amount: { currency_code: "USD", value: "9.00" }, create_time: new Date().toISOString() }] } }] });
  });
  assert.equal((await capturePaypal(post({ order_id: "5O190127TN364715T" }), { env: PP, fetchImpl: f, ip: ip() })).status, 200);
  assert.equal(f.seen.filter((c) => c.path === "/v1/oauth2/token").length, 2);
});

test("PayPal: the event goes back for checking exactly as it came", async () => {
  const raw = '{"event_type":"PAYMENT.CAPTURE.PENDING","resource":{"note":"caf\\u00e9","total":10.00}}';
  const f = paypal((path) => path === "/v1/oauth2/token" ? J({ access_token: "t" }) : J({ verification_status: "SUCCESS" }));
  const signed = Object.fromEntries(["auth-algo", "cert-url", "transmission-id", "transmission-sig", "transmission-time"].map((h) => [`paypal-${h}`, "x"]));
  assert.equal((await paypalAppWebhook(post(raw, signed), { env: PP, fetchImpl: f })).status, 200);
  const sent = f.seen.find((c) => c.path.endsWith("verify-webhook-signature")).body;
  assert.ok(sent.includes(`"webhook_event":${raw}}`));
  assert.equal(JSON.parse(sent).webhook_id, "WH12345678");
});
