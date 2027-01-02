// The pay sheet's server side (31 Dec 2026): claims, finishing a closed payment, the sheet's page, and opening a paid app on
// another device. Razorpay, PayPal and the mailer are faked; no network. Run: node --test 00-hq/site/tests/app-sheet.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { createOrder, createPaypal, checkUnlock, unlockSig, product, sellerOf, payPage } from "../netlify/functions/_apps/pay-core.mjs";
import { makeClaim, claimTime, makeTicket, readTicket } from "../netlify/functions/_apps/claim.mjs";
import { resumeOrder, TAKE_MS } from "../netlify/functions/_apps/resume.mjs";
import { sheetPage, sheetOf } from "../netlify/functions/_apps/sheet.mjs";
import { moveLink, moveOpen, newTicket, KINDS, DEVICES, _reset as resetMoves } from "../netlify/functions/_apps/move.mjs";
import { moveMail, MAILS } from "../netlify/functions/_apps/mail-link.mjs";
import { endSale, getSale, _reset } from "../netlify/functions/_apps/sales.mjs";
import { _resetToken } from "../netlify/functions/_apps/paypal.mjs";
import SHEETS from "../netlify/functions/_apps/sheets.json" with { type: "json" };

const KEY = "u".repeat(40), NOW = Date.UTC(2026, 11, 31, 12), DAY = 86400000;
const ENV = { APP_UNLOCK_SECRET: KEY, RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", PAYPAL_CLIENT_ID: "A".repeat(40), PAYPAL_CLIENT_SECRET: "S".repeat(40) };
const MAIL = { ...ENV, APP_MAIL_ON: "yes", KIT_MAIL_URL: `https://script.google.com/macros/s/${"a".repeat(40)}/exec`, KIT_MAIL_SECRET: "m".repeat(32) };
let n = 0;
const ip = () => `10.9.${n >> 8}.${++n & 255}`;
const J = (o, status = 200) => new Response(JSON.stringify(o), { status });
const post = (path, body) => new Request(`https://kalpalabs.dpdns.org${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
const call = async (fn, body, o = {}) => { const r = await fn(post("/x", body), { env: ENV, ip: ip(), now: NOW, ...o }); return { status: r.status, body: await r.json() }; };
beforeEach(() => { _reset(); _resetToken(); resetMoves(); });

// A store with the same rules as Netlify Blobs: onlyIfNew / onlyIfMatch writes report whether they counted.
function blobs() {
  const m = new Map(); let tag = 0;
  return { m, get: async (k) => m.get(k)?.data ?? null, getWithMetadata: async (k) => m.get(k) || null,
    set: async (k, data, o = {}) => {
      const was = m.get(k);
      if ((o.onlyIfNew && was) || (o.onlyIfMatch && was?.etag !== o.onlyIfMatch)) return { modified: false };
      m.set(k, { data, etag: `e${++tag}` });
      return { modified: true };
    } };
}
const ORDER = "order_Test12345678";
function razorpay(payments, { item = "mapstory-pro-in", amount = product(item).amount, down = false } = {}) {
  return async (url) => {
    if (down) throw new Error("no network");
    if (url.endsWith(`/orders/${ORDER}`)) return J({ id: ORDER, amount, currency: "INR", notes: { item } });
    if (url.endsWith(`/orders/${ORDER}/payments`)) return J({ items: payments });
    return J({}, 404);
  };
}
const pay = (o = {}) => ({ id: "pay_Test12345678", order_id: ORDER, status: "captured", amount: product("mapstory-pro-in").amount, currency: "INR", amount_refunded: 0, created_at: NOW / 1000 - 60, ...o });
const resume = (body, o = {}) => call(resumeOrder, body, o);
const rzpBody = (o = {}) => ({ provider: "razorpay", order_id: ORDER, claim: makeClaim(KEY, "razorpay", ORDER, NOW - 60000), ...o });

test("a claim fits only its own order, company, key and month", () => {
  const c = makeClaim(KEY, "razorpay", ORDER, NOW);
  assert.equal(claimTime(KEY, "razorpay", ORDER, c, NOW + 5), NOW);
  assert.equal(claimTime(KEY, "paypal", ORDER, c, NOW), 0);
  assert.equal(claimTime(KEY, "razorpay", "order_Other1234567", c, NOW), 0);
  assert.equal(claimTime("v".repeat(40), "razorpay", ORDER, c, NOW), 0);
  assert.equal(claimTime(KEY, "razorpay", ORDER, c, NOW + 31 * DAY), 0);
  for (const bad of ["", null, "x", `${c}.y`, c.slice(0, -1), `zzzzzzzz.${c.split(".")[1]}`]) assert.equal(claimTime(KEY, "razorpay", ORDER, bad, NOW), 0);
  assert.equal(readTicket(KEY, c), null, "a claim is never a ticket");
});

test("a new order comes with a claim that resume accepts", async () => {
  const f = async (u, o) => J({ id: ORDER, amount: JSON.parse(o.body).amount, status: "created" });
  const r = await call(createOrder, { item: "mapstory-pro-in", age: "yes" }, { fetchImpl: f });
  assert.equal(r.status, 200);
  assert.ok(claimTime(KEY, "razorpay", ORDER, r.body.claim));
});

test("resume: paid gives the signed unlock and one sale record; asking again gives the same", async () => {
  const store = blobs(), f = razorpay([pay({ id: "pay_Failed1234567", status: "failed" }), pay()]);
  const a = await resume(rzpBody(), { fetchImpl: f, store }), b = await resume(rzpBody(), { fetchImpl: f, store });
  assert.equal(a.status, 200); assert.equal(a.body.paid, true); assert.equal(a.body.unlock.item, "mapstory-pro");
  assert.deepEqual(a.body.unlock, b.body.unlock);
  assert.equal((await call(checkUnlock, { unlock: a.body.unlock }, { fetchImpl: f, store })).body.ok, true);
  assert.equal((await getSale("pay_Test12345678", store)).state, "paid");
});

test("resume: not paid, still confirming, wrong amount, other order, refunded, no network", async () => {
  const go = (list, o) => resume(rzpBody(), { fetchImpl: razorpay(list, o) });
  assert.deepEqual((await go([])).body, { paid: false, status: "open" });
  assert.deepEqual((await go([pay({ status: "failed" })])).body, { paid: false, status: "open" });
  assert.equal((await go([pay({ status: "authorized" })])).status, 202);
  assert.equal((await go([pay({ amount: 100 })])).body.paid, false);
  assert.equal((await go([pay({ order_id: "order_Else12345678" })])).body.paid, false);
  assert.equal((await go([pay({ status: "refunded", amount_refunded: 99900 })])).status, 410);
  assert.equal((await go([pay({ amount_refunded: 500 })])).status, 410);
  assert.equal((await go([], { down: true })).status, 502);
  assert.equal((await go([pay()], { item: "ssc-cgl", amount: 99900 })).status, 409);
});

test("resume: a refund we already know of ends it even when Razorpay still says captured", async () => {
  const store = blobs();
  await endSale({ pid: "pay_Test12345678", state: "refunded", provider: "razorpay", item: "mapstory-pro-in" }, { store, env: {}, now: NOW });
  const r = await resume(rzpBody(), { fetchImpl: razorpay([pay()]), store });
  assert.equal(r.status, 410); assert.equal(r.body.unlock, undefined);
});

test("resume: without a true claim nothing is looked up, even for a real paid order", async () => {
  let asked = 0; const f = async () => { asked++; return J({}); };
  for (const claim of [undefined, "", "a.b", makeClaim(KEY, "paypal", ORDER, NOW), makeClaim("x".repeat(40), "razorpay", ORDER, NOW)]) assert.equal((await resume(rzpBody({ claim }), { fetchImpl: f })).status, 400);
  assert.equal((await resume(rzpBody({ order_id: "../payments/pay_1" }), { fetchImpl: f })).status, 400);
  assert.equal(asked, 0);
});

const PPO = "5O190127TN364715T";
function paypal({ status = "APPROVED", capture = "COMPLETED", email = "buyer@example.com", refuse = false } = {}) {
  const c = { id: "8AB12345CD678901E", status: capture, amount: { currency_code: "USD", value: (product("mapstory-pro-intl").amount / 100).toFixed(2) }, custom_id: "mapstory-pro-intl", create_time: "2026-12-31T11:59:00Z", supplementary_data: { related_ids: { order_id: PPO } } };
  const order = { id: PPO, status: "COMPLETED", purchase_units: [{ custom_id: c.custom_id, payments: { captures: [c] } }], payer: { email_address: email } }, calls = [];
  const f = async (url, o = {}) => {
    const p = String(url).replace(/^https:\/\/api-m\.(sandbox\.)?paypal\.com/, ""); calls.push([p, o]);
    if (p === "/v1/oauth2/token") return J({ access_token: "tok", expires_in: 3600 });
    if (p === "/v2/checkout/orders") return J({ id: PPO, status: "CREATED" }, 201);
    if (p === `/v2/checkout/orders/${PPO}/capture`) return refuse ? J({ details: [{ issue: "INSTRUMENT_DECLINED" }] }, 422) : J(order, 201);
    if (p === `/v2/checkout/orders/${PPO}`) return J({ ...order, status, purchase_units: status === "COMPLETED" ? order.purchase_units : [{}] });
    if (p.startsWith("/v2/payments/captures/")) return J(c);
    return J({ ok: true, left: 50 });
  };
  return Object.assign(f, { calls });
}
const ppBody = (at = NOW - 60000) => ({ provider: "paypal", order_id: PPO, claim: makeClaim(KEY, "paypal", PPO, at) });

test("PayPal: the sheet's order names no payment source and needs no approval link; the checkout page's order is unchanged", async () => {
  const f = paypal(), r = await call(createPaypal, { item: "mapstory-pro-intl", age: "yes", sheet: true }, { fetchImpl: f });
  assert.equal(r.status, 200); assert.equal(r.body.order_id, PPO); assert.ok(claimTime(KEY, "paypal", PPO, r.body.claim));
  const sent = JSON.parse(f.calls.find(([p]) => p === "/v2/checkout/orders")[1].body);
  assert.equal(sent.payment_source, undefined); assert.equal(sent.purchase_units[0].amount.value, "19.00");
  assert.equal((await call(createPaypal, { item: "mapstory-pro-intl", age: "yes" }, { fetchImpl: f })).status, 502, "the page flow still insists on PayPal's link");
  assert.equal((await call(createPaypal, { item: "mapstory-pro-intl", age: "yes", sheet: true }, { fetchImpl: f, country: "DE" })).status, 409);
});

test("PayPal resume: an approved order is charged only soon after; an old or unapproved one never", async () => {
  const f = paypal(), r = await resume({ ...ppBody(), take: true }, { fetchImpl: f });
  assert.equal(r.body.paid, true); assert.equal(r.body.unlock.pid, "pp_8AB12345CD678901E");
  for (const [o, at] of [[{ status: "APPROVED" }, NOW - TAKE_MS - 1], [{ status: "CREATED" }, NOW], [{ status: "PAYER_ACTION_REQUIRED" }, NOW]]) {
    const g = paypal(o), x = await resume({ ...ppBody(at), take: true }, { fetchImpl: g });
    assert.equal(x.body.paid, false); assert.equal(g.calls.some(([p]) => p.endsWith("/capture")), false);
  }
  assert.equal((await resume(ppBody(NOW - DAY), { fetchImpl: paypal({ status: "COMPLETED" }) })).body.paid, true, "money already taken always counts");
});

test("resume always says where the order stands, so the page never guesses from a status code", async () => {
  const at = async (list) => (await resume(rzpBody(), { fetchImpl: razorpay(list) })).body;
  assert.equal((await at([pay({ status: "created" })])).status, "pending", "a UPI request the buyer may still approve");
  assert.equal((await at([pay({ status: "created", created_at: NOW / 1000 - 3600 })])).status, "open", "given up an hour ago");
  assert.equal((await at([pay({ id: "pay_Extra1234567", status: "refunded", amount_refunded: 99900 }), pay()])).unlock.pid, "pay_Test12345678", "an extra payment sent back never ends the good one");
  assert.equal((await at([pay({ amount_refunded: 99900 })])).status, "refunded");
  assert.equal((await resume(rzpBody({ claim: "a.b" }))).body.status, "not_ours");
  assert.equal((await resume(rzpBody(), { fetchImpl: razorpay([], { down: true }) })).body.status, undefined, "unknown has no status");
});

test("PayPal resume: a refused payment is said as refused, and one the browser says not to finish is left alone", async () => {
  const no = paypal({ refuse: true }), r = await resume({ ...ppBody(), take: true }, { fetchImpl: no });
  assert.equal(r.body.status, "refused"); assert.equal(r.body.paid, false);
  const f = paypal(), left = await resume({ ...ppBody(), take: false }, { fetchImpl: f });
  assert.equal(left.body.status, "open"); assert.equal(f.calls.some(([p]) => p.endsWith("/capture")), false);
  assert.equal((await resume({ ...ppBody(), take: false }, { fetchImpl: paypal({ status: "COMPLETED" }) })).body.paid, true, "money already taken always counts");
  assert.equal((await resume(ppBody(), { fetchImpl: paypal({ status: "COMPLETED", capture: "REFUNDED" }) })).body.status, "refunded");
});

test("the sheet and the full page name the same seller, and both say when it is not open", async () => {
  const dodo = { APP_DODO_ON: "yes", DODO_API_KEY: "d".repeat(40), APP_DODO_PRODUCT_MAPSTORY_PRO_INTL: "pdt_pro12345" }, noPaypal = { ...ENV, PAYPAL_CLIENT_ID: "", PAYPAL_CLIENT_SECRET: "" };
  for (const env of [ENV, noPaypal, { ...ENV, ...dodo }, { ...noPaypal, ...dodo }]) for (const country of ["IN", "US", "DE"]) {
    const html = await sheetPage("mapstory-pro", { env, ip: ip(), country }).text(), o = JSON.parse(/id="data">(.*?)<\/script>/s.exec(html)[1]).offers[0];
    const s = sellerOf(o.id, country, env), page = await payPage(o.id, { env, ip: ip(), country }).text();
    assert.equal(o.via, s.via); assert.equal(o.live, s.live && product(o.id).on_sale);
    assert.equal(/id="off"/.test(page), !o.live, `${o.id} ${country}`);
  }
  assert.equal(sellerOf("mapstory-pro-intl", "DE", ENV).live, false, "no Dodo, no sale to Germany");
  assert.deepEqual(["US", "DE"].map((c) => sellerOf("mapstory-pro-intl", c, { ...ENV, ...dodo })), [{ via: "dodo", live: true }, { via: "dodo", live: true }], "Dodo first abroad, also beside PayPal");
  assert.equal(sellerOf("mapstory-pass-intl", "US", { ...ENV, ...dodo }).via, "paypal", "an offer with no Dodo product falls back to PayPal");
});

test("the same browser asking twice, because the answer got lost, is one use; another browser is not", async () => {
  const store = blobs(), t = ticketOf(await link(store)), me = "a".repeat(32), go = (device) => call(moveOpen, { ticket: t, device }, { store });
  assert.equal((await go(me)).status, 200); assert.equal((await go(me)).status, 200);
  assert.equal((await go("b".repeat(32))).status, 410); assert.equal((await go("a,b")).status, 410); assert.equal((await go()).status, 410);
});

test("the sheet page: right company for the country, only that company allowed, framed only by us", async () => {
  const get = async (o) => { const r = sheetPage("mapstory-pro", { env: ENV, ip: ip(), ...o }), html = await r.text(); return { r, html, data: JSON.parse(/id="data">(.*?)<\/script>/s.exec(html)[1]), csp: r.headers.get("content-security-policy") }; };
  const india = await get({ country: "IN" }), us = await get({ country: "US" }), de = await get({ country: "DE" });
  assert.deepEqual([india.data.offers[0].via, us.data.offers[0].via, de.data.offers[0].via], ["razorpay", "paypal", "dodo"]);
  assert.equal(india.data.offers[0].price, "₹999"); assert.equal(us.data.offers[0].price, "$19");
  assert.match(india.csp, /checkout\.razorpay\.com/); assert.doesNotMatch(india.csp, /paypal/);
  assert.match(us.csp, /paypal\.com/); assert.doesNotMatch(us.csp, /razorpay|unsafe-inline/);
  assert.doesNotMatch(de.csp, /paypal|razorpay/);
  for (const x of [india, us, de]) { assert.match(x.csp, /frame-ancestors 'self'/); assert.equal(x.r.headers.get("x-frame-options"), "SAMEORIGIN"); assert.doesNotMatch(x.html, /s3cret|SSSS|uuuu/); }
  assert.equal((await get({ country: "IN", side: "intl" })).data.offers[0].via, "paypal");
  assert.equal(sheetPage("nothing", { ip: ip() }).status, 404); assert.equal(sheetPage("_note", { ip: ip() }).status, 404); assert.equal(sheetPage("constructor", { ip: ip() }).status, 404);
  assert.match(india.html, /18 or older and I agree/);
});

test("every sheet offer is a real catalog offer in the right currency", () => {
  for (const g of Object.keys(SHEETS).filter((k) => k !== "_note")) for (const o of sheetOf(g).offers) { assert.equal(product(o.in).currency, "INR"); assert.notEqual(product(o.intl).currency, "INR"); assert.equal(product(o.in).unlocks, product(o.intl).unlocks); }
});

const unlock = (o = {}) => { const u = { item: "mapstory-pro", pid: "pay_Test12345678", exp: 0, ...o }; return { ...u, sig: unlockSig(u, KEY) }; };
const quiet = razorpay([pay()]);
const link = async (store, o = {}) => (await call(moveLink, { unlock: unlock(), ...o }, { store, fetchImpl: quiet }));
const ticketOf = (r) => r.body.url.split("#")[1];

test("another device: the code opens the app once, for 15 minutes, and the ticket stays behind the #", async () => {
  const store = blobs(), r = await link(store);
  assert.equal(r.status, 200); assert.match(r.body.url, /^https:\/\/kalpalabs\.dpdns\.org\/apps\/open\/#[\w-]+\.[\w-]{43}$/);
  const first = await call(moveOpen, { ticket: ticketOf(r) }, { store });
  assert.deepEqual(first.body.unlock, unlock()); assert.equal(first.body.back, "/map-story/");
  assert.equal((await call(moveOpen, { ticket: ticketOf(r) }, { store })).status, 410);
  const late = await link(store);
  assert.equal((await call(moveOpen, { ticket: ticketOf(late) }, { store, now: NOW + KINDS.qr.ms + 1 })).status, 410);
});

test("two phones at the same moment: only one gets the last use", async () => {
  const store = blobs(), t = ticketOf(await link(store));
  const all = await Promise.all([1, 2, 3, 4].map(() => call(moveOpen, { ticket: t }, { store })));
  assert.equal(all.filter((r) => r.status === 200).length, 1);
});

test("a link can't be made without a true unlock, changed, or used after a refund", async () => {
  const store = blobs();
  assert.equal((await link(store, { unlock: { ...unlock(), sig: "0".repeat(64) } })).status, 403);
  assert.equal((await link(store, { unlock: null })).status, 400);
  const t = ticketOf(await link(store)), [body, sig] = t.split(".");
  const more = Buffer.from(JSON.stringify({ ...JSON.parse(Buffer.from(body, "base64url")), t: NOW * 2 })).toString("base64url");
  for (const bad of [`${more}.${sig}`, `${body}.${"A".repeat(43)}`, "", null, "x.y.z", makeTicket("w".repeat(40), { k: "qr" }), makeTicket(KEY, { k: "qr" }), makeTicket(KEY, null)]) assert.equal((await call(moveOpen, { ticket: bad }, { store })).status, 400);
  await endSale({ pid: "pay_Test12345678", state: "refunded", provider: "razorpay" }, { store, env: {}, now: NOW });
  assert.equal((await call(moveOpen, { ticket: t }, { store })).status, 410);
});

test("when the count can't be written nobody gets an unlock; one payment opens on a fixed number of devices", async () => {
  const store = blobs(), t = ticketOf(await link(store));
  assert.equal((await call(moveOpen, { ticket: t }, { store: { ...store, set: async () => { throw new Error("down"); } } })).status, 503);
  for (let i = 0; i < DEVICES; i++) assert.equal((await call(moveOpen, { ticket: newTicket(KEY, unlock(), "qr", NOW) }, { store })).status, 200);
  assert.equal((await call(moveOpen, { ticket: newTicket(KEY, unlock(), "qr", NOW) }, { store })).status, 410);
});

test("the mailed link: goes to the receipt's address, which the browser never sees; 3 devices, 30 days, 3 mails", async () => {
  const store = blobs(), sent = [];
  const f = async (url, o) => { if (url.includes("script.google.com")) { sent.push(JSON.parse(o.body)); return J({ ok: true, left: 9 }); } return url.endsWith("/payments/pay_Test12345678") ? J(pay({ email: "buyer@example.com" })) : J({}, 404); };
  const go = (env = MAIL) => call(moveMail, { unlock: unlock() }, { env, store, fetchImpl: f });
  assert.deepEqual((await go(ENV)).body, { sent: false, reason: "off" });
  assert.deepEqual((await go()).body, { sent: true });
  assert.equal(sent[0].to, "buyer@example.com"); assert.equal(sent[0].kind, "app-link");
  assert.equal([...store.m.values()].some((v) => String(v.data).includes("@")), false, "the address is not stored");
  const t = sent[0].link.split("#")[1];
  for (let i = 0; i < 3; i++) assert.equal((await call(moveOpen, { ticket: t }, { store, now: NOW + 29 * DAY })).status, 200);
  assert.equal((await call(moveOpen, { ticket: t }, { store })).status, 410);
  for (let i = 1; i < MAILS; i++) await go();
  assert.deepEqual((await go()).body, { sent: false, reason: "enough" });
  const none = async (url) => (url.endsWith("/payments/pay_Test12345678") ? J(pay({ email: "void@razorpay.com" })) : J({}, 404));
  assert.deepEqual((await call(moveMail, { unlock: unlock() }, { env: MAIL, store: blobs(), fetchImpl: none })).body, { sent: false, reason: "no_email" });
});

test("the mailed link after a PayPal payment uses PayPal's address for the payer", async () => {
  const f = paypal(), r = await call(moveMail, { unlock: unlock({ pid: "pp_8AB12345CD678901E" }) }, { env: MAIL, store: blobs(), fetchImpl: f });
  assert.deepEqual(r.body, { sent: true });
  assert.equal(JSON.parse(f.calls.at(-1)[1].body).to, "buyer@example.com");
});
