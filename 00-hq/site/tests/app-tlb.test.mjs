// Tab Lifeboat Pro on Kalpa's own app checkout (24 Dec 2026). Razorpay is faked; no network.
// Run: node --test 00-hq/site/tests/app-tlb.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { payPage, product, restoreUnlock, checkUnlock, unlockSig } from "../netlify/functions/_apps/pay-core.mjs";

const UK = "u".repeat(40);
const env = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: UK };
let n = 0; const ip = () => `10.9.0.${++n}`;
const NOW = Date.UTC(2026, 11, 24);
const rq = (path, body) => new Request(`https://x${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

// Prices Akhil set on 22 Dec 2026 (04-extensions/README.md): $4 / $19 / $36, ₹149 / ₹599 / ₹1,299, €4 / €19 / €36.
const WANT = {
  "tlb-month-in": [14900, "INR", 30, "tab-lifeboat"], "tlb-year-in": [59900, "INR", 365, "tab-lifeboat"], "tlb-lifetime-in": [129900, "INR", 0, "tab-lifeboat-life"],
  "tlb-month-intl": [400, "USD", 30, "tab-lifeboat"], "tlb-year-intl": [1900, "USD", 365, "tab-lifeboat"], "tlb-lifetime-intl": [3600, "USD", 0, "tab-lifeboat-life"],
  "tlb-month-eu": [400, "EUR", 30, "tab-lifeboat"], "tlb-year-eu": [1900, "EUR", 365, "tab-lifeboat"], "tlb-lifetime-eu": [3600, "EUR", 0, "tab-lifeboat-life"],
};

test("catalog: Tab Lifeboat Pro at Akhil's prices, off sale until he says go, one payment each time", () => {
  for (const [id, [amount, currency, days, unlocks]] of Object.entries(WANT)) {
    const p = product(id);
    assert.ok(p, id); assert.equal(p.amount, amount, id); assert.equal(p.currency, currency, id); assert.equal(p.days, days, id);
    assert.equal(p.unlocks, unlocks, id); assert.equal(p.on_sale, false, `${id} stays off sale until a test order works (Akhil, 31 Dec 2026)`);
    assert.equal(p.extension, "kkdmhgljkdoclnifiegbiaklgjmnbfcc", "only the Chrome Web Store build gets the hand-over");
    assert.match(p.off, /isn't on sale yet/); assert.doesNotMatch(p.what, /renew/i);
  }
});

test("pay page: says computer, not phone; hands the unlock to the extension only on Tab Lifeboat pages", async () => {
  const html = await payPage("tlb-year-in", { env, nonce: "N", ip: ip() }).text();
  assert.doesNotMatch(html, /this phone/); assert.match(html, /this computer for 365 days/);
  assert.match(html, /kkdmhgljkdoclnifiegbiaklgjmnbfcc/); assert.match(html, /"app-unlock"/); assert.match(html, /In Firefox, open Tab Lifeboat/);
  const other = await payPage("chatvault-month-in", { env, nonce: "N", ip: ip() }).text();
  assert.doesNotMatch(other, /app-unlock/); assert.match(other, /this phone|this browser/);
});

test("unlocks: a 30-day unlock needs an end date, a lifetime unlock has none; the two can't be swapped", async () => {
  const sign = (u) => ({ ...u, sig: unlockSig(u, UK) });
  const ok = async (u) => (await (await checkUnlock(rq("/apps/api/unlock", { unlock: u }), { env, fetchImpl: async () => new Response("{}", { status: 503 }), ip: ip(), now: NOW })).json()).ok;
  assert.equal(await ok(sign({ item: "tab-lifeboat", pid: "pay_TLB12345", exp: NOW + 30 * 864e5 })), true);
  assert.equal(await ok(sign({ item: "tab-lifeboat-life", pid: "pay_TLB12345", exp: 0 })), true);
  assert.equal(await ok(sign({ item: "tab-lifeboat", pid: "pay_TLB12345", exp: 0 })), false, "a 30-day pass can't become lifetime");
  assert.equal(await ok(sign({ item: "tab-lifeboat-life", pid: "pay_TLB12345", exp: NOW + 864e5 })), false);
});

test("restore: a ₹599 Razorpay payment for tlb-year-in comes back as a 365-day unlock; a QR Pro payment does not", async () => {
  const fake = (item, amount) => async (url) => {
    if (url.includes("/payments/")) return new Response(JSON.stringify({ id: "pay_TLB12345", order_id: "order_T1", amount, currency: "INR", status: "captured", created_at: NOW / 1000 }), { status: 200 });
    if (url.includes("/orders/")) return new Response(JSON.stringify({ id: "order_T1", amount, currency: "INR", notes: { item } }), { status: 200 });
    if (url.includes("/refunds")) return new Response(JSON.stringify({ items: [] }), { status: 200 });
    return new Response("{}", { status: 404 });
  };
  const r = await restoreUnlock(rq("/apps/api/restore", { payment_id: "pay_TLB12345", unlocks: "tab-lifeboat" }), { env, fetchImpl: fake("tlb-year-in", 59900), ip: ip(), now: NOW });
  const j = await r.json();
  assert.equal(r.status, 200, JSON.stringify(j)); assert.equal(j.unlock.item, "tab-lifeboat"); assert.equal(j.unlock.exp, NOW + 365 * 864e5);
  const life = await restoreUnlock(rq("/apps/api/restore", { payment_id: "pay_TLB12345", unlocks: "tab-lifeboat" }), { env, fetchImpl: fake("tlb-lifetime-in", 129900), ip: ip(), now: NOW });
  assert.equal(life.status, 409, "a lifetime payment answers under the lifetime unlock name, which the extension asks next");
  const qr = await restoreUnlock(rq("/apps/api/restore", { payment_id: "pay_TLB12345", unlocks: "tab-lifeboat" }), { env, fetchImpl: fake("qr-pro-month-in", 19900), ip: ip(), now: NOW });
  assert.equal(qr.status, 409);
});
