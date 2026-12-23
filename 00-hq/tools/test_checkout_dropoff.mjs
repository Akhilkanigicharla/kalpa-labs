// Tests for checkout_dropoff.mjs: Razorpay orders become per-item drop-off counts with no buyer data (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { itemOf, isTest, stateOf, summarize, readOrders, main } from "./checkout_dropoff.mjs";

const kit = (status, attempts, extra = {}) => ({ id: "order_ABC123", status, attempts, receipt: "kit-ssc-cgl-mxs5x40j",
  notes: { kit: "ssc-cgl", email: "buyer@gmail.com", age_consent: "yes" }, ...extra });

test("item comes from notes.item, then notes.kit, then the receipt prefix", () => {
  assert.equal(itemOf({ notes: { item: "photo-intl" } }), "photo-intl");
  assert.equal(itemOf(kit("paid", 1)), "ssc-cgl");
  assert.equal(itemOf({ receipt: "stand-mxs5x40j" }), "stand");
  assert.equal(itemOf({}), "unknown");
  assert.equal(itemOf({ notes: { item: "<script>x" } }), "scriptx");
});

test("states: never tried, tried and failed, paid, refunded", () => {
  assert.equal(stateOf(kit("created", 0)), "created");
  assert.equal(stateOf(kit("attempted", 2)), "attempted");
  assert.equal(stateOf(kit("created", 1)), "attempted");
  assert.equal(stateOf(kit("paid", 1)), "paid");
  assert.equal(stateOf(kit("paid", 1, { payments: { items: [{ status: "refunded" }] } })), "refunded");
});

test("test orders (example.com email or a test receipt) are kept apart from buyers", () => {
  assert.equal(isTest(kit("created", 0, { notes: { kit: "ssc-cgl", email: "test@example.com" } })), true);
  assert.equal(isTest({ receipt: "app-test-123" }), true);
  assert.equal(isTest(kit("paid", 1)), false);
});

test("summary counts per item and the share lost before paying", () => {
  const r = summarize([kit("created", 0), kit("attempted", 1), kit("paid", 1), kit("paid", 1),
    kit("created", 0, { notes: { kit: "ssc-cgl", email: "test@example.com" } }), { status: "created", attempts: 0, notes: { item: "qr-stand" } }]);
  assert.deepEqual(r.items["ssc-cgl"], { created: 1, attempted: 1, paid: 2, refunded: 0, tests: 1 });
  assert.equal(r.items["qr-stand"].created, 1);
  assert.equal(r.total.lost_pct, 60); // 3 of 5 real checkouts ended without money
  assert.equal(summarize([]).total.lost_pct, null);
});

test("reads every page read-only with the key in the header, never in the URL", async () => {
  const seen = [];
  const page = (n) => Array.from({ length: n }, () => kit("paid", 1));
  const fake = async (url, opt) => { seen.push({ url, opt }); return { ok: true, json: async () => ({ items: seen.length === 1 ? page(100) : page(3) }) }; };
  const got = await readOrders({ id: "rzp_live_ID", secret: "SECRET", days: 30, now: 1_800_000_000_000, fetchImpl: fake });
  assert.equal(got.length, 103); assert.equal(seen.length, 2);
  assert.ok(seen[1].url.includes("skip=100")); assert.ok(seen[0].url.includes("from=1797408000"));
  for (const s of seen) { assert.ok(!s.url.includes("SECRET") && !s.url.includes("rzp_live")); assert.equal(s.opt.method, undefined); }
});

test("no key: says so and reads nothing; an API error hides the key id", async () => {
  const r = await main([], {});
  assert.equal(r.ok, false); assert.match(r.error, /no RAZORPAY_KEY_ID/);
  const bad = await main([], { RAZORPAY_KEY_ID: "rzp_live_X1", RAZORPAY_KEY_SECRET: "s" }, async () => { throw new Error("boom rzp_live_X1"); });
  assert.equal(bad.ok, false); assert.ok(!bad.error.includes("rzp_live_X1"));
});

test("no buyer email, order ID or payment ID ever reaches the output", async () => {
  const dir = mkdtempSync(join(tmpdir(), "dropoff-"));
  const fx = join(dir, "fx.json");
  writeFileSync(fx, JSON.stringify({ items: [kit("paid", 1, { payments: { items: [{ id: "pay_SECRET1", status: "captured", email: "x@y.co", contact: "+919999999999" }] } }), kit("created", 0)] }));
  const r = await main(["--fixture", fx, "--days", "7"]);
  assert.equal(r.ok, true); assert.equal(r.days, 7);
  const text = JSON.stringify(r);
  for (const bad of ["@", "order_", "pay_", "+91", "gmail"]) assert.ok(!text.includes(bad), bad);
});
