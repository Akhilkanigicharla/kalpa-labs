// Tests for the app checkout (00-hq/site/netlify/functions/_apps/pay-core.mjs). Razorpay is faked; no network.
// Run: node 00-hq/site/tests/app-pay.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { createOrder, verifyPayment, payPage, product, unlockSig, signature, checkUnlock, restoreUnlock, ready, unlockKey } from "../netlify/functions/_apps/pay-core.mjs";

const UK = "u".repeat(40); // APP_UNLOCK_SECRET in tests
const env = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: UK };
const rzpOnly = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret" };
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

const noNet = async () => new Response("{}", { status: 503 });   // the payment company is not reachable in these checks

// 24 Dec 2026: the photo offers ship off sale (paused) until /apps/photo/ is on the live site. The checkout itself is still
// tested with them: SHIPPED keeps the catalog as it ships, then the two offers are switched on for the flow tests below.
const SHIPPED = { in: { ...product("photo-in") }, intl: { ...product("photo-intl") } };
for (const id of ["photo-in", "photo-intl"]) product(id).on_sale = true;

test("catalog: prices Akhil approved on 12 Dec; photo offers paused until /apps/photo/ is live (24 Dec)", () => {
  assert.equal(SHIPPED.in.amount, 9900); assert.equal(SHIPPED.in.currency, "INR"); assert.equal(SHIPPED.in.on_sale, false);
  assert.equal(SHIPPED.intl.amount, 499); assert.equal(SHIPPED.intl.currency, "USD"); assert.equal(SHIPPED.intl.on_sale, false);
  for (const p of [SHIPPED.in, SHIPPED.intl]) assert.match(p.paused, /opens soon/);
  assert.match(SHIPPED.intl.off, /outside India open soon/, "photo-intl keeps its PayPal line for when it is back on sale");
  assert.equal(product("naming-kit").amount, 19900); assert.equal(product("naming-kit").on_sale, false);
  assert.equal(product("kids-pack").amount, 999); assert.equal(product("kids-pack").currency, "USD"); assert.equal(product("kids-pack").on_sale, false);
  assert.equal(product("__proto__"), null); assert.equal(product("nope"), null);
});

test("catalog: SearchMyAIChats Pro stays off sale until Akhil says go (₹199/mo, ₹1,499/yr, $4.99/mo, $39/yr)", () => {
  const want = { "chatvault-month-in": [19900, "INR", 30], "chatvault-year-in": [149900, "INR", 365], "chatvault-month-intl": [499, "USD", 30], "chatvault-year-intl": [3900, "USD", 365] };
  for (const [id, [amount, currency, days]] of Object.entries(want)) {
    const p = product(id);
    assert.equal(p.amount, amount); assert.equal(p.currency, currency); assert.equal(p.days, days);
    assert.equal(p.unlocks, "chatvault"); assert.equal(p.on_sale, false, `${id} must stay off sale`);
  }
});

test("catalog: Kalpa QR Pro stays off sale with proposal prices until Akhil picks prices and says go", () => {
  const want = { "qr-pro-month-in": [19900, "INR", 30], "qr-pro-year-in": [149900, "INR", 365], "qr-pro-month-intl": [500, "USD", 30], "qr-pro-year-intl": [3900, "USD", 365] };
  for (const [id, [amount, currency, days]] of Object.entries(want)) {
    const p = product(id);
    assert.equal(p.amount, amount); assert.equal(p.currency, currency); assert.equal(p.days, days);
    assert.equal(p.unlocks, "qr-pro"); assert.equal(p.on_sale, false, `${id} must stay off sale`);
    assert.ok(p.off && p.off.length > 10, `${id} says why it is off`);
  }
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
  assert.equal(j.unlock.sig, unlockSig(j.unlock, UK));
  assert.match(j.unlock.sig, /^[a-f0-9]{64}$/);
  assert.match(j.message, /Payment complete/);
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
  for (const page of ["/terms", "/refunds", "/shipping", "/privacy"]) assert.match(html, new RegExp(`href="${page}"`), "the pay box accepts the policies (legal read 13 Dec)");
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

test("pay page: a paused offer (Photo Studio, 24 Dec) takes no money and never links to the missing app", async () => {
  for (const [id, shipped] of [["photo-in", SHIPPED.in], ["photo-intl", SHIPPED.intl]]) {
    const p = product(id), was = p.on_sale;
    p.on_sale = shipped.on_sale;
    try {
      const html = await payPage(id, { env, nonce: "N", ip: ip() }).text();
      assert.match(html, /Kalpa Photo Studio opens soon on this site/);
      assert.doesNotMatch(html, /id="pay"/); assert.doesNotMatch(html, /checkout\.razorpay\.com/); assert.doesNotMatch(html, /id="rpid"/);
      assert.doesNotMatch(html, /href="\/apps\/photo\/"/, "no link to a page that is not on the site");
      assert.match(html, /href="\/">[\s\S]*Kalpa Labs home/);
      const r = await createOrder(post({ item: id, age: "yes" }), { env, fetchImpl: fakeRzp(), ip: ip() });
      assert.equal(r.status, 409); assert.match((await r.json()).error, /opens soon/);
    } finally { p.on_sale = was; }
  }
});

test("pay page: USD price shows in dollars", async () => {
  const html = await payPage("kids-pack", { env, nonce: "N", ip: ip() }).text();
  assert.match(html, /\$9\.99/);
});

// ---- audit 17 Dec 2026, fix 1 + 2: server-signed unlock, checked by the server; restore by payment ID ----
const chk = (unlock) => new Request("https://x/apps/api/unlock", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock }) });
const rst = (body) => new Request("https://x/apps/api/restore", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
const NOW = Date.UTC(2026, 11, 12);

async function realUnlock() {
  const r = await verifyPayment(post(verifyBody()), { env, fetchImpl: fakeRzp(), ip: ip(), now: NOW });
  return (await r.json()).unlock;
}

test("one payment setup: the existing Razorpay keys switch the apps on, no extra secret; no keys means no money taken", async () => {
  assert.equal(ready(rzpOnly), true, "the Razorpay keys already in Netlify are enough (18 Dec 2026)");
  assert.equal(ready(env), true);
  const derived = unlockKey(rzpOnly);
  assert.match(derived, /^[a-f0-9]{64}$/); assert.notEqual(derived, rzpOnly.RAZORPAY_KEY_SECRET);
  assert.equal(unlockKey(rzpOnly), derived, "stable across function copies");
  assert.equal(unlockKey({ ...rzpOnly, APP_UNLOCK_SECRET: "short" }), derived, "a short secret is ignored");
  assert.equal(unlockKey(env), UK, "a set APP_UNLOCK_SECRET still wins");
  const none = {};
  const f = fakeRzp();
  assert.equal((await createOrder(post({ item: "photo-in", age: "yes" }), { env: none, fetchImpl: f, ip: ip() })).status, 503);
  assert.equal((await verifyPayment(post(verifyBody()), { env: none, fetchImpl: f, ip: ip() })).status, 503);
  assert.equal((await restoreUnlock(rst({ payment_id: "pay_XYZ789", unlocks: "photo" }), { env: none, fetchImpl: f, ip: ip() })).status, 503);
  assert.equal((await checkUnlock(chk({ item: "photo", pid: "pay_XYZ789", exp: NOW, sig: "a".repeat(64) }), { env: none, fetchImpl: noNet, ip: ip() })).status, 503);
  assert.equal(f.calls.length, 0);
  const html = await payPage("photo-in", { env: none, nonce: "N", ip: ip() }).text();
  assert.match(html, /Payments open soon/);
  assert.doesNotMatch(html, /checkout\.razorpay\.com/); assert.doesNotMatch(html, /id="rpid"/);
});

test("unlock check: a real unlock passes; the audit's hand-typed line and old-style or edited unlocks are refused", async () => {
  const u = await realUnlock();
  const ok = await (await checkUnlock(chk(u), { env, fetchImpl: noNet, ip: ip(), now: NOW })).json();
  assert.deepEqual(ok, { ok: true, item: "photo", exp: u.exp });
  // the exact line from the audit (row 6): any 32 hex chars and exp 0 used to give clean photos for ever
  const typed = await checkUnlock(chk({ item: "photo", pid: "pay_AAAAAA", exp: 0, sig: "0".repeat(32) }), { env, fetchImpl: noNet, ip: ip(), now: NOW });
  assert.equal(typed.status, 400);
  for (const bad of [
    { ...u, sig: "0".repeat(64) },                                  // made-up signature
    { ...u, exp: u.exp + 365 * 86400000 },                          // end date pushed out
    { ...u, pid: "pay_SOMEONE1" },                                  // another payment ID
    { ...u, item: "naming-kit" },                                   // another app
    { ...u, sig: createHmac("sha256", "s3cret").update(`photo|${u.pid}|${u.exp}`).digest("hex") }, // signed with the Razorpay secret
  ]) assert.deepEqual(await (await checkUnlock(chk(bad), { env, fetchImpl: noNet, ip: ip(), now: NOW })).json(), { ok: false });
  // exp 0 ("no end") is refused for a 30-day offer even when signed with the right key
  const forever = { item: "photo", pid: "pay_XYZ789", exp: 0 }; forever.sig = unlockSig(forever, UK);
  assert.equal((await (await checkUnlock(chk(forever), { env, fetchImpl: noNet, ip: ip(), now: NOW })).json()).ok, false);
  // a lifetime offer (naming kit, days 0) may have exp 0
  const kit = { item: "naming-kit", pid: "pay_XYZ789", exp: 0 }; kit.sig = unlockSig(kit, UK);
  assert.equal((await (await checkUnlock(chk(kit), { env, fetchImpl: noNet, ip: ip(), now: NOW })).json()).ok, true);
  const old = await (await checkUnlock(chk(u), { env, fetchImpl: noNet, ip: ip(), now: u.exp + 1 })).json();
  assert.equal(old.ok, false); assert.equal(old.expired, true);
  assert.equal((await checkUnlock(new Request("https://x/", { method: "GET" }), { env, fetchImpl: noNet, ip: ip() })).status, 405);
});

test("restore by payment ID gives the same unlock the payment gave; refuses other apps, unknown IDs, pending and ended payments", async () => {
  const u = await realUnlock();
  const r = await restoreUnlock(rst({ payment_id: " pay_XYZ789 ", unlocks: "photo" }), { env, fetchImpl: fakeRzp(), ip: ip(), now: NOW });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.deepEqual(j.unlock, u); assert.equal(j.paid, true); assert.equal(j.back, "/apps/photo/");
  assert.equal((await restoreUnlock(rst({ payment_id: "pay_XYZ789", unlocks: "naming-kit" }), { env, fetchImpl: fakeRzp(), ip: ip(), now: NOW })).status, 409);
  assert.equal((await restoreUnlock(rst({ payment_id: "pay_XYZ789", unlocks: "photo" }), { env, fetchImpl: fakeRzp({ payment: { amount: 100 } }), ip: ip(), now: NOW })).status, 409);
  assert.equal((await restoreUnlock(rst({ payment_id: "pay_XYZ789", unlocks: "photo" }), { env, fetchImpl: fakeRzp({ payment: { status: "authorized" } }), ip: ip(), now: NOW })).status, 202);
  const paid = Date.UTC(2026, 10, 1) / 1000;
  assert.equal((await restoreUnlock(rst({ payment_id: "pay_XYZ789", unlocks: "photo" }), { env, fetchImpl: fakeRzp({ payment: { created_at: paid } }), ip: ip(), now: NOW })).status, 410);
  const missing = async () => new Response(JSON.stringify({ error: { code: "BAD_REQUEST_ERROR" } }), { status: 400 });
  assert.equal((await restoreUnlock(rst({ payment_id: "pay_NOPE123", unlocks: "photo" }), { env, fetchImpl: missing, ip: ip(), now: NOW })).status, 404);
  assert.equal((await restoreUnlock(rst({ payment_id: "order_1234567", unlocks: "photo" }), { env, fetchImpl: fakeRzp(), ip: ip() })).status, 400);
  assert.equal((await restoreUnlock(rst({ payment_id: "pay_XYZ789", unlocks: "zzz" }), { env, fetchImpl: fakeRzp(), ip: ip() })).status, 400);
  const who = ip(); let last;
  for (let i = 0; i < 12; i++) last = await restoreUnlock(rst({ payment_id: "pay_XYZ789", unlocks: "photo" }), { env, fetchImpl: fakeRzp(), ip: who, now: NOW });
  assert.equal(last.status, 429, "restore tries are slowed down");
});

test("pay page: Kalpa tokens, fonts and tap feedback; payment-complete block; restore box", async () => {
  const r = payPage("photo-in", { env, nonce: "N0nce", ip: ip() });
  const html = await r.text(), csp = r.headers.get("content-security-policy");
  assert.match(html, /<link rel="stylesheet" href="\/apps\/tokens\.css">/);
  assert.match(html, /<link rel="stylesheet" href="\/tap\.css">/);
  assert.match(html, /<script nonce="N0nce" src="\/tap\.js" defer><\/script>/);
  assert.match(html, /url\(\/fonts\/anek-latin-latin-600-normal\.woff\)/);
  assert.doesNotMatch(html, /system-ui/, "no own font stack");
  assert.match(csp, /style-src 'self'/);
  assert.match(html, /id="done" hidden/); assert.match(html, /Payment complete/); assert.match(html, /Save your photo now/);
  assert.match(html, /Receipt: Razorpay emails it/);
  assert.match(html, /id="rpid"/); assert.match(html, /\/apps\/api\/restore/);
  // an item off sale still lets a past buyer restore, but takes no new money
  const off = await payPage("naming-kit", { env, nonce: "N", ip: ip() }).text();
  assert.match(off, /id="rpid"/); assert.doesNotMatch(off, /checkout\.razorpay\.com/); assert.doesNotMatch(off, /id="pay"/);
});
