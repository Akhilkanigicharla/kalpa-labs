// Tests for the app checkout (00-hq/site/netlify/functions/_apps/pay-core.mjs). Razorpay is faked; no network.
// Run: node 00-hq/site/tests/app-pay.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { createOrder, verifyPayment, payPage, product, unlockSig, signature } from "../netlify/functions/_apps/pay-core.mjs";

const env = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret" };
let n = 0;
const ip = () => `10.0.0.${++n}`; // a new visitor per test so the per-IP brake never trips by accident
const post = (body) => new Request("https://x/apps/api/order", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

function fakeRzp({ order, payment } = {}) {
  const calls = [];
  const f = async (url, init) => {
    calls.push({ url, init });
    const path = url.replace("https://api.razorpay.com/v1", "");
    if (path === "/orders" && init.method === "POST") {
      const b = JSON.parse(init.body);
      return new Response(JSON.stringify({ id: "order_ABC123", amount: b.amount, currency: b.currency, notes: b.notes, ...(order || {}) }), { status: 200 });
    }
    if (path.startsWith("/orders/")) return new Response(JSON.stringify({ id: "order_ABC123", amount: 9900, currency: "INR", notes: { item: "photo-in" }, ...(order || {}) }), { status: 200 });
    if (path.startsWith("/payments/")) return new Response(JSON.stringify({ id: "pay_XYZ789", order_id: "order_ABC123", amount: 9900, currency: "INR", status: "captured", email: "a@b.in", ...(payment || {}) }), { status: 200 });
    return new Response("{}", { status: 404 });
  };
  f.calls = calls;
  return f;
}

test("catalog: prices Akhil approved on 12 Dec, only the photo (India) offer on sale", () => {
  assert.equal(product("photo-in").amount, 9900); assert.equal(product("photo-in").currency, "INR"); assert.equal(product("photo-in").on_sale, true);
  assert.equal(product("photo-intl").amount, 499); assert.equal(product("photo-intl").currency, "USD"); assert.equal(product("photo-intl").on_sale, false);
  assert.equal(product("naming-kit").amount, 19900); assert.equal(product("naming-kit").on_sale, false);
  assert.equal(product("kids-pack").amount, 999); assert.equal(product("kids-pack").currency, "USD"); assert.equal(product("kids-pack").on_sale, false);
  assert.equal(product("__proto__"), null); assert.equal(product("nope"), null);
});

test("order: amount and currency come from the catalog, never from the browser", async () => {
  const f = fakeRzp();
  const r = await createOrder(post({ item: "photo-in", age: "yes", amount: 1 }), { env, fetchImpl: f, ip: ip() });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.amount, 9900); assert.equal(j.currency, "INR"); assert.equal(j.key, env.RAZORPAY_KEY_ID);
  const sent = JSON.parse(f.calls[0].init.body);
  assert.equal(sent.amount, 9900); assert.equal(sent.notes.item, "photo-in");
  assert.ok(!JSON.stringify(j).includes(env.RAZORPAY_KEY_SECRET), "secret never leaves the server");
});

test("order: refuses items not on sale, unknown items, no age tick, GET, no keys", async () => {
  const f = fakeRzp();
  assert.equal((await createOrder(post({ item: "naming-kit", age: "yes" }), { env, fetchImpl: f, ip: ip() })).status, 409);
  assert.equal((await createOrder(post({ item: "kids-pack", age: "yes" }), { env, fetchImpl: f, ip: ip() })).status, 409);
  assert.equal((await createOrder(post({ item: "zzz", age: "yes" }), { env, fetchImpl: f, ip: ip() })).status, 400);
  assert.equal((await createOrder(post({ item: "photo-in" }), { env, fetchImpl: f, ip: ip() })).status, 400);
  assert.equal((await createOrder(new Request("https://x/", { method: "GET" }), { env, fetchImpl: f, ip: ip() })).status, 405);
  assert.equal((await createOrder(post({ item: "photo-in", age: "yes" }), { env: {}, fetchImpl: f, ip: ip() })).status, 503);
  assert.equal(f.calls.length, 0, "no Razorpay call for a refused order");
});

test("order: a burst from one visitor is slowed down", async () => {
  const f = fakeRzp(), who = ip();
  let last;
  for (let i = 0; i < 25; i++) last = await createOrder(post({ item: "photo-in", age: "yes" }), { env, fetchImpl: f, ip: who });
  assert.equal(last.status, 429);
});

function verifyBody(over = {}) {
  const b = { razorpay_order_id: "order_ABC123", razorpay_payment_id: "pay_XYZ789" };
  b.razorpay_signature = signature(b.razorpay_order_id, b.razorpay_payment_id, env.RAZORPAY_KEY_SECRET);
  return { ...b, ...over };
}

test("verify: right signature + captured payment of the right amount gives a signed unlock", async () => {
  const r = await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp(), ip: ip(), now: Date.UTC(2026, 11, 12) });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.paid, true);
  assert.equal(j.unlock.item, "photo"); assert.equal(j.unlock.pid, "pay_XYZ789");
  assert.equal(j.unlock.exp, Date.UTC(2026, 11, 12) + 30 * 86400000);
  assert.equal(j.unlock.sig, unlockSig(j.unlock, env.RAZORPAY_KEY_SECRET));
  assert.equal(j.back, "/apps/photo/");
  // the formula is Razorpay's: HMAC-SHA256(order_id|payment_id, key_secret)
  assert.equal(signature("o", "p", "k"), createHmac("sha256", "k").update("o|p").digest("hex"));
});

test("verify: the days count from when Razorpay took the payment, so an old reply can't renew the unlock", async () => {
  const paid = Date.UTC(2026, 11, 1) / 1000; // created_at is unix seconds
  const r = await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp({ payment: { created_at: paid } }), ip: ip(), now: Date.UTC(2026, 11, 12) });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).unlock.exp, paid * 1000 + 30 * 86400000);
  const late = await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp({ payment: { created_at: paid } }), ip: ip(), now: Date.UTC(2027, 0, 5) });
  assert.equal(late.status, 410);
  const lj = await late.json();
  assert.equal(lj.paid, false); assert.equal(lj.unlock, undefined);
  assert.match(lj.error, /2026-12-31/);
});

test("verify: forged signature, wrong amount, wrong currency, other order, not captured", async () => {
  const bad = verifyBody({ razorpay_signature: "0".repeat(64) });
  assert.equal((await verifyPayment(post(bad), { env, fetchImpl: fakeRzp(), ip: ip() })).status, 400);
  assert.equal((await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp({ payment: { amount: 100 } }), ip: ip() })).status, 502);
  assert.equal((await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp({ payment: { currency: "USD" } }), ip: ip() })).status, 502);
  assert.equal((await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp({ payment: { order_id: "order_OTHER1" } }), ip: ip() })).status, 502);
  const auth = await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp({ payment: { status: "authorized" } }), ip: ip() });
  assert.equal(auth.status, 202);
  const aj = await auth.json();
  assert.equal(aj.paid, false); assert.equal(aj.unlock, undefined);
  assert.equal((await verifyPayment(post({ razorpay_order_id: "x" }), { env, fetchImpl: fakeRzp(), ip: ip() })).status, 400);
});

test("pay page: on-sale item has the 18+ tick, checkout.js with a nonce, strict CSP, the price", async () => {
  const r = payPage("photo-in", { env, nonce: "N0nce", ip: ip() });
  assert.equal(r.status, 200);
  const html = await r.text(), csp = r.headers.get("content-security-policy");
  assert.match(html, /₹99/);
  assert.match(html, /id="age"/);
  assert.match(html, /<script nonce="N0nce" src="https:\/\/checkout\.razorpay\.com\/v1\/checkout\.js"/);
  assert.match(csp, /script-src 'nonce-N0nce' https:\/\/checkout\.razorpay\.com/);
  assert.match(csp, /frame-ancestors 'none'/);
  assert.match(html, /kalpa-unlock:/, "stores the unlock for the app");
  assert.equal(r.headers.get("x-robots-tag"), "noindex");
});

test("pay page: off-sale item shows why, takes no money, loads no checkout script", async () => {
  for (const id of ["naming-kit", "kids-pack", "photo-intl"]) {
    const html = await payPage(id, { env, nonce: "N", ip: ip() }).text();
    assert.doesNotMatch(html, /checkout\.razorpay\.com/);
    assert.doesNotMatch(html, /id="pay"/);
    assert.match(html, /opens? soon/);
  }
  const noKeys = await payPage("photo-in", { env: {}, nonce: "N", ip: ip() }).text();
  assert.match(noKeys, /Payments open soon/);
  assert.doesNotMatch(noKeys, /checkout\.razorpay\.com/);
  assert.equal(payPage("nope", { env, ip: ip() }).status, 404);
});

test("pay page: USD price shows in dollars", async () => {
  const html = await payPage("kids-pack", { env, nonce: "N", ip: ip() }).text();
  assert.match(html, /\$9\.99/);
});
