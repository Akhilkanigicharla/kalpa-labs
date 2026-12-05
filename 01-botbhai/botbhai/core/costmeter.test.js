// A287 message cost meter + monthly ROI report. Run: node core/costmeter.test.js
const assert = require("assert");
const C = require("./costmeter.js");
let n = 0; const ok = (name, fn) => { fn(); n++; console.log("✓", name); };

// Meta status webhook shapes (pricing object, docs fetched 6 Dec 2026)
const st = (id, status, pricing, ts = "1795000000") => ({ id, status, timestamp: ts, recipient_id: "919876543210", pricing });

ok("status → charge row keeps only what costs need (no phone number, no text)", () => {
  const r = C.chargeFromStatus(st("wamid.A", "delivered", { billable: true, pricing_model: "PMP", type: "regular", category: "marketing" }), "c1");
  assert.deepStrictEqual(Object.keys(r).sort(), ["at", "billable", "category", "client_id", "type", "wamid"]);
  assert.strictEqual(r.category, "marketing"); assert.strictEqual(r.billable, true); assert.strictEqual(r.client_id, "c1");
  assert.strictEqual(r.at, new Date(1795000000 * 1000).toISOString());
});
ok("only delivered/read statuses with a pricing object count", () => {
  assert.strictEqual(C.chargeFromStatus(st("w", "sent", { billable: true, category: "utility" }), "c1"), null, "sent is not delivered");
  assert.strictEqual(C.chargeFromStatus(st("w", "failed", { billable: true, category: "utility" }), "c1"), null);
  assert.strictEqual(C.chargeFromStatus(st("w", "delivered"), "c1"), null, "no pricing object");
  assert.ok(C.chargeFromStatus(st("w", "read", { billable: false, category: "service", type: "free_customer_service" }), "c1"));
});
ok("hostile webhook values are cleaned, never trusted", () => {
  const r = C.chargeFromStatus(st("x".repeat(500), "delivered", { billable: "yes", category: "<script>", type: 7 }, "nope"), "c1");
  assert.strictEqual(r.category, "other"); assert.strictEqual(r.billable, false, "only literal true is billable");
  assert.ok(r.wamid.length <= 128); assert.strictEqual(r.type, ""); assert.ok(!isNaN(Date.parse(r.at)));
  assert.strictEqual(C.chargeFromStatus(null, "c1"), null); assert.strictEqual(C.chargeFromStatus({ status: "delivered", pricing: {} }, "c1"), null, "no id");
});
ok("rates are Meta's India INR list rates with a source", () => {
  assert.strictEqual(C.RATES.inr.marketing, 0.8631); assert.strictEqual(C.RATES.inr.utility, 0.115);
  assert.strictEqual(C.RATES.inr.authentication, 0.115); assert.strictEqual(C.RATES.inr.service, 0.115);
  assert.ok(/facebook\.com/.test(C.RATES.source)); assert.strictEqual(C.RATES.effective, "2026-10-01");
});

// Fake November for one salon. Hand count:
// marketing billable 40 × 0.8631 = 34.524; utility billable 120 × 0.115 = 13.80; authentication billable 0;
// service: 1,050 delivered, Meta marks first 1,000 free → 50 × 0.115 = 5.75; 30 marketing in a free entry point window = 0.
// Total = 34.524 + 13.80 + 5.75 = 54.074 → ₹54.07
const nov = [];
const add = (k, cat, billable, type = billable ? "regular" : "free_customer_service") => { for (let i = 0; i < k; i++) nov.push({ category: cat, billable, type, at: `2026-11-${String(1 + (nov.length % 28)).padStart(2, "0")}T06:00:00Z` }); };
add(40, "marketing", true); add(30, "marketing", false, "free_entry_point"); add(120, "utility", true); add(1000, "service", false); add(50, "service", true);

ok("monthly cost matches the hand count within 10% (exact here)", () => {
  const c = C.costOf(nov);
  assert.strictEqual(c.total, 54.07);
  assert.strictEqual(c.by.marketing.count, 70); assert.strictEqual(c.by.marketing.paid, 40); assert.strictEqual(c.by.marketing.rupees, 34.52);
  assert.strictEqual(c.by.service.count, 1050); assert.strictEqual(c.by.service.paid, 50); assert.strictEqual(c.by.service.rupees, 5.75);
  assert.strictEqual(c.free, 1030);
  assert.ok(Math.abs(c.total - 54.074) / 54.074 < 0.1);
});
ok("empty, junk and unknown-category rows cost nothing and don't crash", () => {
  assert.strictEqual(C.costOf([]).total, 0); assert.strictEqual(C.costOf(null).total, 0);
  assert.strictEqual(C.costOf([{ category: "other", billable: true }, {}, null]).total, 0);
});
ok("weekly line: last 7 days only, plain words", () => {
  const now = Date.parse("2026-11-29T04:00:00Z");
  const line = C.weeklyCostLine(nov, now);
  assert.ok(line.startsWith("💬 WhatsApp cost, last 7 days: ₹"), line);
  assert.ok(/before GST/.test(line));
  const week = nov.filter((r) => now - Date.parse(r.at) <= 7 * 864e5);
  assert.ok(line.includes("₹" + C.costOf(week).total.toFixed(2)), line);
  assert.strictEqual(C.weeklyCostLine([], now), "💬 WhatsApp cost, last 7 days: ₹0.00 (no paid messages)");
});

// Bookings: 3 haircut (₹250) completed, 2 facial (₹600, by alias) confirmed, 1 bridal "from ₹15,000" completed,
// 1 unknown service, 2 cancelled + 1 no-show + 1 rescheduled (not counted), 1 in October (not counted).
// Revenue = 3×250 + 2×600 + 15,000 = 16,950; booked = 7 (one without a price).
const catalog = [{ name: "Haircut (men)", price: "₹250", aliases: ["cutting"] }, { name: "Facial", price: "₹600", aliases: ["cleanup"] }, { name: "Bridal package", price: "from ₹15,000" }];
const b = (service, status, date = "2026-11-10") => ({ service, status, date_iso: date });
const bookings = [b("Haircut (men)", "completed"), b("cutting", "completed"), b("HAIRCUT (MEN)", "completed"), b("cleanup", "confirmed"), b("Facial", "confirmed"),
  b("Bridal package", "completed"), b("Nail art 💅", "completed"), b("Facial", "cancelled"), b("Facial", "cancelled"), b("Facial", "no_show"), b("Facial", "rescheduled"), b("Facial", "completed", "2026-10-31")];

ok("price parser handles ₹, commas, 'from', junk", () => {
  assert.strictEqual(C.priceOf("₹1,200"), 1200); assert.strictEqual(C.priceOf("from ₹15,000"), 15000);
  assert.strictEqual(C.priceOf("Rs. 99"), 99); assert.strictEqual(C.priceOf("free"), null); assert.strictEqual(C.priceOf(undefined), null);
  assert.strictEqual(C.priceOf("₹".repeat(10000) + "5"), 5);
});
ok("monthly ROI: bookings, revenue estimate, message cost (hand count)", () => {
  const r = C.monthlyRoi({ business: "Glow Studio", month: "2026-11", bookings, charges: nov, catalog });
  assert.strictEqual(r.booked, 7); assert.strictEqual(r.unpriced, 1); assert.strictEqual(r.revenue, 16950);
  assert.strictEqual(r.cost, 54.07); assert.strictEqual(r.roi, Math.round(16950 / 54.07));
  assert.ok(Math.abs(r.revenue - 16950) / 16950 < 0.1);
  assert.ok(r.text.includes("Glow Studio — November 2026"), r.text);
  assert.ok(r.text.includes("₹16,950") && r.text.includes("₹54.07") && r.text.includes("1 booking had no price"), r.text);
});
ok("ROI falls back to avg_ticket for unpriced bookings, and handles zero cost", () => {
  const r = C.monthlyRoi({ business: "X", month: "2026-11", bookings: [b("Nail art", "completed")], charges: [], catalog: [], avgTicket: 400 });
  assert.strictEqual(r.revenue, 400); assert.strictEqual(r.unpriced, 0); assert.strictEqual(r.roi, null);
  assert.ok(!/NaN|Infinity|undefined/.test(r.text), r.text);
  const z = C.monthlyRoi({ business: "Y", month: "2026-11", bookings: [], charges: null, catalog: null });
  assert.strictEqual(z.booked, 0); assert.ok(!/NaN|Infinity|undefined/.test(z.text), z.text);
});
ok("long/emoji business names are kept but capped", () => {
  const r = C.monthlyRoi({ business: "💇‍♀️ " + "Very Long Salon Name ".repeat(20), month: "2026-11", bookings: [], charges: [] });
  assert.ok(r.text.split("\n")[0].length <= 120);
});
ok("previous month in IST", () => {
  assert.strictEqual(C.prevMonthIst(Date.parse("2026-12-01T00:30:00Z")), "2026-11"); // 06:00 IST on 1 Dec
  assert.strictEqual(C.prevMonthIst(Date.parse("2026-11-30T19:00:00Z")), "2026-11"); // 00:30 IST on 1 Dec
  assert.strictEqual(C.prevMonthIst(Date.parse("2027-01-01T03:00:00Z")), "2026-12");
});

console.log(`\n${n} tests passed`);
