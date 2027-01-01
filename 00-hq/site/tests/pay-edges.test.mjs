// The edges of the money code that a small slip could move without any test noticing (155 code checks, 25 Dec 2026).
// node --test 00-hq/site/tests/pay-edges.test.mjs   (Razorpay is faked; no network)
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import KITS from "../netlify/functions/_kits/catalog.json" with { type: "json" };
import APPS from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { checkStand, standOrder, standVerify, ITEM } from "../netlify/functions/_apps/stand.mjs";
import { signature as appSignature } from "../netlify/functions/_apps/pay-core.mjs";
import { _reset } from "../netlify/functions/_apps/sales.mjs";
import * as K from "../netlify/functions/_kits/pay-core.mjs";

const TEST = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: "u".repeat(40) };
const LIVE = { ...TEST, RAZORPAY_KEY_ID: "rzp_live_abc123", RAZORPAY_WEBHOOK_SECRET: "w".repeat(20), KIT_SALES: "on" };
const J = (o, s = 200) => new Response(JSON.stringify(o), { status: s });
const KIT = "ssc-cgl";
let n = 0;
const ip = () => `10.8.0.${++n}`;
const post = (body, headers = {}) => new Request("https://kalpalabs.dpdns.org/x", { method: "POST", headers: { "content-type": "application/json", ...headers }, body: typeof body === "string" ? body : JSON.stringify(body) });
const quiet = async (fn) => { const e = console.error, l = console.log; console.error = console.log = () => {}; try { return await fn(); } finally { console.error = e; console.log = l; } };
const STAND = { shop: "AB", review: "https://g.page/r/CabcDEF123/review", vpa: "shop@okaxis", name: "Ravi", phone: "9876543210", email: "r@example.com", address: "1-2, Road 3", pin: "500016", agree: "yes" };

beforeEach(() => _reset());

test("kits: live money needs all three, the open shop, the webhook secret and the switch; one missing keeps it closed", () => {
  assert.equal(K.keys(LIVE, true).mode, "live");
  assert.equal(K.keys(LIVE, false), null);
  assert.equal(K.keys({ ...LIVE, RAZORPAY_WEBHOOK_SECRET: " " }, true), null);
  assert.equal(K.keys({ ...LIVE, KIT_SALES: "yes" }, true), null);
  assert.equal(K.keys({ ...LIVE, RAZORPAY_KEY_SECRET: "" }, true), null);
  assert.equal(K.keys(TEST, false).mode, "test", "test keys take no money, so they need no switch");
  assert.equal(K.keys(LIVE)?.mode ?? null, KITS.public_sales === false ? null : "live", "left alone, the shop's own switch decides");
});

test("kits: a body of 2,000 characters is read, 2,001 is refused", async () => {
  const calls = [];
  const good = (len) => { const b = JSON.stringify({ kit: KIT, age: "yes", email: "a@example.com", pad: "" }); return b.replace('""', `"${"x".repeat(len - b.length)}"`); };
  const f = async (u, o) => { calls.push(u); const b = JSON.parse(o.body); return J({ id: "order_EDGE0001", amount: b.amount }); };
  assert.equal((await K.createOrder(post(good(2000)), { env: TEST, fetchImpl: f, ip: ip() })).status, 200);
  assert.equal((await K.createOrder(post(good(2001)), { env: TEST, fetchImpl: f, ip: ip() })).status, 400);
  assert.equal(calls.length, 1);
});

test("kits: a payment for another order, another amount, another currency or a free order is never 'paid'", async () => {
  const oid = "order_EDGE0001", pid = "pay_EDGE00001";
  const ask = (o, p) => quiet(async () => (await K.verifyPayment(post({ razorpay_order_id: oid, razorpay_payment_id: pid, razorpay_signature: K.signature(oid, pid, TEST.RAZORPAY_KEY_SECRET) }),
    { env: TEST, ip: ip(), alert: async () => {}, fetchImpl: async (u) => (u.includes("/orders/") ? J({ id: oid, amount: 19900, notes: { kit: KIT, email: "a@example.com" }, ...o }) : J({ id: pid, order_id: oid, amount: 19900, currency: "INR", status: "captured", ...p })) })).status);
  assert.equal(await ask({}, {}), 200);
  for (const p of [{ order_id: "order_OTHER001" }, { amount: 19899 }, { amount: 19901 }, { currency: "USD" }]) assert.equal(await ask({}, p), 502, JSON.stringify(p));
  assert.equal(await ask({ amount: 0 }, { amount: 0 }), 502, "a zero order");
  assert.equal(await ask({ amount: 199.5 }, { amount: 199.5 }), 502, "half a paisa");
  assert.equal(await ask({ notes: {} }, {}), 502, "an order without a kit");
  assert.equal(await ask({}, { status: "authorized" }), 202, "not captured yet");
});

test("stand: the shortest and longest answers that are right pass, one step past them does not", () => {
  const bad = (over) => { const c = checkStand({ ...STAND, ...over }); return c.ok ? null : c.field; };
  assert.equal(bad({}), null, "a two-letter shop name is a name");
  assert.equal(bad({ shop: "A" }), "shop");
  const link = (len) => { const b = "https://g.page/r/"; return b + "a".repeat(len - b.length); };
  assert.equal(bad({ review: link(250) }), null); assert.equal(bad({ review: link(251) }), "review");
  assert.equal(bad({ review: "http://g.page/r/abc" }), "review"); assert.equal(bad({ review: "https://g.page.evil.example/r/abc" }), "review");
  const mail = (len) => { const b = "@example.com"; return "a".repeat(len - b.length) + b; };
  assert.equal(bad({ email: mail(120) }), null); assert.equal(bad({ email: mail(121) }), "email");
  assert.equal(bad({ name: "Al" }), null); assert.equal(bad({ name: "A" }), "name");
  assert.equal(bad({ address: "1234567890" }), null); assert.equal(bad({ address: "123456789" }), "address");
  assert.deepEqual([checkStand({ ...STAND, pin: "50001" }).ok, checkStand({ ...STAND, pin: "5000161" }).ok, checkStand({ ...STAND, pin: "400016" }).ok], [false, false, false]);
});

test("stand: Razorpay must answer with an order, a real id and our price; a missing size header still works", async () => {
  const was = APPS.items[ITEM].on_sale; APPS.items[ITEM].on_sale = true;
  try {
    const order = (answer, status) => quiet(async () => (await standOrder(post(STAND), { env: TEST, ip: ip(), fetchImpl: async () => J(answer, status) })).status);
    assert.equal(await order({ id: "order_EDGE0001", amount: 39900 }), 200);
    assert.equal(await order({ id: "order_EDGE0001", amount: 39900 }, 500), 502);
    assert.equal(await order({ id: "", amount: 39900 }), 502);
    assert.equal(await order({ id: "order_EDGE0001", amount: 39800 }), 502);
    assert.equal((await standOrder(post(STAND, { "content-length": "3001" }), { env: TEST, ip: ip(), fetchImpl: async () => J({}) })).status, 400);
    assert.equal((await standOrder(post({ ...STAND, pad: "x".repeat(3000) }), { env: TEST, ip: ip(), fetchImpl: async () => J({}) })).status, 400);
  } finally { APPS.items[ITEM].on_sale = was; }
});

test("stand: paid only when order, amount, currency and item all agree", async () => {
  const oid = "order_EDGE0001", pid = "pay_EDGE00001";
  const ask = (o, p) => quiet(async () => (await standVerify(post({ razorpay_order_id: oid, razorpay_payment_id: pid, razorpay_signature: appSignature(oid, pid, TEST.RAZORPAY_KEY_SECRET) }),
    { env: TEST, ip: ip(), fetchImpl: async (u) => (u.includes("/orders/") ? J({ id: oid, amount: 39900, notes: { item: ITEM, shop: "AB", email: "r@example.com" }, ...o }) : u.includes("/payments/") ? J({ id: pid, order_id: oid, amount: 39900, currency: "INR", status: "captured", ...p }) : J({ ok: true })) })).status);
  assert.equal(await ask({}, {}), 200);
  for (const [o, p] of [[{ amount: 39800 }, {}], [{}, { amount: 100 }], [{}, { currency: "USD" }], [{}, { order_id: "order_OTHER001" }], [{ notes: { item: "photo-studio" } }, {}]]) assert.equal(await ask(o, p), 502);
  assert.equal(await ask({}, { status: "failed" }), 202);
});
