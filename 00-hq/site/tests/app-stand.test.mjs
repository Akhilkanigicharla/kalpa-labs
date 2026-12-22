// Printed QR shop stand order (18 Dec 2026). Razorpay and Telegram are faked; no network.
// node --test 00-hq/site/tests/app-stand.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import CATALOG from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { checkStand, standOrder, standVerify, standPage, ITEM } from "../netlify/functions/_apps/stand.mjs";
import { signature, payPage, createOrder, verifyPayment } from "../netlify/functions/_apps/pay-core.mjs";
import { getSale, _reset } from "../netlify/functions/_apps/sales.mjs";
import standFn from "../netlify/functions/app-stand.mjs";

const RZ = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: "u".repeat(40) };
const TG = `1234567890:AA${"x".repeat(33)}`;   // BotFather shape, made up
const GOOD = { shop: "Sri Lakshmi Tiffins", review: "https://g.page/r/CabcDEF123/review", vpa: "SriLakshmi@okaxis", name: "Ravi Kumar",
  phone: "+91 98765 43210", email: " Ravi.K@Example.com ", address: "12-3-45, Main Road, Ameerpet", pin: "500016", agree: "yes" };
let n = 0;
const ip = () => `10.9.0.${++n}`;
const post = (url, body) => new Request(`https://kalpalabs.dpdns.org${url}`, { method: "POST", headers: { "content-type": "application/json" },
  body: typeof body === "string" ? body : JSON.stringify(body) });
const J = (o, s = 200) => new Response(JSON.stringify(o), { status: s });
const onSale = (fn) => async () => { const was = CATALOG.items[ITEM].on_sale; CATALOG.items[ITEM].on_sale = true; try { await fn(); } finally { CATALOG.items[ITEM].on_sale = was; } };

beforeEach(() => _reset());

function fakeRzp({ amount = 39900, status = "captured", notesItem = ITEM } = {}) {
  const calls = [], tg = [];
  const f = async (url, init = {}) => {
    calls.push({ url, init });
    if (url.startsWith("https://api.telegram.org/")) { tg.push(JSON.parse(init.body).text); return J({ ok: true }); }
    if (url.endsWith("/v1/orders") && init.method === "POST") { const b = JSON.parse(init.body); return J({ id: "order_STAND001", amount: b.amount, notes: b.notes }); }
    if (url.includes("/orders/")) return J({ id: "order_STAND001", amount: 39900, notes: { item: notesItem, shop: "Sri Lakshmi Tiffins", email: "ravi.k@example.com" } });
    if (url.includes("/payments/")) return J({ id: "pay_STAND001", order_id: "order_STAND001", amount, currency: "INR", status });
    return J({}, 404);
  };
  f.calls = calls; f.tg = tg;
  return f;
}
const reply = () => { const b = { razorpay_order_id: "order_STAND001", razorpay_payment_id: "pay_STAND001" }; b.razorpay_signature = signature(b.razorpay_order_id, b.razorpay_payment_id, RZ.RAZORPAY_KEY_SECRET); return b; };

test("catalog: the stand is ₹399, a printed item with no unlock, and off until Akhil switches it on", () => {
  const p = CATALOG.items[ITEM];
  assert.equal(p.amount, 39900); assert.equal(p.currency, "INR"); assert.equal(p.kind, "stand");
  assert.equal(p.on_sale, false); assert.equal(p.unlocks, undefined);
});

test("checks: a good order is cleaned (phone to 10 digits, email lower-case, UPI ID lower-case)", () => {
  const c = checkStand(GOOD);
  assert.equal(c.ok, true);
  assert.equal(c.f.phone, "9876543210"); assert.equal(c.f.email, "ravi.k@example.com"); assert.equal(c.f.vpa, "srilakshmi@okaxis");
  assert.equal(checkStand({ ...GOOD, phone: "09876543210" }).f.phone, "9876543210");
  assert.equal(checkStand({ ...GOOD, shop: "శ్రీ లక్ష్మి టిఫిన్స్" }).ok, true, "Telugu shop names pass");
  assert.equal(checkStand({ ...GOOD, name: "D'Souza" }).ok, true, "apostrophes pass");
  assert.equal(checkStand({ ...GOOD, email: "a+shop@icloud.com" }).ok, true, "plus addresses pass");
  assert.equal(checkStand({ ...GOOD, review: "https://maps.app.goo.gl/AbCdEf123" }).ok, true);
});

test("checks: each bad field is named, outside Hyderabad is refused, and markup is stripped", () => {
  const bad = { shop: "", review: "http://g.page/r/x", vpa: "not-a-vpa", name: "R", phone: "12345", email: "nope", address: "short", pin: "50001" };
  for (const [k, v] of Object.entries(bad)) assert.equal(checkStand({ ...GOOD, [k]: v }).field, k, k);
  assert.equal(checkStand({ ...GOOD, review: "https://evil.example/g.page" }).field, "review");
  assert.equal(checkStand({ ...GOOD, review: "javascript:alert(1)" }).field, "review");
  const far = checkStand({ ...GOOD, pin: "530001" });
  assert.equal(far.field, "pin"); assert.match(far.error, /only in Hyderabad/);
  assert.doesNotMatch(checkStand({ ...GOOD, shop: "<b>Shop</b>\u0000\nName" }).f.shop, /[<>\u0000\n]/);
});

test("off: the order call answers 409 with the off line; the page shows it and a free route, no form, no Razorpay script", async () => {
  const r = await standOrder(post("/apps/api/stand-order", GOOD), { env: RZ, fetchImpl: fakeRzp(), ip: ip() });
  assert.equal(r.status, 409);
  const html = await standPage({ env: RZ }).text();
  assert.match(html, /Printed stands open soon/); assert.doesNotMatch(html, /id="f"/); assert.doesNotMatch(html, /checkout\.razorpay\.com\/v1\/checkout\.js/);
});

test("order: details go to Razorpay notes (under 15 keys, each under 256 characters), amount from the catalog, prefill back", onSale(async () => {
  const f = fakeRzp();
  const r = await standOrder(post("/apps/api/stand-order", { ...GOOD, amount: 1 }), { env: RZ, fetchImpl: f, ip: ip() });
  assert.equal(r.status, 200);
  const j = await r.json();
  const sent = JSON.parse(f.calls.find((c) => c.url.endsWith("/v1/orders")).init.body);
  assert.equal(sent.amount, 39900); assert.equal(sent.currency, "INR");
  assert.ok(Object.keys(sent.notes).length <= 15);
  for (const v of Object.values(sent.notes)) assert.ok(String(v).length <= 256);
  assert.equal(sent.notes.item, ITEM); assert.equal(sent.notes.pin, "500016"); assert.equal(sent.notes.phone, "9876543210");
  assert.deepEqual(j.prefill, { name: "Ravi Kumar", email: "ravi.k@example.com", contact: "9876543210" });
  assert.ok(!JSON.stringify(j).includes(RZ.RAZORPAY_KEY_SECRET));
}));

test("order: a bad field comes back named (400), the box must be ticked, no keys means 503, huge bodies refused", onSale(async () => {
  const f = fakeRzp();
  const bad = await standOrder(post("/apps/api/stand-order", { ...GOOD, pin: "110001" }), { env: RZ, fetchImpl: f, ip: ip() });
  assert.equal(bad.status, 400); assert.equal((await bad.json()).field, "pin");
  const tick = await standOrder(post("/apps/api/stand-order", { ...GOOD, agree: "" }), { env: RZ, fetchImpl: f, ip: ip() });
  assert.equal((await tick.json()).field, "agree");
  assert.equal((await standOrder(post("/apps/api/stand-order", GOOD), { env: {}, fetchImpl: f, ip: ip() })).status, 503);
  assert.equal((await standOrder(post("/apps/api/stand-order", { ...GOOD, address: "x".repeat(5000) }), { env: RZ, fetchImpl: f, ip: ip() })).status, 400);
  assert.equal(f.calls.length, 0, "Razorpay is never called for a refused order");
}));

test("order: rate limit after 10 tries a minute from one visitor", onSale(async () => {
  const one = "10.9.9.9", f = fakeRzp();
  let last;
  for (let i = 0; i < 11; i++) last = await standOrder(post("/apps/api/stand-order", GOOD), { env: RZ, fetchImpl: f, ip: one });
  assert.equal(last.status, 429);
}));

test("verify: a captured ₹399 payment is written down, the buyer sees the masked email, Akhil's line has no address", onSale(async () => {
  const f = fakeRzp(), env = { ...RZ, OPS_ALERT_BOT_TOKEN: TG, OPS_ALERT_CHAT_ID: "42" };
  const r = await standVerify(post("/apps/api/stand-verify", reply()), { env, fetchImpl: f, ip: ip() });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.paid, true); assert.equal(j.email, "ra***@example.com"); assert.equal(j.unlock, undefined);
  assert.equal((await getSale("pay_STAND001")).state, "paid");
  assert.match(f.tg[0], /Stand order/); assert.match(f.tg[0], /Notes/);
  assert.doesNotMatch(f.tg[0], /Ameerpet|9876543210|ravi/i);
}));

test("verify: forged, wrong amount, another item and pending payments never place an order", onSale(async () => {
  const forged = { ...reply(), razorpay_signature: "0".repeat(64) };
  assert.equal((await standVerify(post("/apps/api/stand-verify", forged), { env: RZ, fetchImpl: fakeRzp(), ip: ip() })).status, 400);
  assert.equal((await standVerify(post("/apps/api/stand-verify", reply()), { env: RZ, fetchImpl: fakeRzp({ amount: 100 }), ip: ip() })).status, 502);
  assert.equal((await standVerify(post("/apps/api/stand-verify", reply()), { env: RZ, fetchImpl: fakeRzp({ notesItem: "photo-in" }), ip: ip() })).status, 502);
  assert.equal((await standVerify(post("/apps/api/stand-verify", reply()), { env: RZ, fetchImpl: fakeRzp({ status: "authorized" }), ip: ip() })).status, 202);
  assert.equal(await getSale("pay_STAND001"), null);
}));

test("the app checkout never sells the stand as an unlock: /apps/pay/qr-stand/ sends to /apps/stand/, order and verify refuse it", onSale(async () => {
  const pg = payPage(ITEM, { env: RZ });
  assert.equal(pg.status, 302); assert.equal(pg.headers.get("location"), "/apps/stand/");
  assert.equal((await createOrder(post("/apps/api/order", { item: ITEM, age: "yes" }), { env: RZ, fetchImpl: fakeRzp(), ip: ip() })).status, 400);
  const v = await verifyPayment(post("/apps/api/verify", reply()), { env: RZ, fetchImpl: fakeRzp(), ip: ip() });
  assert.equal(v.status, 502); assert.equal((await v.json()).unlock, undefined);
}));

test("page on sale: every field labelled with its own error line, autosave in this tab, strict CSP, noindex, policies linked", onSale(async () => {
  const r = standPage({ env: RZ, nonce: "N0nce" });
  const html = await r.text();
  for (const id of ["shop", "review", "vpa", "name", "phone", "email", "address", "pin"]) {
    assert.match(html, new RegExp(`<label for="${id}">`)); assert.match(html, new RegExp(`id="${id}-e"`));
  }
  assert.match(html, /autocomplete="postal-code"/); assert.match(html, /inputmode="numeric"/); assert.match(html, /type="tel"/);
  assert.match(html, /sessionStorage/); assert.doesNotMatch(html, /localStorage/);
  for (const page of ["/terms", "/refunds", "/shipping", "/privacy"]) assert.match(html, new RegExp(`href="${page}"`));
  assert.match(html, /Hyderabad only/); assert.match(html, /print proof/);
  const csp = r.headers.get("content-security-policy");
  assert.match(csp, /script-src 'nonce-N0nce' https:\/\/checkout\.razorpay\.com/); assert.match(csp, /frame-ancestors 'none'/);
  assert.equal(r.headers.get("x-robots-tag"), "noindex");
  assert.doesNotMatch(html, /\son(click|load|error|submit|change|input)="/);
}));

test("page: an over-long link gets 414 before any work", async () => {
  const r = await standFn(new Request(`https://kalpalabs.dpdns.org/apps/stand/?x=${"a".repeat(2100)}`), { ip: "10.9.9.9" });
  assert.equal(r.status, 414);
  assert.equal((await standFn(new Request("https://kalpalabs.dpdns.org/apps/stand/"), { ip: "10.9.9.10" })).status, 200);
});
