// Buying is closed on Tab Lifeboat Pro, the Agent Team Template and the Ledger Peaks audit pack until a test order works for
// each (Akhil, 31 Dec 2026: "Yes, close them"). An old link, a cached page or a direct call must not take money, while people
// who already paid can still confirm, restore and use what they bought. node --test 00-hq/site/tests/closed-offers.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHmac } from "node:crypto";
import CATALOG from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { createOrder, createPaypal, createDodo, payPage, verifyPayment, restoreUnlock, checkUnlock, unlockSig, unlockKey } from "../netlify/functions/_apps/pay-core.mjs";
import { buy, onSale } from "../netlify/functions/tlb-buy.mjs";

const CLOSED = Object.keys(CATALOG.items).filter((k) => /^(tlb|agentteam|ledgerpeaks)-/.test(k));
const SECRET = "s".repeat(24);
const env = { RAZORPAY_KEY_ID: "rzp_live_TESTONLY1", RAZORPAY_KEY_SECRET: SECRET, APP_UNLOCK_SECRET: "u".repeat(40),
  PAYPAL_CLIENT_ID: "A".repeat(40), PAYPAL_CLIENT_SECRET: "B".repeat(40), PAYPAL_ENV: "live", DODO_API_KEY: "d".repeat(40), DODO_ENV: "live", APP_DODO_ON: "yes" };
let n = 0; const ip = () => `10.9.${n >> 8}.${n++ & 255}`;
const post = (body) => new Request("https://x/apps/api/any", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
const never = async (url) => { throw new Error("must not reach a payment company: " + url); };

test("all 15 offers are closed, and only these three products", () => {
  assert.equal(CLOSED.length, 15);
  for (const id of CLOSED) assert.equal(CATALOG.items[id].on_sale, false, id);
  const open = Object.keys(CATALOG.items).filter((k) => CATALOG.items[k].on_sale);
  assert.deepEqual(open.sort(), ["chartstory-in", "chartstory-intl", "chartstory-pro-in", "chartstory-pro-intl", "mapstory-in", "mapstory-intl", "mapstory-pass-in",
    "mapstory-pass-intl", "mapstory-pro-in", "mapstory-pro-intl", "mapstory-video-in", "mapstory-video-intl", "storypack-in", "storypack-intl"], "every other Buy button stays as it was");
});

test("no order can start: Razorpay, PayPal and Dodo all refuse before asking the payment company", async () => {
  for (const item of CLOSED) for (const start of [createOrder, createPaypal, createDodo]) {
    const r = await start(post({ item, age: "yes", waive: "yes" }), { env, fetchImpl: never, ip: ip() });
    assert.equal(r.status, 409, `${start.name} ${item}`); assert.match((await r.json()).error, /soon|isn't on sale yet/);
  }
});

test("the old checkout address says it is closed, has no Pay button, and still restores a purchase", async () => {
  for (const id of CLOSED) for (const country of ["IN", "US", "DE"]) {
    const html = await payPage(id, { env, nonce: "N", ip: ip(), country }).text();
    assert.doesNotMatch(html, /id="pay"/, id); assert.doesNotMatch(html, /checkout\.razorpay\.com/, id);
    assert.match(html, /id="off"/, id); assert.match(html, /id="rpid"/, `${id}: restore stays`);
  }
});

test("Tab Lifeboat's second checkout address is closed too, even with every Dodo setting there", async () => {
  assert.equal(onSale(), false);
  for (const bill of ["month", "year", "lifetime"]) for (const cur of ["inr", "usd", "eur"]) {
    const r = await buy(new Request(`https://x/tlb/buy?bill=${bill}&cur=${cur}`), { env, ip: ip(), fetchFn: never });
    assert.equal(r.status, 503); assert.match(await r.text(), /isn't on sale yet/);
  }
});

test("someone who already paid keeps everything: confirm, restore and unlock checks answer as before", async () => {
  for (const id of CLOSED.filter((k) => k.endsWith("-in"))) {
    const p = CATALOG.items[id], pid = "pay_PAID12345", oid = "order_PAID12345", at = Math.floor(Date.now() / 1000) - 60;
    const rzp = async (url) => url.includes("/orders/")
      ? new Response(JSON.stringify({ id: oid, amount: p.amount, currency: p.currency, notes: { item: id } }))
      : new Response(JSON.stringify({ id: pid, order_id: oid, amount: p.amount, currency: p.currency, status: "captured", created_at: at }));
    const sig = createHmac("sha256", SECRET).update(`${oid}|${pid}`).digest("hex");
    const v = await verifyPayment(post({ razorpay_order_id: oid, razorpay_payment_id: pid, razorpay_signature: sig }), { env, fetchImpl: rzp, ip: ip() });
    assert.equal(v.status, 200, `${id} confirm`);
    const r = await restoreUnlock(post({ payment_id: pid, unlocks: p.unlocks }), { env, fetchImpl: rzp, ip: ip() });
    assert.equal(r.status, 200, `${id} restore`);
    const u = { item: p.unlocks, pid, exp: p.days ? (at + p.days * 86400) * 1000 : 0 }; u.sig = unlockSig(u, unlockKey(env));
    assert.equal((await (await checkUnlock(post({ unlock: u }), { env, fetchImpl: rzp, ip: ip() })).json()).ok, true, `${id} unlock`);
  }
});

test("pages: no button opens a closed checkout; the price, the honest line and Restore are there", () => {
  const read = (f) => readFileSync(new URL(f, import.meta.url), "utf8");
  const at = read("../agent-team/index.html"), lp = read("../../../06-finops/app/index.html"), dl = read("../agent-team/download/index.html");
  assert.doesNotMatch(at, /\/apps\/pay\//); assert.equal(at.match(/Buying opens soon/g).length, 2); assert.match(at, /₹299 · \$9/); assert.match(at, /₹499 · \$15/);
  assert.doesNotMatch(lp, /\/apps\/pay\//); assert.match(lp, /Buying opens soon/); assert.match(lp, /id="restore"/);
  assert.match(dl, /Restore \(paid in ₹\)/);
});
