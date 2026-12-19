// Tests for sales_ledger.mjs: the store records turn into sales with no buyer data (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { kitSale, appSale, tlbSale, main, TLB_PRICE } from "./sales_ledger.mjs";

test("a kit sale takes its price from the kit catalog; a mismatched payment is no sale", () => {
  const s = kitSale({ kit: "ssc-cgl", sale: true, at: "2026-12-19T01:00:00Z", mail: "sent" });
  assert.equal(s.world, "b3"); assert.equal(s.currency, "INR"); assert.equal(s.state, "paid"); assert.ok(Number.isInteger(s.amount) && s.amount > 0);
  assert.equal(kitSale({ kit: "ssc-cgl", sale: false }), null);
  assert.equal(kitSale(null), null);
});

test("app sales keep amount, currency and refunds; the QR stand counts as micro-apps", () => {
  assert.deepEqual(appSale({ item: "photo-intl", provider: "paypal", amount: 499, currency: "USD", at: "x", state: "paid" }),
    { at: "x", world: "b2", item: "photo-intl", provider: "paypal", amount: 499, currency: "USD", state: "paid" });
  assert.equal(appSale({ item: "qr-stand", amount: 39900, currency: "INR", state: "refunded" }).world, "b8");
  assert.equal(appSale({ item: "qr-stand", amount: 39900, currency: "INR", state: "refunded" }).state, "refunded");
});

test("Tab Lifeboat: paid plans priced by kind, refunded licences marked, unpaid ignored", () => {
  assert.equal(tlbSale({ state: "paid", lic: "x", at: 1766100000000 }, { kind: "month", status: "active" }).amount, TLB_PRICE.month);
  assert.equal(tlbSale({ state: "paid", lic: "x" }, { kind: "lifetime", status: "revoked" }).state, "refunded");
  assert.equal(tlbSale({ state: "failed" }, null), null);
});

test("no buyer email, name or payment ID ever reaches the output", async () => {
  const dir = mkdtempSync(join(tmpdir(), "ledger-"));
  const fx = join(dir, "fx.json");
  writeFileSync(fx, JSON.stringify({
    kits: [{ kit: "ssc-cgl", sale: true, at: "2026-12-19T01:00:00Z", email: "buyer@example.com", pid: "pay_ABCDEF123456" }],
    apps: [{ item: "photo-in", provider: "razorpay", amount: 9900, currency: "INR", at: "2026-12-18T01:00:00Z", state: "paid", email: "a@b.co" }],
    tlb: [[{ state: "paid", lic: "pay_SECRETID123", email: "c@d.co", at: 1766100000000 }, { kind: "week", status: "active", key: "KEY-xyz" }]],
  }));
  const r = await main(["--fixture", fx]);
  assert.equal(r.ok, true); assert.equal(r.sales.length, 3);
  const text = JSON.stringify(r);
  for (const bad of ["@", "pay_", "KEY-", "SECRET"]) assert.ok(!text.includes(bad), bad);
});

test("without the Netlify token it says so and reads nothing", async () => {
  const r = await main([], {});
  assert.equal(r.ok, false); assert.deepEqual(r.sales, []); assert.match(r.errors[0], /not set/);
});

test("with no site id it asks Netlify for it by the site's name, and stops if Netlify does not know it", async () => {
  const seen = [];
  const r = await main([], { NETLIFY_AUTH_TOKEN: "t".repeat(20) }, async (u) => { seen.push(u); return { ok: false, status: 404 }; });
  assert.equal(r.ok, false); assert.match(r.errors[0], /site id not found \(HTTP 404\)/);
  assert.ok(seen[0].endsWith("/sites/kalpa-labs.netlify.app"));
});
