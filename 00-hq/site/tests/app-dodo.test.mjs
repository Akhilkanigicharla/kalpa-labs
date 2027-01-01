// Tests for the app checkout's Dodo path: EU, EEA and UK buyers (22 Dec 2026, Akhil: "Yes, use Dodo"). Dodo and Telegram
// are faked; no network. Run: node --test 00-hq/site/tests/app-dodo.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { createDodo, confirmDodo, restoreUnlock, checkUnlock, createPaypal, payPage, dodoReady, product } from "../netlify/functions/_apps/pay-core.mjs";
import { dodoAppWebhook } from "../netlify/functions/_apps/webhook.mjs";
import { getSale, _reset } from "../netlify/functions/_apps/sales.mjs";
import { dodoKeys, dodoState, toPid, fromPid, productEnv } from "../netlify/functions/_apps/dodo.mjs";
import { dodoOn } from "../netlify/functions/_region/core.mjs";
import region from "../netlify/functions/region.mjs";

const UK = "u".repeat(40);
const SECRET = "whsec_" + Buffer.from("k".repeat(32)).toString("base64");
const DD = { APP_DODO_ON: "yes", DODO_API_KEY: "dodo_test_" + "x".repeat(20), APP_UNLOCK_SECRET: UK, APP_DODO_WEBHOOK_SECRET: SECRET,
  APP_DODO_PRODUCT_PHOTO_INTL: "pdt_photo123", APP_DODO_PRODUCT_MAPSTORY_INTL: "pdt_map4567" };
const PP = { PAYPAL_CLIENT_ID: "A".repeat(40), PAYPAL_CLIENT_SECRET: "S".repeat(40), APP_UNLOCK_SECRET: UK };
const NOW = Date.UTC(2026, 11, 22, 10);
const DID = "pay_2IjeQm4hqU6RA4Z4kwDee";
let n = 0;
const ip = () => `10.9.0.${++n}`;
const post = (url, body, headers = {}) => new Request(`https://kalpalabs.dpdns.org${url}`, { method: "POST",
  headers: { "content-type": "application/json", ...headers }, body: typeof body === "string" ? body : JSON.stringify(body) });
const J = (obj, status = 200) => new Response(JSON.stringify(obj), { status });

beforeEach(() => { _reset(); });
// 24 Dec 2026: the photo offers ship paused until /apps/photo/ is live (app-pay.test.mjs checks that); the Dodo flow is
// still tested with them switched on.
for (const id of ["photo-in", "photo-intl"]) product(id).on_sale = true;

// Dodo, faked: a $4.99 payment for photo-intl (Dodo adds the buyer's VAT, so total_amount is more than the catalog price).
function fakeDodo({ status = "succeeded", item = "photo-intl", product = "pdt_photo123", refunds = [], disputes = [], checkoutUrl = "https://test.checkout.dodopayments.com/session/cks_1" } = {}) {
  const calls = [];
  const f = async (url, init = {}) => {
    calls.push({ url, init });
    const path = url.replace(/^https:\/\/(test|live)\.dodopayments\.com/, "");
    if (path === "/checkouts" && init.method === "POST") return J({ session_id: "cks_1", checkout_url: checkoutUrl });
    if (path === `/payments/${DID}`) return J({ payment_id: DID, status, total_amount: 599, currency: "EUR", tax: 100,
      created_at: "2026-12-22T09:59:00Z", product_cart: [{ product_id: product, quantity: 1 }], metadata: { app: "kalpa-apps", item }, refunds, disputes });
    return J({ code: "NOT_FOUND" }, 404);
  };
  f.calls = calls;
  return f;
}
const tg = async () => J({ ok: true });   // Telegram, never really called (no bot token in these envs)

test("off by default: no keys, no switch, or no product means no Dodo", () => {
  assert.equal(dodoKeys({}), null);
  assert.equal(dodoKeys({ ...DD, APP_DODO_ON: "" }), null);
  assert.equal(dodoKeys({ ...DD, DODO_API_KEY: "short" }), null);
  assert.equal(dodoKeys(DD).api, "https://test.dodopayments.com");
  assert.equal(dodoKeys({ ...DD, DODO_ENV: "live" }).api, "https://live.dodopayments.com");
  assert.equal(dodoReady(DD, "photo-intl"), true);
  assert.equal(dodoReady(DD, "kids-pack"), false);           // no APP_DODO_PRODUCT_KIDS_PACK set
  assert.equal(productEnv("photo-intl"), "APP_DODO_PRODUCT_PHOTO_INTL");
  for (const env of [{}, DD, { ...DD, APP_DODO_ON: "no" }, { ...DD, DODO_API_KEY: "" }]) assert.equal(dodoOn(env), !!dodoKeys(env));
});

test("our payment ID never looks like Razorpay's", () => {
  assert.equal(toPid(DID), "dd_2IjeQm4hqU6RA4Z4kwDee");
  assert.equal(fromPid(toPid(DID)), DID);
});

test("pay page: Dodo outside India (EU and UK always, with the 14-day box), PayPal only where Dodo is not set up, India gets Razorpay", async () => {
  const de = await payPage("photo-intl", { env: { ...DD, ...PP }, country: "DE" }).text();
  assert.match(de, /with Dodo Payments/);
  assert.match(de, /id="waive"/);
  assert.match(de, /lose my 14-day right to cancel/);
  assert.match(de, /\/apps\/api\/dodo-checkout/);
  assert.doesNotMatch(de, /\/apps\/api\/paypal-order/);
  assert.doesNotMatch(de, /checkout\.razorpay\.com\/v1\/checkout\.js/);
  const gb = await payPage("photo-intl", { env: DD, country: "GB" }).text();
  assert.match(gb, /with Dodo Payments/);
  // 1 Jan 2027: Dodo for every buyer outside India once set up for the offer; PayPal only where Dodo isn't.
  const us = await payPage("photo-intl", { env: { ...DD, ...PP }, country: "US" }).text();
  assert.match(us, /with Dodo Payments/);
  assert.match(us, /seller of record/);
  const br = await payPage("photo-intl", { env: DD, country: "BR" }).text();
  assert.match(br, /with Dodo Payments/);
  const usPp = await payPage("photo-intl", { env: PP, country: "US" }).text();   // Dodo not set up: PayPal
  assert.match(usPp, /with PayPal/);
  assert.doesNotMatch(usPp, /id="waive"/);
  const noProd = await payPage("chartstory-intl", { env: { ...DD, ...PP }, country: "US" }).text();   // no Dodo product for it
  assert.match(noProd, /with PayPal/);
  const off = await payPage("photo-intl", { env: PP, country: "FR" }).text();   // Dodo not set up: EU waits, nothing to press
  assert.match(off, /Paying from the EU, EEA or UK opens soon/);
  assert.doesNotMatch(off, /id="pay"/);
  const inr = await payPage("photo-in", { env: { ...DD, RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s" }, country: "DE" }).text();
  assert.match(inr, /with Razorpay/);                         // a rupee offer stays Razorpay wherever the buyer is
});

test("checkout: needs both ticks, sends the product and offer only, and only goes to Dodo's own domain", async () => {
  assert.equal((await createDodo(post("/apps/api/dodo-checkout", { item: "photo-intl", age: "yes", waive: "yes" }), { env: PP, ip: ip() })).status, 503);
  assert.equal((await createDodo(post("/apps/api/dodo-checkout", { item: "photo-intl", age: "yes" }), { env: DD, ip: ip(), fetchImpl: fakeDodo() })).status, 400);
  assert.equal((await createDodo(post("/apps/api/dodo-checkout", { item: "photo-in", age: "yes", waive: "yes" }), { env: DD, ip: ip() })).status, 400);
  assert.equal((await createDodo(post("/apps/api/dodo-checkout", { item: "nope", age: "yes", waive: "yes" }), { env: DD, ip: ip() })).status, 400);
  const f = fakeDodo();
  const r = await createDodo(post("/apps/api/dodo-checkout", { item: "photo-intl", age: "yes", waive: "yes", amount: 1 }), { env: DD, ip: ip(), fetchImpl: f });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).checkout_url, "https://test.checkout.dodopayments.com/session/cks_1");
  const sent = JSON.parse(f.calls[0].init.body);
  assert.deepEqual(sent.product_cart, [{ product_id: "pdt_photo123", quantity: 1 }]);   // price from Dodo's product, never the browser
  assert.equal(sent.metadata.item, "photo-intl");
  assert.equal(sent.metadata.deliver_now_waiver, "yes");
  assert.equal(sent.return_url, "https://kalpalabs.dpdns.org/apps/pay/photo-intl/?dd=return");
  assert.equal(f.calls[0].init.headers.authorization, `Bearer ${DD.DODO_API_KEY}`);
  const evil = await createDodo(post("/apps/api/dodo-checkout", { item: "photo-intl", age: "yes", waive: "yes" }), { env: DD, ip: ip(), fetchImpl: fakeDodo({ checkoutUrl: "https://evil.example/pay" }) });
  assert.equal(evil.status, 502);
});

test("confirm: a succeeded payment for this offer's product unlocks and is written down", async () => {
  const r = await confirmDodo(post("/apps/api/dodo-confirm", { payment_id: DID }), { env: DD, ip: ip(), now: NOW, fetchImpl: fakeDodo() });
  assert.equal(r.status, 200);
  const v = await r.json();
  assert.equal(v.paid, true);
  assert.equal(v.payment_id, "dd_2IjeQm4hqU6RA4Z4kwDee");
  assert.equal(v.unlock.item, "photo");
  assert.equal(v.unlock.exp, Date.parse("2026-12-22T09:59:00Z") + 30 * 864e5);   // 30 days from when the buyer paid
  const sale = await getSale("dd_2IjeQm4hqU6RA4Z4kwDee", null);
  assert.equal(sale.provider, "dodo");
  assert.equal(sale.amount, 599);           // what Dodo charged, VAT included
  assert.equal(sale.currency, "EUR");
  const ok = await checkUnlock(post("/apps/api/unlock", { unlock: v.unlock }), { env: DD, ip: ip(), now: NOW, fetchImpl: fakeDodo() });
  assert.equal((await ok.json()).ok, true);
});

test("confirm refuses: wrong product, another offer, pending, failed, refunded, lost dispute, bad ID", async () => {
  const c = (f, body = { payment_id: DID }) => confirmDodo(post("/apps/api/dodo-confirm", body), { env: DD, ip: ip(), now: NOW, fetchImpl: f });
  assert.equal((await c(fakeDodo({ product: "pdt_other" }))).status, 409);
  assert.equal((await c(fakeDodo({ item: "naming-kit" }))).status, 409);       // a rupee offer: never through Dodo
  assert.equal((await c(fakeDodo({ status: "processing" }))).status, 202);
  assert.equal((await c(fakeDodo({ status: "failed" }))).status, 409);
  assert.equal((await c(fakeDodo({ refunds: [{ status: "succeeded" }] }))).status, 410);
  _reset();
  assert.equal((await c(fakeDodo({ disputes: [{ dispute_status: "dispute_lost" }] }))).status, 410);
  assert.equal((await c(fakeDodo({ refunds: [{ status: "pending" }] }))).status, 200);   // a refund not yet through doesn't end it
  for (const bad of ["", "dd_abc", "pay_", "pay_abc/../x", "pay_" + "a".repeat(41)]) assert.equal((await c(fakeDodo(), { payment_id: bad })).status, 400);
  assert.equal(dodoState(null, "photo-intl", "pdt_photo123"), "unknown");
});

test("restore with a dd_ payment ID asks Dodo again", async () => {
  const r = await restoreUnlock(post("/apps/api/restore", { payment_id: "dd_2IjeQm4hqU6RA4Z4kwDee", unlocks: "photo" }), { env: DD, ip: ip(), now: NOW, fetchImpl: fakeDodo() });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).message.startsWith("Restored"), true);
  const other = await restoreUnlock(post("/apps/api/restore", { payment_id: "dd_2IjeQm4hqU6RA4Z4kwDee", unlocks: "kids-pack" }), { env: DD, ip: ip(), now: NOW, fetchImpl: fakeDodo() });
  assert.equal(other.status, 409);
});

test("PayPal refuses EU, EEA and UK buyers (their VAT goes through Dodo)", async () => {
  const r = await createPaypal(post("/apps/api/paypal-order", { item: "photo-intl", age: "yes" }), { env: PP, ip: ip(), country: "IE", fetchImpl: async () => J({}) });
  assert.equal(r.status, 409);
});

function signed(body, { secret = SECRET, ts = Math.floor(NOW / 1000), id = "msg_1" } = {}) {
  const key = Buffer.from(secret.replace(/^whsec_/, ""), "base64");
  const sig = createHmac("sha256", key).update(`${id}.${ts}.${body}`).digest("base64");
  return post("/apps/api/dodo-webhook", body, { "webhook-id": id, "webhook-timestamp": String(ts), "webhook-signature": `v1,${sig}` });
}

test("webhook: signed sale is written down, a refund ends it, a bad signature or other app is not touched", async () => {
  const pay = { payment_id: DID, status: "succeeded", total_amount: 599, currency: "EUR", product_cart: [{ product_id: "pdt_photo123", quantity: 1 }], metadata: { app: "kalpa-apps", item: "photo-intl" } };
  const sale = JSON.stringify({ type: "payment.succeeded", data: pay });
  assert.equal((await dodoAppWebhook(signed(sale), { env: { ...DD, APP_DODO_WEBHOOK_SECRET: "" }, now: NOW })).status, 503);
  assert.equal((await dodoAppWebhook(signed(sale, { secret: "whsec_" + Buffer.from("z".repeat(32)).toString("base64") }), { env: DD, now: NOW })).status, 401);
  assert.equal((await dodoAppWebhook(signed(sale, { ts: Math.floor(NOW / 1000) - 3600 }), { env: DD, now: NOW })).status, 401);   // replayed
  const ok = await dodoAppWebhook(signed(sale), { env: DD, now: NOW, fetchImpl: tg });
  assert.equal((await ok.json()).result, "sale");
  assert.equal((await getSale("dd_2IjeQm4hqU6RA4Z4kwDee", null)).state, "paid");
  const tlb = JSON.stringify({ type: "payment.succeeded", data: { ...pay, metadata: { app: "tab-lifeboat", bill: "month" } } });
  assert.equal((await (await dodoAppWebhook(signed(tlb, { id: "msg_2" }), { env: DD, now: NOW })).json()).result, "not_an_app");
  const wrong = JSON.stringify({ type: "payment.succeeded", data: { ...pay, payment_id: "pay_9IjeQm4hqU6RA4Z4kwDee", product_cart: [{ product_id: "pdt_cheap", quantity: 1 }] } });
  assert.equal((await (await dodoAppWebhook(signed(wrong, { id: "msg_3" }), { env: DD, now: NOW })).json()).result, "review");
  const refund = JSON.stringify({ type: "refund.succeeded", data: { refund_id: "ref_1", payment_id: DID, status: "succeeded" } });
  assert.equal((await (await dodoAppWebhook(signed(refund, { id: "msg_4" }), { env: DD, now: NOW, fetchImpl: tg })).json()).result, "ended");
  assert.equal((await getSale("dd_2IjeQm4hqU6RA4Z4kwDee", null)).state, "refunded");
  const unknown = JSON.stringify({ type: "refund.succeeded", data: { payment_id: "pay_7IjeQm4hqU6RA4Z4kwDee" } });
  assert.equal((await (await dodoAppWebhook(signed(unknown, { id: "msg_5" }), { env: DD, now: NOW })).json()).result, "ignored");
});

test("/api/region lifts the EU/UK hold once Dodo is switched on", async () => {
  const ask = async (env) => (await region(new Request("https://x/api/region"), { ip: `10.8.0.${++n}`, geo: { country: { code: "DE" } } }, { env })).json();
  assert.equal((await ask({})).hold, true);
  assert.equal((await ask(DD)).hold, false);
});
