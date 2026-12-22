// Verified buyer reviews (22 Dec 2026): node --test 00-hq/site/tests/reviews.test.mjs
// Netlify Blobs, Razorpay, Telegram and the Apps Script mailer are all faked; no network.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { reviewToken, tokenOk, reviewLink, askOn, reviewsOn, cleanReview, publish, summary, saveReview, deleteReview, ownReview,
  listPublic, MAX_TEXT, MAX_NAME, SITE } from "../netlify/functions/_reviews/core.mjs";
import { buyerApi, publicApi } from "../netlify/functions/_reviews/api.mjs";
import { kitWebhook, webhookSig, _reset as resetHook } from "../netlify/functions/_kits/webhook.mjs";

const SECRET = "r".repeat(40), ENV = { REVIEW_SECRET: SECRET };
const PID = "pay_Live0000001", PID2 = "pay_Live0000002";

function blobs(init = {}) {
  const m = new Map(Object.entries(init));
  return { m, get: async (k) => (m.has(k) ? m.get(k) : null), delete: async (k) => { m.delete(k); },
    set: async (k, v, o = {}) => { if (o.onlyIfNew && m.has(k)) return { modified: false }; m.set(k, String(v)); return { modified: true }; },
    list: async ({ prefix = "" } = {}) => ({ blobs: [...m.keys()].filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }) };
}
const sale = (kit = "ssc-cgl", mode = "live", ok = true) => JSON.stringify({ kit, sale: ok, mode, mail: "sent", at: "2026-12-20T10:00:00.000Z" });
let ipn = 0;
const ip = () => `198.51.100.${++ipn % 250}`;   // a fresh visitor per call, so the per-IP brake never trips by accident

function req(path, { method = "GET", body, ctype = "application/json" } = {}) {
  return new Request(`${SITE}${path}`, { method, headers: body === undefined ? {} : { "content-type": ctype }, body: body === undefined ? undefined : (typeof body === "string" ? body : JSON.stringify(body)) });
}
const call = async (r, o) => { const res = await buyerApi(r, { ip: ip(), ...o }); return { status: res.status, j: await res.json(), res }; };

test("token: HMAC of the payment ID, 32 hex, checked timing-safe; wrong, short, other-payment or no-secret tokens fail", () => {
  const t = reviewToken(PID, ENV);
  assert.match(t, /^[a-f0-9]{32}$/);
  assert.equal(t, reviewToken(PID, ENV), "stable");
  assert.notEqual(t, reviewToken(PID2, ENV));
  assert.notEqual(t, reviewToken(PID, { REVIEW_SECRET: "x".repeat(40) }), "depends on the secret");
  assert.ok(tokenOk(PID, t, ENV));
  assert.ok(!tokenOk(PID2, t, ENV), "a token works only for its own payment");
  assert.ok(!tokenOk(PID, t.slice(0, 31), ENV) && !tokenOk(PID, t + "0", ENV) && !tokenOk(PID, t.toUpperCase(), ENV));
  assert.ok(!tokenOk(PID, `${t.slice(0, 31)}${t[31] === "0" ? "1" : "0"}`, ENV), "one wrong character");
  assert.ok(!tokenOk("anything", t, ENV) && !tokenOk(PID, null, ENV) && !tokenOk(PID, { length: 32 }, ENV));
  assert.ok(!tokenOk(PID, t, {}) && !tokenOk(PID, reviewToken(PID, { REVIEW_SECRET: "short" }), { REVIEW_SECRET: "short" }), "no or short secret: nothing passes");
  const src = readFileSync(new URL("../netlify/functions/_reviews/core.mjs", import.meta.url), "utf8");
  assert.ok(src.includes("timingSafeEqual(a, b)") && !/===\s*reviewToken|reviewToken\([^)]*\)\s*===/.test(src), "compared with timingSafeEqual only");
});

test("the ask is OFF by default: no REVIEWS_ASK, or no secret, means no link", () => {
  assert.equal(askOn({}), false);
  assert.equal(askOn(ENV), false, "secret alone does not ask");
  assert.equal(askOn({ REVIEWS_ASK: "on" }), false, "flag without a secret does not ask");
  assert.equal(askOn({ REVIEWS_ASK: "yes", ...ENV }), false, "only the exact word on");
  assert.equal(reviewLink(PID, ENV), "");
  assert.equal(askOn({ REVIEWS_ASK: " ON ", ...ENV }), true);
  assert.equal(reviewLink(PID, { REVIEWS_ASK: "on", ...ENV }), `${SITE}/review/?p=${PID}&t=${reviewToken(PID, ENV)}`);
  assert.equal(reviewLink("bad id", { REVIEWS_ASK: "on", ...ENV }), "");
  assert.equal(reviewsOn({}), false);
});

test("validation: rating 1-5 required, caps, consent only when exactly true, honeypot, personal data and odd characters removed", () => {
  for (const r of [0, 6, 2.5, "x", null, undefined, -1]) assert.equal(cleanReview({ rating: r }).ok, false, String(r));
  assert.equal(cleanReview(null).ok, false);
  assert.equal(cleanReview({ rating: 4, website: "http://spam" }).ok, false, "honeypot filled");
  assert.equal(cleanReview({ rating: 4, text: "a".repeat(MAX_TEXT + 1) }).ok, false);
  assert.equal(cleanReview({ rating: 4, name: "n".repeat(MAX_NAME + 1) }).ok, false);
  for (const c of ["true", 1, "on", "yes"]) assert.equal(cleanReview({ rating: 3, consent: c }).review.consent, false, `consent ${c}`);
  const ok = cleanReview({ rating: "5", consent: true, name: "  Sai   Kiran ", text: "Mail me at a.b@gmail.com or +91 98480 22338.\u202eevil\u200b\n\n\n\nExam 2026-12-22 ok" });
  assert.equal(ok.ok, true);
  assert.deepEqual([ok.review.rating, ok.review.consent, ok.review.name], [5, true, "Sai Kiran"]);
  assert.ok(!ok.review.text.includes("gmail") && !ok.review.text.includes("98480"), ok.review.text);
  assert.ok(ok.review.text.includes("[removed]") && ok.review.text.includes("2026-12-22"), "a date is not a phone number");
  assert.ok(!/[\u202e\u200b]/.test(ok.review.text) && !ok.review.text.includes("\n\n\n"));
  assert.equal(cleanReview({ rating: 2, name: "x@y.in" }).review.name, "", "an email as the name falls back to Verified buyer");
  assert.equal(cleanReview({ rating: 1, name: "O'Brien 🙂", text: "<script>alert(1)</script>" }).review.text, "<script>alert(1)</script>", "kept as text; pages use textContent");
});

test("consent filtering: only ticked, not hidden, not test reviews are shown; every rating stays; count and average from shown only", () => {
  const rec = (rating, o = {}) => ({ v: 1, rating, text: "t", name: "", consent: true, test: false, at: "2026-12-21T00:00:00Z", ...o });
  const entries = [
    { pid: "pay_A00000001", rec: rec(5) }, { pid: "pay_A00000002", rec: rec(1) }, { pid: "pay_A00000003", rec: rec(2) },
    { pid: "pay_A00000004", rec: rec(5, { consent: false }) }, { pid: "pay_A00000005", rec: rec(5, { test: true }) },
    { pid: "pay_A00000006", rec: rec(5) }, { pid: "pay_A00000007", rec: rec(9) }, { pid: "pay_A00000008", rec: null }];
  const shown = publish(entries, { REVIEWS_HIDDEN: "pay_A00000006, junk", REVIEWS_INSIDERS: "pay_A00000003" });
  assert.deepEqual(shown.map((r) => r.rating).sort(), [1, 2, 5], "1 and 2 stars are shown; unticked, test, hidden and broken are not");
  assert.ok(shown.every((r) => r.name === "Verified buyer" && /^Verified buyer/.test(r.label) && r.date === "2026-12-21"));
  assert.equal(shown.find((r) => r.rating === 2).label, "Verified buyer · works with Kalpa Labs", "insider disclosed");
  assert.ok(shown.every((r) => !("pid" in r) && !("consent" in r)), "no payment ID leaves the server");
  assert.deepEqual(summary(shown), { count: 3, average: 2.7 });
  assert.deepEqual(summary([]), { count: 0, average: null });
  assert.deepEqual(summary([{ rating: 4 }, { rating: 5 }, { rating: 4 }, { rating: 4 }]), { count: 4, average: 4.3 }, "4.25 rounds to 4.3");
  assert.deepEqual(summary([{ rating: 1 }]), { count: 1, average: 1 });
});

test("store: one review per payment, saving again replaces it (first date kept), deletion removes it", async () => {
  const s = blobs();
  await saveReview(s, "kits/ssc-cgl", PID, { rating: 2, text: "a", name: "", consent: false }, { now: Date.UTC(2026, 11, 20) });
  await saveReview(s, "kits/ssc-cgl", PID, { rating: 4, text: "b", name: "Ravi", consent: true }, { now: Date.UTC(2026, 11, 22) });
  assert.equal(s.m.size, 1);
  const own = await ownReview(s, "kits/ssc-cgl", PID);
  assert.deepEqual([own.rating, own.text, own.name, own.consent, own.at.slice(0, 10), own.updated.slice(0, 10)], [4, "b", "Ravi", true, "2026-12-20", "2026-12-22"]);
  const stored = JSON.parse([...s.m.values()][0]);
  assert.deepEqual(Object.keys(stored).sort(), ["at", "consent", "name", "rating", "test", "text", "updated", "v"], "no email, IP or payment details stored");
  assert.equal((await listPublic(s, "kits/ssc-cgl", {})).count, 1);
  assert.equal(await deleteReview(s, "kits/ssc-cgl", PID), true);
  assert.equal(s.m.size, 0);
  assert.equal(await deleteReview(s, "kits/ssc-cgl", PID), false);
  assert.deepEqual(await listPublic(s, "kits/ssc-cgl", {}), { product: "kits/ssc-cgl", count: 0, average: null, reviews: [] });
});

test("buyer API: link checked first, then the sale; save, edit, read back and delete with the same link", async () => {
  const store = blobs(), saleStore = blobs({ [`sale:${PID}`]: sale() }), t = reviewToken(PID, ENV), o = { env: ENV, store, saleStore };
  let r = await call(req(`/review/api/order?p=${PID}&t=${t}`), o);
  assert.equal(r.status, 200);
  assert.deepEqual([r.j.product, r.j.name, r.j.review], ["kits/ssc-cgl", "SSC CGL exam kit", null]);
  assert.equal(r.res.headers.get("cache-control"), "no-store");
  r = await call(req("/review/api/save", { method: "POST", body: { p: PID, t, rating: 1, text: "Not for me.", consent: true } }), o);
  assert.equal(r.status, 200);
  assert.equal(r.j.shown, true);
  r = await call(req("/review/api/save", { method: "POST", body: { p: PID, t, rating: 3, text: "Better after a week.", consent: true } }), o);
  assert.equal(store.m.size, 1, "edit replaces");
  r = await call(req(`/review/api/order?p=${PID}&t=${t}`), o);
  assert.equal(r.j.review.rating, 3);
  r = await call(req("/review/api/save", { method: "POST", body: { p: PID, t, rating: 3, consent: false } }), o);
  assert.equal(r.j.shown, false);
  assert.match(r.j.message, /not shown/);
  r = await call(req("/review/api/delete", { method: "POST", body: { p: PID, t } }), o);
  assert.deepEqual([r.status, r.j.deleted, store.m.size], [200, true, 0]);
});

test("buyer API refuses: bad or other-payment token 403, unknown or unpaid order 404, no secret 503, bad input 400, wrong method 405", async () => {
  const store = blobs(), saleStore = blobs({ [`sale:${PID}`]: sale(), [`sale:${PID2}`]: sale("ssc-cgl", "live", false) }), o = { env: ENV, store, saleStore };
  const t = reviewToken(PID, ENV);
  assert.equal((await call(req(`/review/api/order?p=${PID}&t=${"0".repeat(32)}`), o)).status, 403);
  assert.equal((await call(req(`/review/api/order?p=${PID2}&t=${t}`), o)).status, 403, "token of another payment");
  assert.equal((await call(req(`/review/api/order?p=${PID2}&t=${reviewToken(PID2, ENV)}`), o)).status, 404, "not a sale");
  assert.equal((await call(req(`/review/api/order?p=pay_Nope0000009&t=${reviewToken("pay_Nope0000009", ENV)}`), o)).status, 404);
  assert.equal((await call(req(`/review/api/order?p=${PID}&t=${t}`), { ...o, env: {} })).status, 503);
  assert.equal((await call(req(`/review/api/order?p=${PID}&t=${t}`), { ...o, store: null })).status, 503);
  assert.equal((await call(req("/review/api/save", { method: "POST", body: { p: PID, t, rating: 7 } }), o)).status, 400);
  assert.equal((await call(req("/review/api/save", { method: "POST", body: { p: PID, t, rating: 4, website: "x" } }), o)).status, 400);
  assert.equal((await call(req("/review/api/save", { method: "POST", body: `{"p":"${PID}","t":"${t}","rating":4}`, ctype: "text/plain" }), o)).status, 400, "JSON only");
  assert.equal((await call(req("/review/api/save", { method: "POST", body: { p: PID, t, rating: 4, text: "x".repeat(9000) } }), o)).status, 400, "body cap");
  assert.equal((await call(req("/review/api/save"), o)).status, 405);
  assert.equal((await call(req("/review/api/nope"), o)).status, 404);
  assert.equal(store.m.size, 0, "nothing stored by any refused call");
});

test("buyer API: a test-mode sale can be reviewed (to try the flow) but its review is never shown", async () => {
  const store = blobs(), saleStore = blobs({ [`sale:${PID}`]: sale("bundle", "test") }), t = reviewToken(PID, ENV);
  const r = await call(req("/review/api/save", { method: "POST", body: { p: PID, t, rating: 5, consent: true } }), { env: ENV, store, saleStore });
  assert.deepEqual([r.status, r.j.shown], [200, false]);
  assert.equal((await listPublic(store, "kits/bundle", ENV)).count, 0);
});

test("buyer API: a per-visitor brake after 20 tries a minute", async () => {
  const o = { env: ENV, store: blobs(), saleStore: blobs(), ip: "203.0.113.9", now: Date.UTC(2026, 11, 22) };
  const codes = [];
  for (let i = 0; i < 21; i++) codes.push((await buyerApi(req(`/review/api/order?p=${PID}&t=${"0".repeat(32)}`), o)).status);
  assert.equal(codes[19], 403);
  assert.equal(codes[20], 429);
});

test("public API: known products only, shown reviews only (low ones too), cached 5 minutes; empty when none", async () => {
  const store = blobs(), o = { env: ENV, store };
  await saveReview(store, "kits/ssc-cgl", PID, { rating: 1, text: "Too basic", name: "", consent: true });
  await saveReview(store, "kits/ssc-cgl", PID2, { rating: 5, text: "private", name: "", consent: false });
  let res = await publicApi(req("/reviews/api/kits/ssc-cgl"), { ...o, ip: ip() });
  let j = await res.json();
  assert.deepEqual([res.status, j.count, j.average, j.reviews[0].rating, j.reviews[0].label], [200, 1, 1, 1, "Verified buyer"]);
  assert.equal(res.headers.get("cache-control"), "public, max-age=300");
  assert.ok(!JSON.stringify(j).includes("pay_") && !JSON.stringify(j).includes("private"));
  j = await (await publicApi(req("/reviews/api/kits/gate-2027-cs"), { ...o, ip: ip() })).json();
  assert.deepEqual([j.count, j.average, j.reviews], [0, null, []]);
  for (const p of ["/reviews/api/kits/nope", "/reviews/api/apps/ssc-cgl", "/reviews/api/kits/..%2F..", "/reviews/api/kits"]) {
    assert.equal((await publicApi(req(p), { ...o, ip: ip() })).status, 404, p);
  }
  assert.equal((await publicApi(req("/reviews/api/kits/ssc-cgl", { method: "POST", body: {} }), { ...o, ip: ip() })).status, 405);
});

// The kit webhook passes the review link to the mailer only when REVIEWS_ASK=on.
const WSECRET = "whsec_test_value_1234", MAIL = "https://script.google.com/macros/s/AKfycbFakeDeploymentId_0123456789abcdef/exec";
const HOOK_ENV = { RAZORPAY_KEY_ID: "rzp_test_ABC123xyz", RAZORPAY_KEY_SECRET: "test_secret_value_never_shown", RAZORPAY_WEBHOOK_SECRET: WSECRET,
  KIT_LINKS: JSON.stringify({ "ssc-cgl": "https://docs.google.com/spreadsheets/d/1FakeSheetId0123456789/copy" }), KIT_MAIL_URL: MAIL, KIT_MAIL_SECRET: "m".repeat(32) };
async function sell(env) {
  resetHook();
  const sent = [], ev = { entity: "event", event: "order.paid", payload: {
    payment: { entity: { id: PID, order_id: "order_Live000001", amount: 19900, currency: "INR", status: "captured" } },
    order: { entity: { id: "order_Live000001", amount: 19900, notes: { kit: "ssc-cgl", email: "o'neil@example.com" } } } } };
  const raw = JSON.stringify(ev), store = blobs();
  const fetchImpl = async (u, o) => { if (u === MAIL) { sent.push(JSON.parse(o.body)); return new Response('{"ok":true,"left":9}'); } return new Response("{}", { status: 404 }); };
  const old = console.log; console.log = () => {};
  try {
    await kitWebhook(new Request(`${SITE}/kits/api/webhook`, { method: "POST", body: raw, headers: { "content-type": "application/json", "x-razorpay-signature": webhookSig(raw, WSECRET) } }), { env, fetchImpl, store });
  } finally { console.log = old; }
  return { sent, rec: JSON.parse(store.m.get(`sale:${PID}`)) };
}

test("REVIEWS_ASK off (default): the kit email carries no review link; the sale record notes the payment mode", async () => {
  for (const env of [HOOK_ENV, { ...HOOK_ENV, ...ENV }, { ...HOOK_ENV, REVIEWS_ASK: "on" }]) {
    const { sent, rec } = await sell(env);
    assert.equal(sent.length, 1);
    assert.ok(!("review" in sent[0]), JSON.stringify(Object.keys(sent[0])));
    assert.equal(rec.mode, "test");
  }
});

test("REVIEWS_ASK=on with REVIEW_SECRET: the kit email gets this buyer's own review link", async () => {
  const { sent } = await sell({ ...HOOK_ENV, ...ENV, REVIEWS_ASK: "on" });
  assert.equal(sent[0].review, `${SITE}/review/?p=${PID}&t=${reviewToken(PID, ENV)}`);
});

// The Apps Script mailer writes the ask itself and uses only a review link for the same payment on our own site.
function mailer() {
  const sent = [];
  const ctx = {
    PropertiesService: { getScriptProperties: () => ({ getProperty: () => "s".repeat(32) }) },
    CacheService: { getScriptCache: () => { const c = new Map(); return { get: (k) => c.get(k) ?? null, put: (k, v) => c.set(k, v) }; } },
    MailApp: { getRemainingDailyQuota: () => 99, sendEmail: (m) => sent.push(m) },
    ContentService: { MimeType: { JSON: "json" }, createTextOutput: (t) => ({ t, setMimeType() { return this; } }) },
  };
  vm.createContext(ctx);
  vm.runInContext(readFileSync(new URL("../../../03-kits/delivery/kit-mailer.gs", import.meta.url), "utf8"), ctx);
  return (o) => { JSON.parse(ctx.doPost({ postData: { contents: JSON.stringify({ secret: "s".repeat(32), to: "a@b.in", kit: "SSC CGL exam kit", pid: PID,
    links: [{ name: "SSC CGL exam kit", url: "https://docs.google.com/spreadsheets/d/1FakeSheetId0123456789/copy" }], ...o }) } }).t); return sent.pop(); };
}

test("mailer: the ask appears only with a valid link for the same payment; no link, another payment or another site = no ask", () => {
  const send = mailer(), link = `${SITE}/review/?p=${PID}&t=${reviewToken(PID, ENV)}`;
  const m = send({ review: link });
  assert.ok(m.body.includes(`Rate the kit: ${link}`) && m.body.includes("Any rating is welcome"), m.body);
  assert.ok(m.htmlBody.includes(`href="${link.replace("&", "&amp;")}"`));
  assert.ok(!/discount|free|gift|reward|win\b/i.test(m.body.split("Payment ID")[1]), "no incentive in the ask");
  for (const bad of [undefined, "", `${SITE}/review/?p=pay_Other000001&t=${"a".repeat(32)}`, `https://evil.example/review/?p=${PID}&t=${"a".repeat(32)}`, `${link}&x=1`]) {
    const n = send({ review: bad });
    assert.ok(!n.body.includes("Rate the kit") && !n.htmlBody.includes("Rate the kit"), String(bad));
  }
});
