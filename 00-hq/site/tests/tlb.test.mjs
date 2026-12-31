// Tab Lifeboat Pro licence server (00-hq/site/netlify/functions/tlb-*.mjs): every payment case from
// 00-hq/design/PAYMENTS.md that the server takes part in, played with signed test webhooks in Dodo's documented format
// (Standard Webhooks). Dodo itself is faked: no network, no account. Keys are checked with the extension's own code.
// Run: node --test 00-hq/site/tests/tlb.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHmac, webcrypto } from "node:crypto";
import { DAY, handleEvent, lookup, readKey, redeem, refresh, settings, signKey, verifyWebhook } from "../netlify/functions/_tlb/core.mjs";
import { buy as buyNow } from "../netlify/functions/tlb-buy.mjs"; const buy = (req, o = {}) => buyNow(req, { open: true, ...o }); // Pro on sale; the off-sale switch is tested in closed-offers.test.mjs
import { webhook } from "../netlify/functions/tlb-webhook.mjs";
import { key as keyFn } from "../netlify/functions/tlb-key.mjs";
import { refreshKey } from "../netlify/functions/tlb-refresh.mjs";
import { verifyLicence, publicJwk } from "../../../04-extensions/src/lib/licence.ts";

const kp = await webcrypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
const priv = await webcrypto.subtle.exportKey("jwk", kp.privateKey), pub = await webcrypto.subtle.exportKey("jwk", kp.publicKey);
const SECRET_RAW = Buffer.from("test-only-webhook-secret-0123456789");
const env = { DODO_ENV: "test", DODO_API_KEY: "test_key", DODO_WEBHOOK_SECRET: `whsec_${SECRET_RAW.toString("base64")}`, TLB_LICENCE_PRIVATE_JWK: JSON.stringify(priv), TLB_LICENCE_PUBLIC_KEY: `${pub.x}.${pub.y}`,
  TLB_PRODUCT_YEAR: "pdt_year", TLB_PRODUCT_MONTH: "pdt_month", TLB_PRODUCT_LIFETIME: "pdt_life", TLB_PRODUCT_YEAR_INR: "pdt_year_inr", TLB_PRODUCT_MONTH_INR: "pdt_month_inr", TLB_PRODUCT_LIFETIME_INR: "pdt_life_inr", TLB_PRODUCT_YEAR_EUR: "pdt_year_eur", TLB_PRODUCT_MONTH_EUR: "pdt_month_eur", TLB_PRODUCT_LIFETIME_EUR: "pdt_life_eur" };
const S = settings(env); const PUB = publicJwk(env.TLB_LICENCE_PUBLIC_KEY);
const NOW = Date.UTC(2026, 11, 17, 12);
const memStore = () => { const m = new Map(); return { m, get: async (k) => (m.has(k) ? structuredClone(m.get(k)) : null), set: async (k, v) => void m.set(k, structuredClone(v)) }; };
let hookN = 0;
function signed(ev, { now = NOW, id = `msg_${++hookN}`, secret = SECRET_RAW } = {}) {
  const body = JSON.stringify(ev), ts = String(Math.floor(now / 1000));
  const sig = createHmac("sha256", secret).update(`${id}.${ts}.${body}`).digest("base64");
  return new Request("https://x/tlb/api/webhook", { method: "POST", body, headers: { "webhook-id": id, "webhook-timestamp": ts, "webhook-signature": `v1,${sig}`, "content-type": "application/json" } });
}
const iso = (t) => new Date(t).toISOString();
const sub = (type, over = {}) => ({ type, data: { subscription_id: "sub_TEST01", product_id: "pdt_year", status: "active", next_billing_date: iso(NOW + 7 * DAY), customer: { email: "Buyer@Example.com" }, metadata: { app: "tab-lifeboat", bill: "year" }, ...over } });
const pay = (type, over = {}) => ({ type, data: { payment_id: "pay_TEST01", product_cart: [{ product_id: "pdt_life", quantity: 1 }], customer: { email: "buyer@example.com" }, metadata: { app: "tab-lifeboat", bill: "lifetime" }, ...over } });

test("nothing is sold until every setting is in place", async () => {
  const r = await buy(new Request("https://x/tlb/buy?bill=year"), { env: {}, ip: "1.1.1.1" });
  assert.equal(r.status, 503);
  assert.equal(settings({}).missing.length, 13);   // 4 secrets/keys + 9 products (3 plans × USD, EUR, INR)
  assert.deepEqual(settings(env).missing, []);
  const wrongPair = { ...env, TLB_LICENCE_PUBLIC_KEY: "AAAA.BBBB" };   // a private key that doesn't match the public key in the extension
  assert.match(settings(wrongPair).missing.join(), /not a P-256 key matching/);
  assert.equal((await webhook(signed(pay("payment.succeeded")), { env: wrongPair, store: memStore() })).status, 503);
  assert.equal((await webhook(signed(pay("payment.succeeded")), { env: {}, store: memStore() })).status, 503);
  assert.equal(settings({ DODO_ENV: "live" }).api, "https://live.dodopayments.com");
  assert.equal(settings({}).api, "https://test.dodopayments.com");
});

test("checkout: an over-long link is refused (414) before anything else", async () => {
  const r = await buy(new Request(`https://x/tlb/buy?bill=year&x=${"a".repeat(2100)}`), { env, ip: "1.1.1.9" });
  assert.equal(r.status, 414); assert.match(await r.text(), /too long/);
});

test("checkout: our product, our thank-you page, our metadata; only a Dodo address is followed", async () => {
  const calls = [];
  const fake = (url) => async (u, init) => { calls.push({ u, init }); return new Response(JSON.stringify({ session_id: "cks_1", checkout_url: url }), { status: 200 }); };
  const r = await buy(new Request("https://x/tlb/buy?bill=month&cur=inr"), { env, ip: "2.2.2.2", fetchFn: fake("https://test.checkout.dodopayments.com/session/cks_1") });
  assert.equal(r.status, 303); assert.equal(r.headers.get("location"), "https://test.checkout.dodopayments.com/session/cks_1");
  assert.equal(calls[0].u, "https://test.dodopayments.com/checkouts");
  const b = JSON.parse(calls[0].init.body);
  assert.deepEqual(b, { product_cart: [{ product_id: "pdt_month_inr", quantity: 1 }], return_url: "https://kalpalabs.dpdns.org/tab-lifeboat/thanks/", metadata: { app: "tab-lifeboat", bill: "month", cur: "inr" } });   // ₹149 shown, ₹149 product charged
  assert.equal(calls[0].init.headers.authorization, "Bearer test_key");
  assert.equal((await buy(new Request("https://x/tlb/buy?bill=month"), { env, ip: "2.2.2.3", fetchFn: fake("https://evil.example/pay") })).status, 502);
  const down = await buy(new Request("https://x/tlb/buy?bill=year"), { env, ip: "2.2.2.4", fetchFn: async () => { throw new Error("offline"); } });
  assert.equal(down.status, 502); assert.match(await down.text(), /Nothing was charged/); assert.match(down.headers.get("content-type"), /text\/html/);
  assert.equal((await buy(new Request("https://x/tlb/buy?bill=yearly"), { env, ip: "2.2.2.5" })).status, 400);
});

test("webhook signatures: only Dodo's exact signature, inside 5 minutes, is accepted", async () => {
  const ok = signed(pay("payment.succeeded"));
  assert.equal(await verifyWebhook(env.DODO_WEBHOOK_SECRET, ok.headers, await ok.text(), NOW), true);
  const forged = signed(pay("payment.succeeded"), { secret: Buffer.from("someone-else") });
  assert.equal(await verifyWebhook(env.DODO_WEBHOOK_SECRET, forged.headers, await forged.text(), NOW), false);
  const old = signed(pay("payment.succeeded"), { now: NOW - 6 * 60_000 });
  assert.equal(await verifyWebhook(env.DODO_WEBHOOK_SECRET, old.headers, await old.text(), NOW), false);
  const tampered = signed(pay("payment.succeeded"));
  assert.equal(await verifyWebhook(env.DODO_WEBHOOK_SECRET, tampered.headers, (await tampered.text()).replace("pay_TEST01", "pay_FREE01"), NOW), false);
  const multi = signed(pay("payment.succeeded"));
  const h = new Headers(multi.headers); h.set("webhook-signature", `v1,AAAA ${multi.headers.get("webhook-signature")}`);
  assert.equal(await verifyWebhook(env.DODO_WEBHOOK_SECRET, h, await multi.text(), NOW), true);   // secret rotation: any v1 match
  const r = await webhook(signed(pay("payment.succeeded"), { secret: Buffer.from("someone-else") }), { env, store: memStore(), now: NOW }); assert.equal(r.status, 401);
});

test("case 1 and 2: lifetime paid; the thank-you page gets the key even if the tab closed before the redirect", async () => {
  const st = memStore();
  const r = await webhook(signed(pay("payment.succeeded")), { env, store: st, now: NOW });
  assert.equal(r.status, 200);
  const got = await lookup(st, { paymentId: "pay_TEST01", email: " BUYER@example.com " }, NOW);
  assert.equal(got.state, "ready"); assert.equal(got.kind, "lifetime");
  const v = await verifyLicence(got.key, PUB, NOW + 3650 * DAY);   // the extension's own check
  assert.equal(v.ok, true); assert.deepEqual([v.licence.kind, v.licence.exp, v.licence.id], ["lifetime", null, "pay_TEST01"]);
  assert.equal((await lookup(st, { paymentId: "pay_TEST01", email: "someone@else.com" }, NOW)).state, "waiting");   // says nothing to a stranger
  assert.equal((await lookup(st, { paymentId: "pay_TEST01", email: "" }, NOW)).state, "waiting");
  const http = await keyFn(new Request("https://x/tlb/api/key?payment_id=pay_TEST01&email=buyer%40example.com"), { env, store: st, ip: "3.3.3.3", now: NOW });
  assert.equal((await http.json()).state, "ready");
});

test("the same webhook twice (Dodo retries) is handled once; another Kalpa product is ignored", async () => {
  const st = memStore();
  const req1 = signed(pay("payment.succeeded"), { id: "msg_dup" });
  const req2 = signed(pay("payment.succeeded"), { id: "msg_dup" });
  await webhook(req1, { env, store: st, now: NOW });
  const k1 = (await st.get("lic:pay_TEST01")).key;
  const r2 = await webhook(req2, { env, store: st, now: NOW + 1000 });
  assert.equal((await r2.json()).duplicate, true); assert.equal((await st.get("lic:pay_TEST01")).key, k1);
  const other = await webhook(signed(pay("payment.succeeded", { payment_id: "pay_KIT001", product_cart: [{ product_id: "pdt_kit" }] })), { env, store: st, now: NOW });   // metadata says Tab Lifeboat lifetime, product says otherwise
  assert.equal((await other.json()).ignored, true); assert.equal(await st.get("lic:pay_KIT001"), null);
});

test("case 3 and 4: pending and failed payments unlock nothing and say so", async () => {
  const st = memStore();
  await handleEvent(S, st, pay("payment.processing", { payment_id: "pay_UPI001" }), NOW);
  assert.equal((await lookup(st, { paymentId: "pay_UPI001", email: "buyer@example.com" }, NOW)).state, "processing");
  await handleEvent(S, st, pay("payment.failed", { payment_id: "pay_BAD001" }), NOW);
  assert.equal((await lookup(st, { paymentId: "pay_BAD001", email: "buyer@example.com" }, NOW)).state, "failed");
  assert.equal((await lookup(st, { paymentId: "pay_NONE01", email: "buyer@example.com" }, NOW)).state, "waiting");
  await handleEvent(S, st, pay("payment.succeeded", { payment_id: "pay_UPI001" }), NOW + 60_000);   // the bank confirms later
  assert.equal((await lookup(st, { paymentId: "pay_UPI001", email: "buyer@example.com" }, NOW)).state, "ready");
  await handleEvent(S, st, pay("payment.failed", { payment_id: "pay_UPI001" }), NOW + 120_000);    // a stale failure after success
  assert.equal((await lookup(st, { paymentId: "pay_UPI001", email: "buyer@example.com" }, NOW)).state, "ready");
});

test("case 5 and 6: yearly renewals give a fresh key through refresh; a late Indian debit stays inside the grace days", async () => {
  const st = memStore();
  await handleEvent(S, st, { type: "payment.succeeded", data: { payment_id: "pay_W1", subscription_id: "sub_TEST01", customer: { email: "buyer@example.com" }, metadata: { app: "tab-lifeboat", bill: "year" } } }, NOW);
  assert.equal((await lookup(st, { paymentId: "pay_W1", email: "buyer@example.com" }, NOW)).state, "paid");   // key comes with subscription.active
  await handleEvent(S, st, sub("subscription.active"), NOW);
  const first = await lookup(st, { subscriptionId: "sub_TEST01", email: "buyer@example.com" }, NOW);
  assert.equal(first.state, "ready"); assert.equal(first.exp, NOW + 7 * DAY);
  assert.equal((await lookup(st, { paymentId: "pay_W1", email: "buyer@example.com" }, NOW)).state, "ready");
  // renewal day: Dodo debits an Indian mandate 48-51 h later; the old key still works then (3 grace days)
  assert.equal((await verifyLicence(first.key, PUB, NOW + 7 * DAY + 51 * 36e5)).ok, true);
  await handleEvent(S, st, sub("subscription.renewed", { next_billing_date: iso(NOW + 14 * DAY) }), NOW + 7 * DAY + 51 * 36e5);
  const r = await refresh(S, st, first.key);
  assert.equal(r.state, "newer"); assert.equal(r.exp, NOW + 14 * DAY);
  assert.equal((await verifyLicence(r.key, PUB, NOW + 13 * DAY)).ok, true);
  assert.equal((await refresh(S, st, r.key)).state, "current");
  // out of order: an old "active" arriving after the renewal never moves the end date back
  await handleEvent(S, st, sub("subscription.active"), NOW + 8 * DAY);
  assert.equal((await st.get("lic:sub_TEST01")).exp, NOW + 14 * DAY);
});

test("case 7 and 9: on hold, cancelled and expired give no new key; the current one runs to its end", async () => {
  const st = memStore();
  await handleEvent(S, st, sub("subscription.active"), NOW);
  const k = (await st.get("lic:sub_TEST01")).key;
  for (const [t, status] of [["subscription.on_hold", "on_hold"], ["subscription.cancelled", "cancelled"], ["subscription.expired", "ended"]]) {
    await handleEvent(S, st, sub(t), NOW + DAY);
    assert.equal((await st.get("lic:sub_TEST01")).status, status);
    assert.equal((await refresh(S, st, k)).state, "current");
  }
  assert.equal((await verifyLicence(k, PUB, NOW + 6 * DAY)).ok, true);   // paid days are kept after a cancel
});

test("case 10 and 11: a refund or a lost dispute ends Pro, even a lifetime key", async () => {
  const st = memStore();
  await handleEvent(S, st, pay("payment.succeeded"), NOW);
  const k = (await st.get("lic:pay_TEST01")).key;
  await handleEvent(S, st, { type: "refund.succeeded", data: { payment_id: "pay_TEST01", refund_id: "ref_1" } }, NOW + DAY);
  assert.equal((await refresh(S, st, k)).state, "revoked");
  assert.equal((await lookup(st, { paymentId: "pay_TEST01", email: "buyer@example.com" }, NOW)).state, "refunded");
  await handleEvent(S, st, pay("payment.succeeded"), NOW + 2 * DAY);   // a stray retry can't bring it back
  assert.equal((await st.get("lic:pay_TEST01")).status, "revoked");
  const st2 = memStore();
  await handleEvent(S, st2, { type: "payment.succeeded", data: { payment_id: "pay_W2", subscription_id: "sub_TEST02", metadata: { app: "tab-lifeboat", bill: "month" } } }, NOW);
  await handleEvent(S, st2, sub("subscription.active", { subscription_id: "sub_TEST02", product_id: "pdt_month", next_billing_date: iso(NOW + 30 * DAY) }), NOW);
  const mk = (await st2.get("lic:sub_TEST02")).key;
  await handleEvent(S, st2, { type: "dispute.lost", data: { payment_id: "pay_W2", dispute_id: "dsp_1" } }, NOW + 5 * DAY);
  assert.equal((await refresh(S, st2, mk)).state, "revoked");
});

test("case 12 and 16: an upgrade to lifetime is its own licence; a made-up or edited key gets nothing", async () => {
  const st = memStore();
  await handleEvent(S, st, sub("subscription.active"), NOW);
  await handleEvent(S, st, pay("payment.succeeded", { payment_id: "pay_UPG001" }), NOW + DAY);
  assert.equal((await st.get("lic:pay_UPG001")).kind, "lifetime");
  const fake = await signKey((await webcrypto.subtle.exportKey("jwk", (await webcrypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign"])).privateKey)), { id: "sub_TEST01", kind: "lifetime", now: NOW });
  assert.equal((await refresh(S, st, fake)).state, "bad-key");
  const real = (await st.get("lic:sub_TEST01")).key; const [a, p, s] = real.split(".");
  const edited = `${a}.${Buffer.from(JSON.stringify({ ...JSON.parse(Buffer.from(p, "base64url")), kind: "lifetime", exp: null })).toString("base64url")}.${s}`;
  assert.equal((await refresh(S, st, edited)).state, "bad-key");
  assert.equal(await readKey(S.pubLine, "not a key"), null);
});

test("refresh endpoint: CORS only for extension pages; size cap", async () => {
  const st = memStore(); await handleEvent(S, st, pay("payment.succeeded"), NOW);
  const k = (await st.get("lic:pay_TEST01")).key;
  const mk = (origin, body) => new Request("https://x/tlb/api/refresh", { method: "POST", headers: { origin, "content-type": "application/json" }, body });
  const ok = await refreshKey(mk("chrome-extension://kkdmhgljkdoclnifiegbiaklgjmnbfcc", JSON.stringify({ key: k })), { env, store: st, ip: "4.4.4.4" });
  assert.equal(ok.headers.get("access-control-allow-origin"), "chrome-extension://kkdmhgljkdoclnifiegbiaklgjmnbfcc"); assert.equal((await ok.json()).state, "current");
  const site = await refreshKey(mk("https://evil.example", JSON.stringify({ key: k })), { env, store: st, ip: "4.4.4.5" });
  assert.equal(site.headers.get("access-control-allow-origin"), null);
  assert.equal((await refreshKey(mk("chrome-extension://kkdmhgljkdoclnifiegbiaklgjmnbfcc", "x".repeat(3000)), { env, store: st, ip: "4.4.4.6" })).status, 413);
});

test("case 2 and 17: the licence key Dodo emails can be pasted into Tab Lifeboat and swapped for ours", async () => {
  const st = memStore();
  await handleEvent(S, st, { type: "payment.succeeded", data: { payment_id: "pay_W9", subscription_id: "sub_TEST09", metadata: { app: "tab-lifeboat", bill: "month" } } }, NOW);
  await handleEvent(S, st, { type: "license_key.created", data: { key: "LK-ABCD-1234-EFGH", payment_id: "pay_W9", subscription_id: "sub_TEST09" } }, NOW);
  assert.equal((await redeem(st, "LK-ABCD-1234-EFGH")).state, "waiting");   // subscription.active not here yet
  await handleEvent(S, st, sub("subscription.active", { subscription_id: "sub_TEST09", product_id: "pdt_month", next_billing_date: iso(NOW + 30 * DAY) }), NOW);
  const r = await redeem(st, " LK-ABCD-1234-EFGH ");
  assert.equal(r.state, "ready"); assert.equal((await verifyLicence(r.key, PUB, NOW + 20 * DAY)).licence.kind, "month");
  assert.equal((await redeem(st, "LK-WRONG-0000-0000")).state, "waiting");
  assert.equal((await redeem(st, "<script>")).state, "bad-key");
  const http = await refreshKey(new Request("https://x/tlb/api/refresh", { method: "POST", body: JSON.stringify({ dodoKey: "LK-ABCD-1234-EFGH" }) }), { env, store: st, ip: "5.5.5.5" });
  assert.equal((await http.json()).state, "ready");
  await handleEvent(S, st, { type: "refund.succeeded", data: { payment_id: "pay_W9" } }, NOW + DAY);
  assert.equal((await redeem(st, "LK-ABCD-1234-EFGH")).state, "refunded");
  // lifetime: the key is linked by payment id
  await handleEvent(S, st, pay("payment.succeeded", { payment_id: "pay_L9" }), NOW);
  await handleEvent(S, st, { type: "entitlement_grant.created", data: { license_key: { key: "LK-LIFE-9999-0000" }, payment_id: "pay_L9" } }, NOW);
  assert.equal((await redeem(st, "LK-LIFE-9999-0000")).kind, "lifetime");
});

test("audit 2: a payment whose payload has no email gets it from Dodo; without an email no key is ever handed out", async () => {
  const st = memStore(); const asked = [];
  const fetchFn = async (u, init) => { asked.push([u, init?.method ?? "GET"]); return new Response(JSON.stringify({ customer: { email: "Real@Buyer.in" } }), { status: 200 }); };
  await webhook(signed(pay("payment.succeeded", { payment_id: "pay_NOMAIL", customer: {} })), { env, store: st, now: NOW, fetchFn });
  assert.deepEqual(asked[0], ["https://test.dodopayments.com/payments/pay_NOMAIL", "GET"]);
  assert.equal((await lookup(st, { paymentId: "pay_NOMAIL", email: "real@buyer.in" }, NOW)).state, "ready");
  const st2 = memStore();   // Dodo can't be reached: the record has no email, so the page waits and the buyer pastes the emailed key instead
  await webhook(signed(pay("payment.succeeded", { payment_id: "pay_NOMAIL", customer: {} })), { env, store: st2, now: NOW, fetchFn: async () => { throw new Error("down"); } });
  assert.equal((await lookup(st2, { paymentId: "pay_NOMAIL", email: "" }, NOW)).state, "waiting");
  assert.equal((await lookup(st2, { paymentId: "pay_NOMAIL", email: "anyone@x.com" }, NOW)).state, "waiting");
});

test("audit 6: a refund that arrives before its payment still ends Pro; a subscription refund without a product id too", async () => {
  const st = memStore();
  await handleEvent(S, st, { type: "refund.succeeded", data: { payment_id: "pay_EARLY1" } }, NOW);
  await handleEvent(S, st, pay("payment.succeeded", { payment_id: "pay_EARLY1" }), NOW + 1000);
  assert.equal((await st.get("lic:pay_EARLY1")).status, "revoked");
  await handleEvent(S, st, { type: "payment.succeeded", data: { payment_id: "pay_S5", subscription_id: "sub_S5" } }, NOW);   // no product id, no metadata
  await handleEvent(S, st, sub("subscription.active", { subscription_id: "sub_S5", payment_id: "pay_S5" }), NOW);
  await handleEvent(S, st, { type: "refund.succeeded", data: { payment_id: "pay_S5" } }, NOW + DAY);
  assert.equal((await refresh(S, st, (await st.get("lic:sub_S5")).key)).state, "revoked");
});

test("audit 5 / case 12: buying lifetime stops the same buyer's yearly plan from renewing", async () => {
  const st = memStore(); const calls = [];
  const fetchFn = async (u, init) => { calls.push([u, init?.method, init?.body]); return new Response("{}", { status: 200 }); };
  await webhook(signed(sub("subscription.active")), { env, store: st, now: NOW, fetchFn });
  await webhook(signed(pay("payment.succeeded", { payment_id: "pay_UPG2", customer: { email: "buyer@example.com" } }), { now: NOW + DAY }), { env, store: st, now: NOW + DAY, fetchFn });
  assert.deepEqual(calls.at(-1), ["https://test.dodopayments.com/subscriptions/sub_TEST01", "PATCH", JSON.stringify({ cancel_at_next_billing_date: true })]);
  assert.equal((await st.get("lic:sub_TEST01")).status, "cancelled");
  assert.equal((await st.get("lic:pay_UPG2")).status, "active");
});

test("audit: two copies of one webhook arriving together run once (atomic claim); a failed event can be retried", async () => {
  const base = memStore(); let handled = 0;
  const st = { ...base, claim: async (k, v) => { if (base.m.has(k)) return false; base.m.set(k, v); return true; }, del: async (k) => void base.m.delete(k), set: async (k, v) => { if (k.startsWith("lic:")) handled++; return base.set(k, v); } };
  const a = signed(pay("payment.succeeded"), { id: "msg_twin" }), b = signed(pay("payment.succeeded"), { id: "msg_twin" });
  const [r1, r2] = await Promise.all([webhook(a, { env, store: st, now: NOW }), webhook(b, { env, store: st, now: NOW })]);
  assert.deepEqual([(await r1.json()).duplicate ?? false, (await r2.json()).duplicate ?? false].sort(), [false, true]); assert.equal(handled, 1);
  const bad = signed(sub("subscription.active", { next_billing_date: "not a date", subscription_id: "sub_BADDATE" }), { id: "msg_retry" });
  assert.equal((await webhook(bad, { env, store: st, now: NOW })).status, 500);
  assert.equal(base.m.has("hook:msg_retry"), false);   // released, so Dodo's retry is handled
});

test("audit: the refresh API answers CORS only for our own extension", async () => {
  const st = memStore(); await handleEvent(S, st, pay("payment.succeeded"), NOW);
  const k = (await st.get("lic:pay_TEST01")).key;
  const other = await refreshKey(new Request("https://x/tlb/api/refresh", { method: "POST", headers: { origin: "chrome-extension://abcdefghijklmnopabcdefghijklmnop" }, body: JSON.stringify({ key: k }) }), { env, store: st, ip: "6.6.6.6" });
  assert.equal(other.headers.get("access-control-allow-origin"), null);
});

// ---- 2.7 refer a friend (SHARE-SPEC-2.7.md): code from a secret, ref on checkout, credit once per new paid licence,
// 14-day hold, +30 days each, refunds never pay, 12 a rolling year.
import { checkoutBody, claimRefs, refCode, REF_RE } from "../netlify/functions/_tlb/core.mjs";
import { refClaim } from "../netlify/functions/tlb-ref.mjs";
import { createHash, randomBytes } from "node:crypto";
const SECRET = createHash("sha256").update("tab-lifeboat referral test").digest("base64url");   // 43 base64url chars, made here so no secret-looking text is committed
const CODE = refCode(SECRET);
const bitsRef = (secret) => {   // a second, plain bit-string encoder to check refCode against
  const bits = [...createHash("sha256").update(secret, "utf8").digest()].map((b) => b.toString(2).padStart(8, "0")).join("");
  return Array.from({ length: 8 }, (_, i) => "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"[parseInt(bits.slice(i * 5, i * 5 + 5), 2)]).join("");
};

test("ref 1: the invite code is stable, 8 chars of the spec's alphabet, and matches a plain bit-by-bit encoding", () => {
  assert.equal(SECRET.length, 43);
  assert.equal(refCode(SECRET), CODE); assert.match(CODE, REF_RE); assert.equal(CODE, bitsRef(SECRET));
  for (let i = 0; i < 300; i++) { const s = randomBytes(32).toString("base64url"); const c = refCode(s); assert.match(c, /^[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{8}$/); assert.equal(c, bitsRef(s)); }
  assert.notEqual(refCode(SECRET), refCode(`${SECRET.slice(0, -1)}A`));
});

test("ref 2: checkout carries metadata.ref only for a valid code; /tlb/buy passes it through", async () => {
  assert.equal(checkoutBody(S, "year", "usd", CODE).metadata.ref, CODE);
  for (const bad of ["", "abcdefgh", "ABCDEFG1", "ABCDEFGHI", "ABCDEFGO", "<script>", null, 12345678]) assert.equal("ref" in checkoutBody(S, "year", "usd", bad).metadata, false, String(bad));
  assert.equal("ref" in checkoutBody(S, "year").metadata, false);
  const calls = []; const fetchFn = async (u, init) => { calls.push(JSON.parse(init.body)); return new Response(JSON.stringify({ checkout_url: "https://test.checkout.dodopayments.com/s/1" }), { status: 200 }); };
  await buy(new Request(`https://x/tlb/buy?bill=lifetime&cur=inr&ref=${CODE}`), { env, ip: "7.7.7.1", fetchFn });
  await buy(new Request("https://x/tlb/buy?bill=lifetime&ref=bad%20code"), { env, ip: "7.7.7.2", fetchFn });
  assert.equal(calls[0].metadata.ref, CODE); assert.equal("ref" in calls[1].metadata, false);
});

const refPay = (id, over = {}) => pay("payment.succeeded", { payment_id: id, metadata: { app: "tab-lifeboat", bill: "lifetime", ref: CODE }, ...over });
const refSub = (type, id, over = {}) => sub(type, { subscription_id: id, metadata: { app: "tab-lifeboat", bill: "year", ref: CODE }, ...over });
const credits = async (st) => (await st.get(`ref:${CODE}`))?.credits ?? [];

test("ref 3: a credit is recorded once for a first lifetime and a first subscription, never for a renewal or a repeat", async () => {
  const st = memStore();
  await handleEvent(S, st, refPay("pay_R1"), NOW);
  await handleEvent(S, st, refPay("pay_R1"), NOW + 1000);   // the same event again (a retry with a new webhook-id)
  await handleEvent(S, st, refSub("subscription.active", "sub_R2"), NOW);
  await handleEvent(S, st, refSub("subscription.active", "sub_R2"), NOW + 1000);
  await handleEvent(S, st, refSub("subscription.renewed", "sub_R2", { next_billing_date: iso(NOW + 14 * DAY) }), NOW + 7 * DAY);
  assert.deepEqual((await credits(st)).map((c) => c.lic), ["pay_R1", "sub_R2"]);
  await handleEvent(S, st, refSub("subscription.renewed", "sub_R3"), NOW);   // renewed with no earlier record counts as the first
  await handleEvent(S, st, pay("payment.succeeded", { payment_id: "pay_R4" }), NOW);   // no ref: nothing
  await handleEvent(S, st, pay("payment.succeeded", { payment_id: "pay_R5", metadata: { app: "tab-lifeboat", bill: "lifetime", ref: "NOTACODE" } }), NOW);
  assert.deepEqual((await credits(st)).map((c) => c.lic), ["pay_R1", "sub_R2", "sub_R3"]);
  const st2 = memStore(); await handleEvent(S, st2, { type: "refund.succeeded", data: { payment_id: "pay_R6" } }, NOW);
  await handleEvent(S, st2, refPay("pay_R6"), NOW + 1000);   // refunded before its payment event: no credit at all
  assert.deepEqual(await credits(st2), []);
});

test("ref 4: before 14 days nothing is paid; after 14 days each credit adds 30 days on a key the extension accepts", async () => {
  const st = memStore();
  await handleEvent(S, st, refPay("pay_H1"), NOW);
  assert.deepEqual(await claimRefs(S, st, SECRET, NOW + 13 * DAY), { state: "none", pending: 1 });
  assert.deepEqual(await claimRefs(S, st, SECRET, NOW), { state: "none", pending: 1 });
  const at = NOW + 15 * DAY, r = await claimRefs(S, st, SECRET, at);
  assert.equal(r.state, "ready"); assert.equal(r.added, 1); assert.equal(r.pending, 0); assert.equal(r.exp, at + 30 * DAY);
  const v = await verifyLicence(r.key, PUB, at + 29 * DAY); assert.equal(v.licence.kind, "month"); assert.equal(v.licence.id, `ref-${CODE}`);
  assert.equal((await refresh(S, st, r.key)).state, "current");   // /tlb/api/refresh knows the reward licence
  assert.deepEqual(await claimRefs(S, st, SECRET, at + DAY), { state: "none", pending: 0 });   // a second claim adds nothing
  // a later friend stacks on the remaining days: exp = max(now, old exp) + 30 days
  await handleEvent(S, st, refSub("subscription.active", "sub_H2"), at);
  const r2 = await claimRefs(S, st, SECRET, at + 15 * DAY);
  assert.equal(r2.added, 1); assert.equal(r2.exp, r.exp + 30 * DAY);
  const ref2 = await refresh(S, st, r.key); assert.equal(ref2.state, "newer"); assert.equal(ref2.key, r2.key);   // old key swaps to the new one
});

test("ref 5: a refunded or disputed friend's licence is never credited, even after the hold", async () => {
  const st = memStore();
  await handleEvent(S, st, refPay("pay_X1"), NOW); await handleEvent(S, st, refPay("pay_X2"), NOW);
  await handleEvent(S, st, { type: "refund.succeeded", data: { payment_id: "pay_X1" } }, NOW + 5 * DAY);
  await handleEvent(S, st, { type: "dispute.lost", data: { payment_id: "pay_X2" } }, NOW + 20 * DAY);
  assert.deepEqual(await claimRefs(S, st, SECRET, NOW + 30 * DAY), { state: "none", pending: 0 });
  await handleEvent(S, st, refSub("subscription.active", "sub_X3", { payment_id: "pay_X3" }), NOW);
  await handleEvent(S, st, { type: "refund.succeeded", data: { payment_id: "pay_X3" } }, NOW + 3 * DAY);
  assert.deepEqual(await claimRefs(S, st, SECRET, NOW + 30 * DAY), { state: "none", pending: 0 });
});

test("ref 6: at most 12 credits are claimed in any rolling 365 days; the rest wait", async () => {
  const st = memStore();
  for (let i = 0; i < 15; i++) await handleEvent(S, st, refPay(`pay_C${i}`), NOW);
  const t1 = NOW + 15 * DAY, r = await claimRefs(S, st, SECRET, t1);
  assert.equal(r.added, 12); assert.equal(r.pending, 3); assert.equal(r.exp, t1 + 12 * 30 * DAY);
  assert.deepEqual(await claimRefs(S, st, SECRET, t1 + 300 * DAY), { state: "none", pending: 3 });
  const t2 = t1 + 366 * DAY, r2 = await claimRefs(S, st, SECRET, t2);   // a year on, the window has room again
  assert.equal(r2.added, 3); assert.equal(r2.pending, 0); assert.equal(r2.exp, Math.max(t2, r.exp) + 3 * 30 * DAY);
});

test("ref 7: the ref API checks the secret, answers CORS only for the extension, rate-limits and says when not set up", async () => {
  const st = memStore(); await handleEvent(S, st, refPay("pay_A1"), NOW);
  const EXT = "chrome-extension://kkdmhgljkdoclnifiegbiaklgjmnbfcc";
  const mk = (body, origin = EXT, method = "POST") => new Request("https://x/tlb/api/ref", { method, headers: { origin, "content-type": "application/json" }, ...(method === "POST" ? { body } : {}) });
  for (const bad of ["", "short", `${SECRET}x`, `!${SECRET.slice(1)}`, 42]) assert.deepEqual(await claimRefs(S, st, bad, NOW), { state: "bad" }, String(bad));
  const badHttp = await refClaim(mk(JSON.stringify({ secret: "nope" })), { env, store: st, ip: "8.8.8.1", now: NOW + 15 * DAY });
  assert.equal(badHttp.status, 200); assert.deepEqual(await badHttp.json(), { state: "bad" });
  const ok = await refClaim(mk(JSON.stringify({ secret: SECRET })), { env, store: st, ip: "8.8.8.2", now: NOW + 15 * DAY });
  assert.equal(ok.headers.get("access-control-allow-origin"), EXT); const j = await ok.json(); assert.equal(j.state, "ready"); assert.equal(j.added, 1);
  assert.equal((await refClaim(mk(JSON.stringify({ secret: SECRET }), "https://evil.example"), { env, store: st, ip: "8.8.8.3", now: NOW + 16 * DAY })).headers.get("access-control-allow-origin"), null);
  const pre = await refClaim(mk(null, EXT, "OPTIONS"), { env, store: st, ip: "8.8.8.4" }); assert.equal(pre.status, 204); assert.equal(pre.headers.get("access-control-allow-origin"), EXT);
  assert.equal((await refClaim(mk("x".repeat(2000)), { env, store: st, ip: "8.8.8.5" })).status, 413);
  assert.equal((await refClaim(mk("{not json"), { env, store: st, ip: "8.8.8.6" })).status, 400);
  assert.equal((await refClaim(mk(null, EXT, "GET"), { env, store: st, ip: "8.8.8.7" })).status, 405);
  assert.deepEqual(await (await refClaim(mk(JSON.stringify({ secret: SECRET })), { env: {}, store: st, ip: "8.8.8.8" })).json(), { state: "not-set-up" });
  let last; for (let i = 0; i < 21; i++) last = await refClaim(mk(JSON.stringify({ secret: SECRET })), { env, store: st, ip: "8.8.8.9", now: NOW + 20 * DAY });
  assert.equal(last.status, 429);
});
