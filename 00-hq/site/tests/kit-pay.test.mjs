// Kit checkout (Razorpay Standard Checkout) with Razorpay's API mocked: node --test 00-hq/site/tests/kit-pay.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { keys, createOrder, verifyPayment, payPage, signature, product, LIMIT, PAGE_LIMIT } from "../netlify/functions/_kits/pay-core.mjs";

const SECRET = "test_secret_value_never_shown";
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
  assert.equal(keys({ RAZORPAY_KEY_ID: "rzp_live_A1", RAZORPAY_KEY_SECRET: "s" }).mode, "live");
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
