// Kit sale step after the 17 Dec 2026 live test (Telegram failed, every webhook got 502, no kit went out):
// node --test 00-hq/site/tests/kit-delivery.test.mjs   (Razorpay, Telegram, the mailer and Netlify Blobs are all faked)
import test from "node:test";
import assert from "node:assert/strict";
import { kitWebhook, webhookSig, LOCK_MS, _reset as resetHook } from "../netlify/functions/_kits/webhook.mjs";
import { kitLinks, mailOn, mailKit, okLink } from "../netlify/functions/_kits/deliver.mjs";
import { tellAkhil, cleanToken } from "../netlify/functions/_kits/alert.mjs";
import { verifyPayment, payPage, signature } from "../netlify/functions/_kits/pay-core.mjs";

const TOKEN = `1234567890:AA${"x".repeat(33)}`;   // BotFather shape, made up (low entropy so secret scanners stay quiet)
const WSECRET = "pv_hook_test_value_1234", KSECRET = "test_secret_value_never_shown";
const MAIL = "https://script.google.com/macros/s/AKfycbFakeDeploymentId_0123456789abcdef/exec";
const LINK = "https://docs.google.com/spreadsheets/d/1FakeSheetId0123456789/copy";
const BASE = { RAZORPAY_KEY_ID: "rzp_test_ABC123xyz", RAZORPAY_KEY_SECRET: KSECRET, RAZORPAY_WEBHOOK_SECRET: WSECRET,
  OPS_ALERT_BOT_TOKEN: TOKEN, OPS_ALERT_CHAT_ID: "42" };
const ON = { ...BASE, KIT_LINKS: JSON.stringify({ "ssc-cgl": LINK }), KIT_MAIL_URL: MAIL, KIT_MAIL_SECRET: "m".repeat(32) };

const event = (name = "order.paid", over = {}) => ({ entity: "event", event: name, payload: {
  payment: { entity: { id: "pay_Live0000001", order_id: "order_Live000001", amount: 19900, currency: "INR", status: "captured", email: "void@razorpay.com", ...over } },
  ...(name === "order.paid" ? { order: { entity: { id: "order_Live000001", amount: 19900, notes: { kit: "ssc-cgl", email: "o'neil@example.com" } } } } : {}) } });
const hook = (body, sig) => {
  const raw = typeof body === "string" ? body : JSON.stringify(body);
  return new Request("https://kalpalabs.dpdns.org/kits/api/webhook", { method: "POST", body: raw,
    headers: { "content-type": "application/json", "x-razorpay-signature": sig ?? webhookSig(raw, WSECRET) } });
};

// One fake internet: Telegram, the Apps Script mailer and Razorpay's order lookup, each with its own answer.
function net({ tg = [200, { ok: true }], mail = [200, { ok: true, left: 99 }], delay = 0 } = {}) {
  const tgSent = [], mailSent = [], rzp = [];
  const f = async (u, o = {}) => {
    if (delay) await new Promise((r) => setTimeout(r, delay));
    if (u.startsWith("https://api.telegram.org/")) {
      tgSent.push({ u, text: JSON.parse(o.body).text });
      if (tg instanceof Error) throw tg;
      return new Response(JSON.stringify(tg[1]), { status: tg[0] });
    }
    if (u === MAIL) {
      mailSent.push(JSON.parse(o.body));
      if (mail instanceof Error) throw mail;
      return new Response(typeof mail[1] === "string" ? mail[1] : JSON.stringify(mail[1]), { status: mail[0] });
    }
    rzp.push(u);
    if (u.endsWith("/orders/order_Live000001")) return new Response(JSON.stringify({ id: "order_Live000001", amount: 19900, notes: { kit: "ssc-cgl", email: "o'neil@example.com" } }));
    return new Response("{}", { status: 404 });
  };
  return { f, tgSent, mailSent, rzp };
}

// Netlify Blobs with its create-only write (onlyIfNew), as @netlify/blobs 11 answers it.
function blobs(init = {}) {
  const m = new Map(Object.entries(init));
  return { m, get: async (k) => (m.has(k) ? m.get(k) : null), delete: async (k) => { m.delete(k); },
    set: async (k, v, o = {}) => { if (o.onlyIfNew && m.has(k)) return { modified: false }; m.set(k, String(v)); return { modified: true, etag: "e1" }; } };
}

function logs(fn) {
  const lines = [], old = console.log;
  console.log = (x) => lines.push(String(x));
  return Promise.resolve().then(fn).finally(() => { console.log = old; }).then((v) => ({ v, lines: lines.map((l) => { try { return JSON.parse(l); } catch { return { raw: l }; } }) }));
}

test("the 17 Dec bug: Telegram refuses the alert -> the sale is still recorded and Razorpay gets 200, not 502", async () => {
  resetHook();
  const n = net({ tg: [400, { ok: false, error_code: 400, description: "Bad Request: chat not found" }] }), st = blobs();
  const { v: r, lines } = await logs(() => kitWebhook(hook(event()), { env: BASE, fetchImpl: n.f, store: st }));
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), { result: "sale", mailed: false, alerted: false });
  const rec = JSON.parse(st.m.get("sale:pay_Live0000001"));
  assert.equal(rec.sale, true);
  assert.equal(rec.kit, "ssc-cgl");
  assert.equal(rec.alert, "http_400");
  const fail = lines.find((l) => l.ev === "ops_alert_failed");
  assert.equal(fail.detail, "http_400: Bad Request: chat not found", "Telegram's own words reach the Netlify log");
  assert.ok(!lines.some((l) => JSON.stringify(l).includes(TOKEN) || JSON.stringify(l).includes("o'neil@")), "no token, no full email in the log");
});

test("Telegram down, slow or answering with the token in its text: 200 every time, and the token never reaches the log", async () => {
  for (const tg of [new Error("network"), Object.assign(new Error("t"), { name: "TimeoutError" }), [401, { ok: false, description: `Unauthorized for bot${TOKEN}` }], [500, "not json"]]) {
    resetHook();
    const { v: r, lines } = await logs(() => kitWebhook(hook(event()), { env: BASE, fetchImpl: net({ tg }).f, store: blobs() }));
    assert.equal(r.status, 200);
    assert.equal((await r.json()).result, "sale");
    assert.ok(!lines.some((l) => JSON.stringify(l).includes(TOKEN)));
  }
});

test("bad signature (forged, wrong secret, tampered body, missing): 401, nothing recorded, mailed or told", async () => {
  resetHook();
  const n = net(), st = blobs(), raw = JSON.stringify(event());
  for (const sig of ["", "f".repeat(64), webhookSig(raw, "wrong_secret_123"), webhookSig(raw.replace("19900", "100"), WSECRET), "not-hex"]) {
    const r = await kitWebhook(hook(raw, sig), { env: ON, fetchImpl: n.f, store: st });
    assert.equal(r.status, 401);
  }
  assert.equal(st.m.size, 0);
  assert.equal(n.mailSent.length + n.tgSent.length + n.rzp.length, 0);
});

test("a paid buyer is emailed the kit once: link, payment ID and full email go only to the mailer; Akhil is told it went", async () => {
  resetHook();
  const n = net(), st = blobs();
  const r = await kitWebhook(hook(event()), { env: ON, fetchImpl: n.f, store: st, now: Date.UTC(2026, 11, 17, 23, 0) });
  assert.deepEqual(await r.json(), { result: "sale", mailed: true, alerted: true });
  assert.equal(n.mailSent.length, 1);
  assert.deepEqual(n.mailSent[0], { secret: "m".repeat(32), to: "o'neil@example.com", kit: "SSC CGL exam kit",
    links: [{ name: "SSC CGL exam kit", url: LINK }], pid: "pay_Live0000001" });
  assert.match(n.tgSent[0].text, /^🧾 Kit sale \(TEST MODE\): SSC CGL exam kit · ₹199 · pay_Live0000001 · buyer o\*\*\*@example\.com · 04:30 IST\.\nKit emailed to the buyer automatically\. Nothing to do\.$/);
  assert.equal(JSON.parse(st.m.get("sale:pay_Live0000001")).mail, "sent");
});

test("duplicate webhooks: Razorpay's repeats and the twin event (order.paid + payment.captured at the same second) send one email", async () => {
  resetHook();
  const n = net({ delay: 5 }), st = blobs();
  const rs = await Promise.all([event("order.paid"), event("payment.captured"), event("order.paid")].map((e) => kitWebhook(hook(e), { env: ON, fetchImpl: n.f, store: st })));
  assert.deepEqual(rs.map((r) => r.status), [200, 200, 200]);
  assert.equal(n.mailSent.length, 1, "one email");
  assert.equal(n.tgSent.length, 1, "one Telegram line");
  resetHook();   // a fresh function copy: Blobs still knows
  const again = await kitWebhook(hook(event("payment.captured")), { env: ON, fetchImpl: n.f, store: st });
  assert.equal((await again.json()).result, "duplicate");
  assert.equal(n.mailSent.length, 1);
});

test("another function copy is emailing right now (fresh lock in Blobs): this copy answers 200 and sends nothing", async () => {
  resetHook();
  const n = net(), now = Date.UTC(2026, 11, 17, 23, 0);
  const st = blobs({ "lock:sale:pay_Live0000001": String(now - 1000) });
  const r = await kitWebhook(hook(event()), { env: ON, fetchImpl: n.f, store: st, clock: () => now });
  assert.equal((await r.json()).result, "duplicate");
  assert.equal(n.mailSent.length, 0);
});

test("a copy stopped mid-send leaves an old lock: after LOCK_MS the next event takes it over and the buyer still gets the email", async () => {
  resetHook();
  const n = net(), now = Date.UTC(2026, 11, 17, 23, 0);
  const st = blobs({ "lock:sale:pay_Live0000001": String(now - LOCK_MS - 1), "sale:pay_Live0000001": JSON.stringify({ sale: true, mail: "pending", tries: 1 }) });
  const r = await kitWebhook(hook(event()), { env: ON, fetchImpl: n.f, store: st, clock: () => now });
  assert.equal((await r.json()).mailed, true);
  assert.equal(n.mailSent.length, 1);
});

test("the mailer fails (HTML error page, ok:false, timeout): 200, Akhil told to send by hand, the twin event tries again", async () => {
  for (const mail of [[200, "<html>Google error</html>"], [200, { ok: false, error: "quota" }], Object.assign(new Error("t"), { name: "TimeoutError" })]) {
    resetHook();
    const bad = net({ mail }), st = blobs();
    const r = await kitWebhook(hook(event()), { env: ON, fetchImpl: bad.f, store: st });
    assert.equal(r.status, 200);
    assert.deepEqual(await r.json(), { result: "sale", mailed: false, alerted: true });
    assert.match(bad.tgSent[0].text, /Send the kit by hand within 24 hours \(auto email: (http_200|quota|timeout)\)/);
    assert.equal(st.m.has("lock:sale:pay_Live0000001"), false, "lock released for a retry");
    const good = net();
    const r2 = await kitWebhook(hook(event("payment.captured")), { env: ON, fetchImpl: good.f, store: st });
    assert.equal((await r2.json()).mailed, true);
    assert.match(good.tgSent[0].text, /Kit emailed to the buyer automatically/, "Akhil learns the retry worked");
  }
});

test("a mailer that keeps failing is tried at most 3 times, and Akhil gets one 'send by hand' line, not one per retry", async () => {
  resetHook();
  const n = net({ mail: [500, "<html>"] }), st = blobs();
  for (let i = 0; i < 5; i++) assert.equal((await kitWebhook(hook(event()), { env: ON, fetchImpl: n.f, store: st })).status, 200);
  assert.equal(n.mailSent.length, 3);
  assert.equal(n.tgSent.length, 1);
});

test("no links or no mailer yet: the sale is recorded, nothing is emailed, Akhil is told to send by hand", async () => {
  for (const env of [BASE, { ...ON, KIT_LINKS: "" }, { ...ON, KIT_MAIL_URL: "" }, { ...ON, KIT_LINKS: "{oops" }]) {
    resetHook();
    const n = net(), st = blobs();
    const r = await kitWebhook(hook(event()), { env, fetchImpl: n.f, store: st });
    assert.deepEqual(await r.json(), { result: "sale", mailed: false, alerted: true });
    assert.equal(n.mailSent.length, 0);
    assert.match(n.tgSent[0].text, /Send the kit by hand within 24 hours \(auto email: (off|no_links)\)/);
  }
});

test("a payment that does not match (wrong amount) is 'needs a look': never emailed, even with links and mailer on", async () => {
  resetHook();
  const n = net(), st = blobs();
  const r = await kitWebhook(hook(event("order.paid", { amount: 100 })), { env: ON, fetchImpl: n.f, store: st });
  assert.equal((await r.json()).result, "review");
  assert.equal(n.mailSent.length, 0);
  assert.match(n.tgSent[0].text, /^⚠️ Kit payment needs a look/);
});

test("an app checkout payment (notes.item, no kit) is left to the app webhook: 200, no 'needs a look', nothing recorded", async () => {
  resetHook();
  const n = net(), st = blobs();
  const ev = { entity: "event", event: "payment.captured", payload: { payment: { entity: { id: "pay_App0000001", order_id: "order_App000001",
    amount: 9900, currency: "INR", status: "captured", notes: { item: "photo-in" } } } } };
  const r = await kitWebhook(hook(ev), { env: ON, fetchImpl: n.f, store: st });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).result, "not_a_kit");
  assert.equal(n.tgSent.length, 0); assert.equal(n.mailSent.length, 0); assert.equal(st.m.size, 0);
  const both = await kitWebhook(hook(event("order.paid", { notes: { item: "photo-in" } })), { env: ON, fetchImpl: n.f, store: st });
  assert.notEqual((await both.json()).result, "not_a_kit", "a kit order still goes through the kit path");
});

test("one Razorpay webhook for every checkout: app payments and refunds on the kit URL reach the app handler after the signature check", async () => {
  resetHook();
  const n = net(), st = blobs(), seen = [];
  const appHook = async (r) => { seen.push({ sig: r.headers.get("x-razorpay-signature"), body: JSON.parse(await r.text()) }); return new Response(JSON.stringify({ result: "sale" }), { status: 200 }); };
  const app = { entity: "event", event: "payment.captured", payload: { payment: { entity: { id: "pay_App0000002", order_id: "order_App000002",
    amount: 9900, currency: "INR", status: "captured", notes: { item: "photo-in" } } } } };
  assert.equal((await (await kitWebhook(hook(app), { env: ON, fetchImpl: n.f, store: st, appHook })).json()).result, "sale");
  const refund = { entity: "event", event: "refund.processed", payload: { refund: { entity: { id: "rfnd_1", payment_id: "pay_App0000002" } } } };
  assert.equal((await (await kitWebhook(hook(refund), { env: ON, fetchImpl: n.f, store: st, appHook })).json()).result, "sale");
  assert.equal(seen.length, 2); assert.equal(seen[1].body.event, "refund.processed");
  assert.equal((await kitWebhook(hook(app, "0".repeat(64)), { env: ON, fetchImpl: n.f, store: st, appHook })).status, 401);
  assert.equal(seen.length, 2, "a forged event never reaches the app handler");
  await kitWebhook(hook(event("order.paid")), { env: ON, fetchImpl: n.f, store: st, appHook });
  assert.equal(seen.length, 2, "a kit sale stays on the kit path");
  assert.equal(n.mailSent.length, 1, "and its kit is emailed as before");
});

test("Blobs down: the sale still answers 200 and the email still goes (memory keeps this copy from sending twice)", async () => {
  resetHook();
  const n = net(), broken = { get: async () => { throw new Error("blobs"); }, set: async () => { throw new Error("blobs"); }, delete: async () => { throw new Error("blobs"); } };
  const r = await kitWebhook(hook(event()), { env: ON, fetchImpl: n.f, store: broken });
  assert.equal((await r.json()).mailed, true);
  await kitWebhook(hook(event("payment.captured")), { env: ON, fetchImpl: n.f, store: broken });
  assert.equal(n.mailSent.length, 1);
});

test("the whole webhook fits Razorpay's 5-second window even when Telegram and the mailer both hang", async () => {
  resetHook();
  const hang = async (u, o) => new Promise((_, rej) => o.signal.addEventListener("abort", () => rej(Object.assign(new Error("t"), { name: "TimeoutError" }))));
  const t0 = Date.now(), keep = setInterval(() => {}, 1000);   // AbortSignal.timeout's timer does not hold the test open
  const r = await kitWebhook(hook(event()), { env: ON, fetchImpl: hang, store: blobs() }).finally(() => clearInterval(keep));
  assert.equal(r.status, 200);
  assert.ok(Date.now() - t0 < 4800, `took ${Date.now() - t0} ms`);
});

test("KIT_LINKS: only https Google links count; a typo never breaks a sale; the bundle needs every kit's link", () => {
  assert.equal(okLink(LINK), LINK);
  for (const bad of ["http://docs.google.com/x", "https://evil.example/x", "https://docs.google.com.evil.io/x", "https://u:p@docs.google.com/x", "javascript:alert(1)", "", null]) assert.equal(okLink(bad), "");
  assert.deepEqual(kitLinks("ssc-cgl", { KIT_LINKS: JSON.stringify({ "ssc-cgl": [LINK, "https://evil.example/x"] }) }), [{ name: "SSC CGL exam kit", url: LINK }]);
  assert.deepEqual(kitLinks("ssc-cgl", { KIT_LINKS: "not json" }), []);
  assert.deepEqual(kitLinks("ssc-cgl", { KIT_LINKS: "[1,2]" }), []);
  assert.deepEqual(kitLinks("nope", { KIT_LINKS: JSON.stringify({ nope: LINK }) }), []);
  assert.deepEqual(kitLinks("__proto__", { KIT_LINKS: "{}" }), []);
  const five = Object.fromEntries(["tgpsc-group2", "tgpsc-group3", "gate-2027-cs", "ssc-cgl", "upsc-cse-2027"].map((k) => [k, LINK]));
  assert.deepEqual(kitLinks("bundle", { KIT_LINKS: JSON.stringify(five) }), [], "half a bundle is not sent");
  assert.equal(kitLinks("bundle", { KIT_LINKS: JSON.stringify({ ...five, "tax-sip-2026-27": LINK }) }).length, 6);
  assert.equal(kitLinks("bundle", { KIT_LINKS: JSON.stringify({ bundle: LINK }) }).length, 1);
});

test("mailer: on only with an Apps Script /exec URL and a long secret; a wrong URL is never called", async () => {
  assert.equal(mailOn(ON), true);
  for (const env of [{ ...ON, KIT_MAIL_URL: "https://evil.example/exec" }, { ...ON, KIT_MAIL_URL: MAIL.replace("/exec", "/dev") }, { ...ON, KIT_MAIL_SECRET: "short" }, {}]) {
    assert.equal(mailOn(env), false);
    let called = 0;
    assert.deepEqual(await mailKit({ to: "a@b.in", kit: "K", links: [{ name: "K", url: LINK }], pid: "pay_1" }, { env, fetchImpl: async () => { called++; } }), { sent: false, reason: "off" });
    assert.equal(called, 0);
  }
});

test("alert token: paste slips are cleaned (spaces, quotes, a 'bot' prefix); a token in the wrong shape is never sent anywhere", async () => {
  assert.equal(cleanToken(`  "bot${TOKEN}" `), TOKEN);
  assert.equal(cleanToken("123:abc"), "");
  let called = 0;
  const r = await tellAkhil("x", { env: { OPS_ALERT_BOT_TOKEN: "my token", OPS_ALERT_CHAT_ID: "42" }, fetchImpl: async () => { called++; } });
  assert.equal(r.reason, "token_malformed");
  assert.equal(called, 0);
  const seen = [];
  await tellAkhil("x", { env: { OPS_ALERT_BOT_TOKEN: `bot${TOKEN}`, OPS_ALERT_CHAT_ID: "42" }, fetchImpl: async (u) => { seen.push(u); return new Response("{}"); } });
  assert.equal(seen[0], `https://api.telegram.org/bot${TOKEN}/sendMessage`, "no doubled 'botbot'");
});

// Buyer side: the pay page after a verified payment.
const reply = (o = "order_Live000001", p = "pay_Live0000001") => ({ razorpay_order_id: o, razorpay_payment_id: p, razorpay_signature: signature(o, p, KSECRET) });
const RZP = (u) => u.endsWith("/orders/order_Live000001") ? [200, { id: "order_Live000001", amount: 19900, notes: { kit: "ssc-cgl", email: "buyer@example.com" } }]
  : u.endsWith("/payments/pay_Live0000001") ? [200, { id: "pay_Live0000001", order_id: "order_Live000001", amount: 19900, currency: "INR", status: "captured", email: "void@razorpay.com" }] : [404, {}];
const rzpFetch = async (u) => { const [s, j] = RZP(u); return new Response(JSON.stringify(j), { status: s }); };
const vpost = (b) => new Request("https://kalpalabs.dpdns.org/kits/api/verify", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) });
let ipn = 0;

test("verify: with a link set, the buyer gets the kit's button at once, and is told the email is coming only when the mailer is on", async () => {
  const j = await (await verifyPayment(vpost(reply()), { env: ON, fetchImpl: rzpFetch, ip: `10.9.0.${++ipn}` })).json();
  assert.equal(j.delivery, "ready");
  assert.deepEqual(j.links, [{ name: "SSC CGL exam kit", url: LINK }]);
  assert.match(j.message, /is ready: open it with the button below\. We are also emailing the link to buyer@example\.com\.$/);
  const noMail = await (await verifyPayment(vpost(reply()), { env: { ...ON, KIT_MAIL_URL: "" }, fetchImpl: rzpFetch, ip: `10.9.0.${++ipn}` })).json();
  assert.ok(!/emailing/.test(noMail.message), "never promise an email that will not be sent");
  const byHand = await (await verifyPayment(vpost(reply()), { env: BASE, fetchImpl: rzpFetch, ip: `10.9.0.${++ipn}` })).json();
  assert.equal(byHand.delivery, "by_hand");
  assert.deepEqual(byHand.links, []);
  assert.match(byHand.message, /within 24 hours: buyer@example\.com/);
});

function el(x = {}) {
  return Object.assign({ className: "", textContent: "", innerHTML: "", disabled: true, hidden: false, value: "", checked: false, on: {}, attrs: {}, kids: [],
    addEventListener(t, f) { this.on[t] = f; }, setAttribute(k, v) { this.attrs[k] = v; }, removeAttribute(k) { delete this.attrs[k]; },
    appendChild(c) { this.kids.push(c); }, focus() {} }, x);
}
async function paidPage(v) {
  const html = await (await payPage("ssc-cgl", { env: ON, nonce: "N" })).text();
  const code = html.match(/<script nonce="N">([\s\S]*?)<\/script>/)[1];
  const els = { age: el(), email: el(), emhint: el(), pay: el(), msg: el(), form: el(), done: el({ hidden: true }), another: el({ hidden: true }), hp: el(),
    "d-pid": el(), "d-next": el(), "d-amt": el(), "d-links": el(), "d-tip": el({ hidden: true }), "d-hand": el({ hidden: true }) };
  const ls = new Map([["kalpa-kit-pay:ssc-cgl", JSON.stringify({ r: { razorpay_payment_id: "pay_Live0000001" }, at: 1, paid: true, v })]]);
  const ctx = { document: { getElementById: (i) => els[i], createElement: () => el() }, navigator: { onLine: true }, AbortSignal,
    window: { localStorage: { getItem: (k) => ls.get(k) ?? null, setItem: (k, x) => ls.set(k, x), removeItem: (k) => ls.delete(k) }, addEventListener() {} },
    fetch: async () => ({ status: 500, json: async () => ({}) }), Razorpay: function () {} };
  new Function(...Object.keys(ctx), code)(...Object.values(ctx));
  return { html, els };
}

test("success state: one big button per kit link (new tab, no referrer), a tip to keep the page; no 'by email' warning", async () => {
  const { html, els } = await paidPage({ payment_id: "pay_Live0000001", amount: 19900, message: "ready", links: [{ name: "SSC CGL exam kit", url: LINK }, { name: "Bad", url: "javascript:alert(1)" }] });
  assert.equal(els.done.hidden, false);
  assert.equal(els["d-links"].kids.length, 1, "a non-Google link from storage is dropped");
  const a = els["d-links"].kids[0];
  assert.deepEqual([a.href, a.target, a.rel, a.className, a.textContent], [LINK, "_blank", "noopener noreferrer", "go", "Open your SSC CGL exam kit"]);
  assert.equal(els["d-tip"].hidden, false);
  assert.equal(els["d-hand"].hidden, true);
  assert.match(html, /id="d-hand" hidden role="note"/);
});

test("error state: no automatic download -> a clear 'comes by email' box with what to do and the support address", async () => {
  const { html, els } = await paidPage({ payment_id: "pay_Live0000001", amount: 19900, message: "Payment received for the SSC CGL exam kit. Your kit comes to this email within 24 hours: buyer@example.com." });
  assert.equal(els["d-hand"].hidden, false);
  assert.equal(els["d-tip"].hidden, true);
  assert.equal(els["d-links"].kids.length, 0);
  assert.match(html, /Your payment is safe\. We send the kit within 24 hours to the email you typed\. Not there after 24 hours\? Check your spam folder, then write to <a href="mailto:hustlerlobo29@gmail\.com">/);
});
