// Kit checkout (Razorpay Standard Checkout) with Razorpay's API mocked: node --test 00-hq/site/tests/kit-pay.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { keys, createOrder, verifyPayment, payPage, signature, product, LIMIT, PAGE_LIMIT } from "../netlify/functions/_kits/pay-core.mjs";

const SECRET = "test_secret_value_never_shown";
const TOKEN = `1234567890:AA${"x".repeat(33)}`;   // BotFather shape, made up (low entropy so secret scanners stay quiet)
const ENV = { RAZORPAY_KEY_ID: "rzp_test_ABC123xyz", RAZORPAY_KEY_SECRET: SECRET };
let ipn = 0;
const ip = () => `10.0.0.${++ipn}`;
const post = (url, body, ct = "application/json") => new Request("https://kalpalabs.dpdns.org" + url, {
  method: "POST", headers: { "content-type": ct }, body: typeof body === "string" ? body : JSON.stringify(body) });

function mock(routes) {
  const calls = [];
  const fetchImpl = async (url, init = {}) => {
    calls.push({ url, init, body: init.body ? JSON.parse(init.body) : null });
    const path = url.replace("https://api.razorpay.com/v1", "");
    const hit = Object.entries(routes).find(([p]) => path === p || (p.endsWith("*") && path.startsWith(p.slice(0, -1))));
    if (!hit) return new Response("{}", { status: 404 });
    const [status, obj] = typeof hit[1] === "function" ? hit[1](init) : hit[1];
    return new Response(JSON.stringify(obj), { status });
  };
  return { fetchImpl, calls };
}

const ORDER = { "/orders": (init) => [200, { id: "order_Test123456", amount: JSON.parse(init.body).amount, currency: "INR", status: "created" }] };

test("keys: only well-formed Razorpay key ids count; mode is read from the id", () => {
  assert.equal(keys({}), null);
  assert.equal(keys({ RAZORPAY_KEY_ID: "abc", RAZORPAY_KEY_SECRET: "x" }), null);
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_test_A1", RAZORPAY_KEY_SECRET: "" }), null);
  assert.equal(keys(ENV).mode, "test");
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s" }), null, "live stays closed without the webhook secret");
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", RAZORPAY_WEBHOOK_SECRET: " " }), null);
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", RAZORPAY_WEBHOOK_SECRET: "w" }), null, "live stays closed until KIT_SALES=on");
  for (const v of ["", "off", "yes", "true", "1"]) assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", RAZORPAY_WEBHOOK_SECRET: "w", KIT_SALES: v }), null, v);
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", KIT_SALES: "on" }), null, "on alone is not enough without the webhook");
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", RAZORPAY_WEBHOOK_SECRET: "w", KIT_SALES: " On " }, true).mode, "live"); assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", RAZORPAY_WEBHOOK_SECRET: "w", KIT_SALES: "on" }, false), null, "a shop closed to the public sells nothing live, whatever KIT_SALES says");
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_test_A1", RAZORPAY_KEY_SECRET: "s", KIT_SALES: "off" }).mode, "test", "test keys ignore the switch");
});

test("order: amount comes from the catalog, never from the browser; key secret never sent back", async () => {
  const m = mock(ORDER);
  const r = await createOrder(post("/kits/api/order", { kit: "tgpsc-group2", age: "yes", email: "Buyer@Example.com ", amount: 100 }), { env: ENV, fetchImpl: m.fetchImpl, ip: ip() });
  const j = await r.json();
  assert.equal(r.status, 200);
  assert.equal(m.calls[0].body.amount, 19900);
  assert.equal(m.calls[0].body.currency, "INR");
  assert.equal(m.calls[0].body.notes.kit, "tgpsc-group2");
  assert.equal(m.calls[0].body.notes.age_consent, "yes");
  assert.match(m.calls[0].body.notes.terms_accepted, /^draft-/); assert.ok(Date.parse(m.calls[0].body.notes.accepted_at));
  assert.equal(m.calls[0].body.notes.email, "buyer@example.com");     // trimmed, lower case, kept in the order
  assert.equal(m.calls[0].init.headers.authorization, "Basic " + Buffer.from(`rzp_test_ABC123xyz:${SECRET}`).toString("base64"));
  assert.deepEqual([j.order_id, j.amount, j.key], ["order_Test123456", 19900, "rzp_test_ABC123xyz"]);
  assert.ok(!JSON.stringify(j).includes(SECRET));
  const b = await createOrder(post("/kits/api/order", { kit: "bundle", age: "yes", email: "buyer@example.com" }), { env: ENV, fetchImpl: m.fetchImpl, ip: ip() });
  assert.equal((await b.json()).amount, 49900);
});

test("order: unknown kit, missing 18+ tick, wrong method, non-JSON and missing keys are refused without calling Razorpay", async () => {
  const m = mock(ORDER);
  const run = (req, env = ENV) => createOrder(req, { env, fetchImpl: m.fetchImpl, ip: ip() });
  assert.equal((await run(post("/kits/api/order", { kit: "rrb-ntpc", age: "yes", email: "buyer@example.com" }))).status, 400);       // off sale
  assert.equal((await run(post("/kits/api/order", { kit: "__proto__", age: "yes", email: "buyer@example.com" }))).status, 400);
  assert.equal((await run(post("/kits/api/order", { kit: "ssc-cgl" }))).status, 400);
  assert.equal((await run(post("/kits/api/order", "kit=ssc-cgl", "application/x-www-form-urlencoded"))).status, 400);
  assert.equal((await run(post("/kits/api/order", "{not json"))).status, 400);
  assert.equal((await run(post("/kits/api/order", "x".repeat(5000)))).status, 400);
  assert.equal((await run(new Request("https://k.example/kits/api/order"))).status, 405);
  assert.equal((await run(post("/kits/api/order", { kit: "ssc-cgl", age: "yes", email: "buyer@example.com" }), {})).status, 503);
  assert.equal(m.calls.length, 0);
});

test("order: Razorpay down, slow or odd reply -> clear 502 saying nothing was charged", async () => {
  for (const f of [async () => { throw new Error("net"); }, mock({ "/orders": [401, { error: { code: "BAD_REQUEST_ERROR" } }] }).fetchImpl,
                   mock({ "/orders": [200, { id: "order_X1234567", amount: 1 }] }).fetchImpl]) {
    const r = await createOrder(post("/kits/api/order", { kit: "ssc-cgl", age: "yes", email: "buyer@example.com" }), { env: ENV, fetchImpl: f, ip: ip() });
    assert.equal(r.status, 502);
    assert.match((await r.json()).error, /Nothing was charged/);
  }
});

test("order: more than LIMIT tries a minute from one visitor get 429", async () => {
  const m = mock(ORDER), who = ip();
  let last;
  for (let i = 0; i <= LIMIT; i++) last = await createOrder(post("/kits/api/order", { kit: "ssc-cgl", age: "yes", email: "buyer@example.com" }), { env: ENV, fetchImpl: m.fetchImpl, ip: who });
  assert.equal(last.status, 429);
});

const PAY_OK = (over = {}) => ({
  "/orders/order_Test123456": [200, { id: "order_Test123456", amount: 19900, notes: { kit: "ssc-cgl" } }],
  "/payments/pay_Test987654": [200, { id: "pay_Test987654", order_id: "order_Test123456", amount: 19900, currency: "INR", status: "captured", email: "buyer@example.com", ...over }],
});
const reply = (sig) => ({ razorpay_order_id: "order_Test123456", razorpay_payment_id: "pay_Test987654",
  razorpay_signature: sig ?? signature("order_Test123456", "pay_Test987654", SECRET) });

test("signature is HMAC-SHA256 of order_id|payment_id with the key secret (Razorpay's formula)", () => {
  assert.equal(signature("order_A", "pay_B", "s"), createHmac("sha256", "s").update("order_A|pay_B").digest("hex"));
});

test("verify: good signature + captured payment of the right amount -> paid, buyer told the kit comes by email", async () => {
  const r = await verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: mock(PAY_OK()).fetchImpl });
  const j = await r.json();
  assert.equal(r.status, 200);
  assert.equal(j.paid, true);
  assert.equal(j.kit, "SSC CGL exam kit");
  assert.match(j.message, /comes to this email within 24 hours: buyer@example.com/);
  assert.ok(!JSON.stringify(j).includes(SECRET));
});

test("verify: forged or malformed signature is refused before any Razorpay call", async () => {
  const m = mock(PAY_OK());
  for (const body of [reply("0".repeat(64)), reply(signature("order_Test123456", "pay_Test987654", "wrong")), reply("not-hex"),
                      { ...reply(), razorpay_order_id: "../orders" }, {}]) {
    const r = await verifyPayment(post("/kits/api/verify", body), { env: ENV, fetchImpl: m.fetchImpl });
    assert.equal(r.status, 400);
  }
  assert.equal(m.calls.length, 0);
});

test("verify: amount, currency, order or kit that don't match -> not paid", async () => {
  for (const over of [{ amount: 100 }, { currency: "USD" }, { order_id: "order_Other12345" }]) {
    const r = await verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: mock(PAY_OK(over)).fetchImpl });
    assert.equal(r.status, 502);
    assert.equal((await r.json()).paid, undefined);
  }
  const unknown = { ...PAY_OK(), "/orders/order_Test123456": [200, { id: "order_Test123456", amount: 19900, notes: { kit: "rrb-ntpc" } }] };
  assert.equal((await verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: mock(unknown).fetchImpl })).status, 502);
});

test("verify: authorized but not yet captured -> 202, honest 'being confirmed' message", async () => {
  const r = await verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: mock(PAY_OK({ status: "authorized" })).fetchImpl });
  const j = await r.json();
  assert.equal(r.status, 202);
  assert.equal(j.paid, false);
  assert.match(j.message, /confirming it/);
});

test("pay page: unknown kit 404; keys missing -> 'opens soon' and no Razorpay script", async () => {
  assert.equal(payPage("nope", { env: ENV }).status, 404);
  const off = await payPage("ssc-cgl", { env: {} }).text();
  assert.match(off, /Payments open soon/);
  assert.ok(!off.includes("checkout.razorpay.com"));
});

test("pay page: checkout.js only with its nonce, strict CSP, 18+ tick before Pay, no secret, noindex", async () => {
  const r = payPage("tgpsc-group2", { env: ENV, nonce: "TESTNONCE" });
  const h = await r.text(), csp = r.headers.get("content-security-policy");
  for (const page of ["/terms", "/refunds", "/shipping", "/privacy"]) assert.match(h, new RegExp(`href="${page}"`), "the pay box accepts the policies (legal read 13 Dec)");
  assert.equal(r.status, 200);
  assert.match(h, /<script nonce="TESTNONCE" src="https:\/\/checkout\.razorpay\.com\/v1\/checkout\.js"/);
  assert.equal((h.match(/<script /g) || []).length, (h.match(/<script nonce="TESTNONCE"/g) || []).length);
  assert.match(csp, /script-src 'nonce-TESTNONCE' https:\/\/checkout\.razorpay\.com/);
  assert.match(csp, /frame-src https:\/\/api\.razorpay\.com/);
  assert.match(csp, /frame-ancestors 'none'/);
  assert.match(h, /id="pay" type="button" disabled/);
  assert.match(h, /I am 18 or older/);
  assert.match(h, /payment\.failed/);
  assert.match(h, /ondismiss/);
  assert.ok(!h.includes(SECRET) && !h.includes("rzp_test_ABC123xyz"));      // the key id comes only from the order reply
  assert.equal(r.headers.get("x-robots-tag"), "noindex");
  assert.equal(product("tgpsc-group2").paise, 19900);
});

test("verify and pay page have their own per-visitor limits", async () => {
  const who = ip();
  let v;
  for (let i = 0; i <= LIMIT; i++) v = await verifyPayment(post("/kits/api/verify", {}), { env: ENV, fetchImpl: mock({}).fetchImpl, ip: who });
  assert.equal(v.status, 429);
  const page = ip();
  let r;
  for (let i = 0; i <= PAGE_LIMIT; i++) r = payPage("ssc-cgl", { env: ENV, ip: page });
  assert.equal(r.status, 429);
  assert.equal(payPage("ssc-cgl", { env: ENV, ip: ip() }).status, 200);
});

test("pay page script: a paid buyer whose verify call is refused (429, 503, 400) still sees their payment ID", async () => {
  const h = await payPage("tgpsc-group2", { env: ENV, nonce: "N" }).text();
  const code = h.match(/<script nonce="N">([\s\S]*?)<\/script>/)[1];
  const el = (x = {}) => Object.assign({ className: "", textContent: "", innerHTML: "", disabled: false, on: {},
    addEventListener(t, f) { this.on[t] = f; }, remove() {}, closest() { return { remove() {} }; } }, x);
  const els = { age: el({ checked: true }), email: el({ value: "buyer@example.com", setAttribute() {}, removeAttribute() {} }), emhint: el(), pay: el(), msg: el() };
  let opts;
  const replies = [[200, { order_id: "order_Test123456", amount: 19900, currency: "INR", key: "rzp_test_X", name: "Kalpa Labs" }],
    [429, { error: "Too many tries. Please wait a minute; your payment is safe with Razorpay." }]];
  const ctx = { document: { getElementById: (i) => els[i] }, navigator: { onLine: true }, AbortSignal,
    fetch: async () => { const [s, j] = replies.shift(); return { status: s, json: async () => j }; },
    Razorpay: function (o) { opts = o; this.on = () => {}; this.open = () => {}; } };
  new Function(...Object.keys(ctx), code)(...Object.values(ctx));
  els.pay.on.click();
  await new Promise((r) => setTimeout(r, 0));
  opts.handler({ razorpay_payment_id: "pay_Test654321", razorpay_order_id: "order_Test123456", razorpay_signature: "x" });
  await new Promise((r) => setTimeout(r, 0));
  assert.match(els.msg.textContent, /Too many tries/);
  assert.match(els.msg.textContent, /pay_Test654321/);
  assert.match(els.msg.textContent, /hustlerlobo29@gmail\.com/);
  assert.equal(els.msg.className, "bad");
});

test("order: no email, a bad email or Razorpay's placeholder address -> 400, nothing sent to Razorpay", async () => {
  for (const email of [undefined, "", "not-an-email", "a@b", "x".repeat(250) + "@gmail.com", "void@razorpay.com", "<a@b.com>"]) {
    const m = mock({});
    const r = await createOrder(post("/kits/api/order", { kit: "ssc-cgl", age: "yes", email }), { env: ENV, fetchImpl: m.fetchImpl, ip: ip() });
    assert.equal(r.status, 400, String(email));
    assert.equal(m.calls.length, 0);
  }
});

test("verify: the kit goes to the email typed on our page, even when Razorpay's payment says void@razorpay.com", async () => {
  const m = mock({ "/orders/order_Test123456": [200, { id: "order_Test123456", amount: 19900, notes: { kit: "ssc-cgl", email: "buyer@example.com" } }],
    "/payments/pay_Test987654": [200, { id: "pay_Test987654", order_id: "order_Test123456", amount: 19900, currency: "INR", status: "captured", email: "void@razorpay.com" }] });
  const body = { razorpay_order_id: "order_Test123456", razorpay_payment_id: "pay_Test987654", razorpay_signature: signature("order_Test123456", "pay_Test987654", SECRET) };
  const r = await verifyPayment(post("/kits/api/verify", body), { env: ENV, fetchImpl: m.fetchImpl, ip: ip() });
  const j = await r.json();
  assert.equal(r.status, 200);
  assert.equal(j.email, "buyer@example.com");
  assert.match(j.message, /buyer@example\.com/);
  assert.ok(!j.message.includes("void@razorpay.com"));
});

test("pay page: email box before Pay, Pay waits for a valid email and the 18+ tick, Razorpay gets it as prefill", async () => {
  const h = await payPage("ssc-cgl", { env: ENV, nonce: "N" }).text();
  assert.match(h, /<input type="email" id="email" name="email" autocomplete="email"/);
  assert.match(h, /to the email you type below/);
  assert.ok(!h.includes("Razorpay window"));
  const code = h.match(/<script nonce="N">([\s\S]*?)<\/script>/)[1];
  assert.match(code, /prefill:\{email:/);
  const el = (x = {}) => Object.assign({ className: "", textContent: "", innerHTML: "", disabled: true, value: "", on: {}, attrs: {},
    addEventListener(t, f) { this.on[t] = f; }, setAttribute(k, v) { this.attrs[k] = v; }, removeAttribute(k) { delete this.attrs[k]; },
    remove() {}, closest() { return { remove() {} }; } }, x);
  const els = { age: el({ checked: false }), email: el(), emhint: el(), pay: el(), msg: el() };
  const sent = [];
  const ctx = { document: { getElementById: (i) => els[i] }, navigator: { onLine: true }, AbortSignal,
    fetch: async (u, o) => { sent.push(JSON.parse(o.body)); return { status: 400, json: async () => ({ error: "x" }) }; },
    Razorpay: function () { this.on = () => {}; this.open = () => {}; } };
  new Function(...Object.keys(ctx), code)(...Object.values(ctx));
  els.age.checked = true; els.age.on.change();
  assert.equal(els.pay.disabled, true);                        // ticked but no email yet
  els.email.value = "name@gmail"; els.email.on.input(); els.email.on.blur();
  assert.equal(els.pay.disabled, true);
  assert.equal(els.email.attrs["aria-invalid"], "true");
  assert.match(els.emhint.textContent, /looks incomplete/);
  els.email.value = " name@gmail.com "; els.email.on.input();
  assert.equal(els.pay.disabled, false);
  els.pay.on.click();
  await new Promise((r) => setTimeout(r, 0));
  assert.deepEqual(sent[0], { kit: "ssc-cgl", age: "yes", email: "name@gmail.com" });
});

// ---------------------------------------------------------------- audit 17 Dec 2026 (03-kits audit kits.md, fix list)
import { readFileSync } from "node:fs";
import { kitWebhook, webhookSig, maskEmail, _reset as resetHook } from "../netlify/functions/_kits/webhook.mjs";
import { opsAlert, _reset as resetAlert } from "../netlify/functions/_kits/alert.mjs";

const tick = () => new Promise((r) => setTimeout(r, 0));
function storage(init = {}) {
  const m = new Map(Object.entries(init));
  return { m, getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) };
}
function el(x = {}) {
  return Object.assign({ className: "", textContent: "", innerHTML: "", disabled: true, hidden: false, value: "", checked: false, on: {}, attrs: {},
    addEventListener(t, f) { this.on[t] = f; }, setAttribute(k, v) { this.attrs[k] = v; }, removeAttribute(k) { delete this.attrs[k]; },
    remove() {}, focus() {}, closest() { return { remove() {} }; } }, x);
}
// Runs the pay page's own script with fake page elements, a fake fetch and a fake localStorage (a phone, minus the browser).
function runPage(kit, { replies = [], ls = storage(), env = ENV } = {}) {
  const h = payPage(kit, { env, nonce: "N" });
  return h.text().then((html) => {
    const code = html.match(/<script nonce="N">([\s\S]*?)<\/script>/)[1];
    const els = { age: el(), email: el(), emhint: el(), pay: el({ textContent: "Pay ₹199 with Razorpay" }), msg: el(), form: el(), done: el({ hidden: true }),
      another: el({ hidden: true }), hp: el(), "d-pid": el(), "d-next": el(), "d-amt": el() };
    const sent = [], rz = {};
    const ctx = { document: { getElementById: (i) => els[i] }, navigator: { onLine: true }, AbortSignal, window: { localStorage: ls, addEventListener() {} },
      fetch: async (u, o) => { sent.push({ u, b: JSON.parse(o.body) }); const [s, j] = replies.shift() || [500, {}]; return { status: s, json: async () => j }; },
      Razorpay: function (o) { rz.opts = o; this.on = (t, f) => { rz[t] = f; }; this.open = () => { rz.opened = true; }; } };
    new Function(...Object.keys(ctx), code)(...Object.values(ctx));
    return { html, els, sent, rz, ls };
  });
}
const R = { razorpay_payment_id: "pay_Test654321", razorpay_order_id: "order_Test123456", razorpay_signature: "a".repeat(64) };
const ORDER_OK = [200, { order_id: "order_Test123456", amount: 19900, currency: "INR", key: "rzp_test_X", name: "Kalpa Labs" }];
const PAID = [200, { paid: true, payment_id: "pay_Test654321", amount: 19900, kit: "SSC CGL exam kit", email: "buyer@example.com",
  message: "Payment received for the SSC CGL exam kit. Your kit comes to this email within 24 hours: buyer@example.com." }];

test("eng 119: an apostrophe email (o'neil@company.in) is a real address and is accepted on both sides", async () => {
  const m = mock(ORDER);
  const r = await createOrder(post("/kits/api/order", { kit: "ssc-cgl", age: "yes", email: "O'Neil@Company.in" }), { env: ENV, fetchImpl: m.fetchImpl, ip: ip() });
  assert.equal(r.status, 200);
  assert.equal(m.calls[0].body.notes.email, "o'neil@company.in");
  const { els } = await runPage("ssc-cgl");
  els.age.checked = true; els.email.value = "o'neil@company.in"; els.email.on.input();
  assert.equal(els.pay.disabled, false);
});

test("eng 122: the hidden honeypot field filled in (a bot) -> 400 and no Razorpay order; people never send it", async () => {
  const m = mock(ORDER);
  const r = await createOrder(post("/kits/api/order", { kit: "ssc-cgl", age: "yes", email: "buyer@example.com", website: "http://spam.example" }), { env: ENV, fetchImpl: m.fetchImpl, ip: ip() });
  assert.equal(r.status, 400);
  assert.equal(m.calls.length, 0);
  const h = await payPage("ssc-cgl", { env: ENV, nonce: "N" }).text();
  assert.match(h, /<div class="hp" aria-hidden="true">[\s\S]*?id="hp" name="leave-empty" tabindex="-1"/);
});

test("Payments case 18: a buyer who paid the order's price is paid even if the catalog price changed since", async () => {
  const routes = { "/orders/order_Test123456": [200, { id: "order_Test123456", amount: 14900, notes: { kit: "ssc-cgl", email: "buyer@example.com" } }],
    "/payments/pay_Test987654": [200, { id: "pay_Test987654", order_id: "order_Test123456", amount: 14900, currency: "INR", status: "captured" }] };
  const r = await verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: mock(routes).fetchImpl, ip: ip() });
  const j = await r.json();
  assert.equal(r.status, 200);
  assert.equal(j.paid, true);
  assert.equal(j.amount, 14900);
  const short = { ...routes, "/payments/pay_Test987654": [200, { id: "pay_Test987654", order_id: "order_Test123456", amount: 100, currency: "INR", status: "captured" }] };
  assert.equal((await verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: mock(short).fetchImpl, ip: ip() })).status, 502);
});

test("eng 50: a verify mismatch tells Akhil (one line, no buyer data); with no bot token nothing is sent", async () => {
  const seen = [];
  const bad = PAY_OK({ amount: 100 });
  await verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: mock(bad).fetchImpl, ip: ip(), alert: async (k) => { seen.push(k); } });
  assert.deepEqual(seen, ["kit_verify_mismatch"]);
  resetAlert();
  const calls = [];
  const f = async (u, o) => { calls.push({ u, b: JSON.parse(o.body) }); return new Response("{}", { status: 200 }); };
  assert.deepEqual(await opsAlert("kit_verify_mismatch", { env: {}, fetchImpl: f }), { sent: false, reason: "off" });
  const env = { OPS_ALERT_BOT_TOKEN: TOKEN, OPS_ALERT_CHAT_ID: "42" };
  assert.equal((await opsAlert("kit_verify_mismatch", { env, fetchImpl: f, now: 1e12 })).sent, true);
  assert.equal((await opsAlert("kit_verify_mismatch", { env, fetchImpl: f, now: 1e12 + 60_000 })).reason, "throttled");   // one an hour
  assert.equal(calls.length, 1);
  assert.ok(!/@/.test(calls[0].b.text));
});

test("Payments case 1 + C12 + success moment: tick, 'Payment complete', kit, amount, payment ID, receipt, refund rule, one first step", async () => {
  const { html, els, rz, ls } = await runPage("ssc-cgl", { replies: [ORDER_OK, PAID] });
  assert.match(html, /<div class="card done" id="done" hidden[^>]*><p class="tick" aria-hidden="true">✓<\/p><h2>Payment complete<\/h2>/);
  assert.match(html, /<b>Your receipt:<\/b> this payment ID/);
  assert.match(html, /tell us within 7 days of paying\. We fix it within 48 hours; if we can't, or you prefer, we refund in full\./);
  assert.match(html, /<a class="go" href="\/kits\/notes\/ssc-cgl\/">Start today: read the free SSC CGL memory notes<\/a>/);
  els.age.checked = true; els.email.value = "buyer@example.com"; els.email.on.input();
  els.pay.on.click(); await tick();
  assert.equal(rz.opened, true);
  rz.opts.handler(R); await tick(); await tick();
  assert.equal(els.done.hidden, false);
  assert.equal(els.form.hidden, true);
  assert.equal(els.pay.hidden, true);
  assert.equal(els["d-pid"].textContent, "pay_Test654321");
  assert.match(els["d-next"].textContent, /within 24 hours: buyer@example\.com/);
  assert.equal(els["d-amt"].textContent, "₹199");
  assert.equal(JSON.parse(ls.getItem("kalpa-kit-pay:ssc-cgl")).paid, true);
});

test("eng 20/117, normal-user 7: a reload after paying shows the payment, not a fresh form (no paying twice)", async () => {
  const ls = storage();
  const a = await runPage("ssc-cgl", { replies: [ORDER_OK], ls });
  a.els.age.checked = true; a.els.email.value = "buyer@example.com"; a.els.email.on.input();
  a.els.pay.on.click(); await tick();
  a.rz.opts.handler(R); await tick(); await tick();          // signal lost: the verify call fails
  assert.match(a.els.msg.textContent, /pay_Test654321/);
  const saved = JSON.parse(ls.getItem("kalpa-kit-pay:ssc-cgl"));
  assert.equal(saved.paid, false);
  assert.equal(saved.r.razorpay_payment_id, "pay_Test654321");
  const b = await runPage("ssc-cgl", { replies: [PAID], ls });   // the buyer reloads the page
  assert.equal(b.els.form.hidden, true);
  assert.equal(b.els.another.hidden, false);
  assert.equal(b.els.pay.textContent, "Check payment status");
  assert.equal(b.els.pay.disabled, false);
  assert.match(b.els.msg.textContent, /You started a payment for this kit on .*pay_Test654321/);
  b.els.pay.on.click(); await tick(); await tick();
  assert.equal(b.sent[0].u, "/kits/api/verify");                  // checks the old payment; never opens a new Razorpay order
  assert.equal(b.rz.opened, undefined);
  assert.equal(b.els.done.hidden, false);
  const c = await runPage("ssc-cgl", { ls });                      // later reloads: the success screen straight away, no network
  assert.equal(c.els.done.hidden, false);
  assert.equal(c.sent.length, 0);
  c.els.another.on.click();                                       // a parent buying a second copy can still do so, on purpose
  assert.equal(ls.getItem("kalpa-kit-pay:ssc-cgl"), null);
  assert.equal(c.els.form.hidden, false);
  assert.equal(c.els.done.hidden, true);
  const other = await runPage("tgpsc-group2", { ls: storage({ "kalpa-kit-pay:ssc-cgl": ls.getItem("kalpa-kit-pay:ssc-cgl") || "" }) });
  assert.equal(other.els.form.hidden, false);                    // another kit's payment does not block this kit
});

test("Payments case 4: a failed payment is not told 'nothing was charged'; it says what happens if money left", async () => {
  const { els, rz } = await runPage("ssc-cgl", { replies: [ORDER_OK] });
  els.age.checked = true; els.email.value = "buyer@example.com"; els.email.on.input();
  els.pay.on.click(); await tick();
  rz["payment.failed"]({ error: { description: "Your bank declined this payment" } });
  assert.match(els.msg.textContent, /^Payment failed: Your bank declined this payment\. If money left your account for this try, your bank or Razorpay usually returns it on its own; write to hustlerlobo29@gmail\.com with the time you paid if it hasn’t arrived within 7 working days/);
  assert.ok(!/Nothing was charged/.test(els.msg.textContent));
  assert.equal(els.pay.disabled, false);                         // they can try again
});

test("Pay page on the Kalpa design system: tokens equal tokens.css, Kalpa fonts, tap feedback with the nonce, Telugu for TS kits", async () => {
  const tokens = readFileSync(new URL("../../design/tokens.css", import.meta.url), "utf8");
  const [light, dark] = [tokens.split("@media")[0], tokens.split("@media (prefers-color-scheme: dark)")[1].split("}}")[0]];
  const r = payPage("tgpsc-group2", { env: ENV, nonce: "N" }), h = await r.text();
  const style = h.match(/<style>([\s\S]*?)<\/style>/)[1];
  const [pl, pd] = [style.match(/\n:root\{([^}]*)\}/)[1], style.match(/prefers-color-scheme:dark\)(?: and \(max-width:0px\))?\{:root\{([^}]*)\}/)[1]];
  for (const [page, src] of [[pl, light], [pd, dark]]) {
    for (const [, name, val] of page.matchAll(/(--[a-z-]+):([^;]+)/g)) {
      const want = src.match(new RegExp(`${name}:([^;]+);`));
      assert.ok(want, `${name} is not a Kalpa token`);
      assert.equal(val.trim(), want[1].trim(), `${name} differs from tokens.css`);
    }
  }
  for (const f of ["rozha-one-latin-400-normal.woff", "anek-latin-latin-400-normal.woff2", "jetbrains-mono-latin-600-normal.woff2", "noto-sans-telugu-telugu-400-normal.woff2"]) {
    assert.match(style, new RegExp(`url\\(/kits/fonts/${f.replace(/\./g, "\\.")}\\)`));
    assert.ok(readFileSync(new URL(`../kits/fonts/${f}`, import.meta.url)).length > 1000, f);   // the file really ships
  }
  assert.ok(!/system-ui,"Noto Sans"/.test(style) && !/#fbf8f1|#2b2118/.test(style));
  assert.match(h, /<link rel="stylesheet" href="\/kits\/tap\.css"><script nonce="N" src="\/kits\/tap\.js" defer><\/script>/);
  assert.match(r.headers.get("content-security-policy"), /style-src 'self' 'unsafe-inline'/);
  assert.match(h, /lang="te">మీ కిట్ పంపాల్సిన ఈమెయిల్/);
  assert.ok(!(await payPage("ssc-cgl", { env: ENV, nonce: "N" }).text()).includes('lang="te"'));   // English-only kit: no Telugu lines
});

test("Fix 14: test keys show a TEST MODE strip; live keys and 'payments off' never do", async () => {
  assert.match(await payPage("ssc-cgl", { env: ENV }).text(), /TEST MODE: Razorpay test keys are on, so no real money is taken/);
  assert.ok(!(await payPage("ssc-cgl", { env: { RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", RAZORPAY_WEBHOOK_SECRET: "w", KIT_SALES: "on" } }).text()).includes("TEST MODE"));
  assert.ok(!(await payPage("ssc-cgl", { env: {} }).text()).includes("TEST MODE"));
});

test("UX 17 + tap 4: an unknown kit gets a styled 404 with tap feedback, a way back and the support email", async () => {
  const r = payPage("nope", { env: ENV, nonce: "N" }), h = await r.text();
  assert.equal(r.status, 404);
  assert.match(h, /<h1>Kit not found<\/h1>/);
  assert.match(h, /<a class="go" href="\/kits\/">See all Kalpa exam kits<\/a>/);
  assert.match(h, /mailto:hustlerlobo29@gmail\.com/);
  assert.match(h, /src="\/kits\/tap\.js"/);
  assert.match(r.headers.get("content-security-policy"), /frame-ancestors 'none'/);
  assert.equal(r.headers.get("x-robots-tag"), "noindex");
});

test("eng 53: the pay page reports its own script errors (no buyer data) through the site's error beacon", async () => {
  const h = await payPage("ssc-cgl", { env: ENV, nonce: "N" }).text();
  assert.match(h, /type:"client_error",kind:"kit_pay"/);
  assert.ok(!/em\.value[^;]*client_error|client_error[^;]*em\.value/.test(h));
});

test("eng 64: load, 600 orders and 600 verifies at once from 300 phones (Razorpay mocked) all answer correctly", async () => {
  const m = mock({ ...ORDER, ...PAY_OK() });
  const t0 = Date.now();
  const jobs = [];
  for (let i = 0; i < 600; i++) {
    const who = `172.16.${i % 300 >> 8}.${i % 300}`;
    jobs.push(createOrder(post("/kits/api/order", { kit: "ssc-cgl", age: "yes", email: `b${i}@example.com` }), { env: ENV, fetchImpl: m.fetchImpl, ip: `o-${who}` }));
    jobs.push(verifyPayment(post("/kits/api/verify", reply()), { env: ENV, fetchImpl: m.fetchImpl, ip: `v-${who}` }));
  }
  const rs = await Promise.all(jobs);
  assert.deepEqual([...new Set(rs.map((r) => r.status))], [200]);
  assert.ok(Date.now() - t0 < 5000, `took ${Date.now() - t0} ms`);
});

// Razorpay webhook (eng 41/50/117, Payments case 2): off without the secret, signed, one line per payment, no full email.
const WSECRET = "whsec_test_value_1234";
const WENV = { ...ENV, RAZORPAY_WEBHOOK_SECRET: WSECRET, OPS_ALERT_BOT_TOKEN: TOKEN, OPS_ALERT_CHAT_ID: "42" };
const event = (over = {}, name = "order.paid") => ({ entity: "event", event: name, payload: {
  payment: { entity: { id: "pay_Test987654", order_id: "order_Test123456", amount: 19900, currency: "INR", status: "captured", email: "void@razorpay.com", ...over } },
  ...(name === "order.paid" ? { order: { entity: { id: "order_Test123456", amount: 19900, notes: { kit: "ssc-cgl", email: "buyer@example.com" } } } } : {}) } });
const hook = (body, { sig, id = "evt_1" } = {}) => {
  const raw = typeof body === "string" ? body : JSON.stringify(body);
  return new Request("https://kalpalabs.dpdns.org/kits/api/webhook", { method: "POST", body: raw,
    headers: { "content-type": "application/json", "x-razorpay-signature": sig ?? webhookSig(raw, WSECRET), "x-razorpay-event-id": id } });
};
function tg(status = 200) {
  const sent = [];
  return { sent, f: async (u, o) => { if (u.startsWith("https://api.telegram.org/")) { sent.push(JSON.parse(o.body).text); return new Response("{}", { status }); }
    return mock({ "/orders/order_Test123456": [200, { id: "order_Test123456", amount: 19900, notes: { kit: "tgpsc-group2", email: "x@y.in" } }] }).fetchImpl(u, o); } };
}

test("webhook: does nothing at all until Akhil sets RAZORPAY_WEBHOOK_SECRET", async () => {
  resetHook();
  const t = tg();
  const r = await kitWebhook(hook(event()), { env: ENV, fetchImpl: t.f });
  assert.equal(r.status, 503);
  assert.equal(t.sent.length, 0);
});

test("webhook: forged, missing or wrong-secret signatures are refused; nothing is sent", async () => {
  resetHook();
  const t = tg(), raw = JSON.stringify(event());
  for (const sig of ["", "0".repeat(64), webhookSig(raw, "another_secret"), webhookSig(raw + " ", WSECRET)]) {
    assert.equal((await kitWebhook(hook(raw, { sig }), { env: WENV, fetchImpl: t.f })).status, 401);
  }
  assert.equal((await kitWebhook(new Request("https://k/kits/api/webhook"), { env: WENV })).status, 405);
  assert.equal((await kitWebhook(hook("x".repeat(70_000)), { env: WENV, fetchImpl: t.f })).status, 413);
  assert.equal(t.sent.length, 0);
});

test("webhook: a sale tells Akhil once (kit, amount, payment ID, masked email), even when Razorpay repeats or sends both events", async () => {
  resetHook();
  const t = tg(), store = new Map();
  const st = { get: async (k) => store.get(k) ?? null, set: async (k, v) => { store.set(k, v); }, delete: async (k) => { store.delete(k); } };
  const r = await kitWebhook(hook(event()), { env: WENV, fetchImpl: t.f, store: st, now: Date.UTC(2026, 11, 17, 9, 0) });
  assert.deepEqual(await r.json(), { result: "sale", mailed: false, alerted: true });
  assert.equal(t.sent.length, 1);
  assert.match(t.sent[0], /^🧾 Kit sale \(TEST MODE\): SSC CGL exam kit · ₹199 · pay_Test987654 · buyer b\*\*\*@example\.com · 14:30 IST\./);
  assert.ok(!t.sent[0].includes("buyer@example.com"));
  assert.equal((await (await kitWebhook(hook(event(), { id: "evt_2" }), { env: WENV, fetchImpl: t.f, store: st })).json()).result, "duplicate");
  resetHook();                                                       // another function copy: the shared store still knows
  assert.equal((await (await kitWebhook(hook(event({}, "payment.captured"), { id: "evt_3" }), { env: WENV, fetchImpl: t.f, store: st })).json()).result, "duplicate");
  assert.equal(t.sent.length, 1);
  assert.equal(maskEmail(""), "no email on the order");
});

test("webhook: payment.captured alone looks the order up; a wrong amount or unknown kit is 'needs a look', never a sale", async () => {
  resetHook();
  const t = tg();
  const r = await kitWebhook(hook(event({ id: "pay_Capture1234" }, "payment.captured")), { env: WENV, fetchImpl: t.f });
  assert.equal((await r.json()).result, "sale");
  assert.match(t.sent[0], /TGPSC Group 2 exam kit · ₹199 · pay_Capture1234 · buyer x\*\*\*@y\.in/);
  const short = event({ id: "pay_Short123456", amount: 100 });
  assert.equal((await (await kitWebhook(hook(short), { env: WENV, fetchImpl: t.f })).json()).result, "review");
  assert.match(t.sent[1], /^⚠️ Kit payment needs a look \(TEST MODE\): pay_Short123456 · ₹1 /);
  const odd = event({ id: "pay_Unknown12345" }); odd.payload.order.entity.notes.kit = "rrb-ntpc";
  assert.equal((await (await kitWebhook(hook(odd), { env: WENV, fetchImpl: t.f })).json()).result, "review");
  assert.equal((await (await kitWebhook(hook({ event: "refund.processed", payload: {} }), { env: WENV, fetchImpl: t.f })).json()).result, "ignored");
});

test("live keys with the webhook secret but KIT_SALES not on: no live sale can start (page says open soon, order and verify 503)", async () => {
  const LIVE = { RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s", RAZORPAY_WEBHOOK_SECRET: "w" };
  let called = 0; const fetchImpl = async () => { called++; return new Response("{}"); };
  const page = await (await payPage("ssc-cgl", { env: LIVE })).text();
  assert.ok(page.includes("Payments open soon") && !page.includes("checkout.razorpay.com"), "no checkout on the page");
  const body = JSON.stringify({ kit: "ssc-cgl", email: "a@b.in", age: true });
  const o = await createOrder(new Request("https://x/kits/api/order", { method: "POST", body }), { env: LIVE, fetchImpl, ip: "198.51.100.71" });
  assert.equal(o.status, 503);
  const v = await verifyPayment(new Request("https://x/kits/api/verify", { method: "POST", body: JSON.stringify({ razorpay_order_id: "order_1", razorpay_payment_id: "pay_1", razorpay_signature: "x" }) }), { env: LIVE, fetchImpl, ip: "198.51.100.72" });
  assert.equal(v.status, 503);
  assert.equal(called, 0, "Razorpay is never called");
});
