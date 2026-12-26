// Page helpers (app/js/view.js): money formats, chart geometry, evidence sentences and the paid pack's filling.
import { test } from "node:test";
import assert from "node:assert/strict";
import { money, pct, num, day, splitKey, chartGeometry, niceMax, evidence, fill, packValues, packMarkdown } from "../../app/js/view.js";
import { pack } from "../../src/pack/content.mjs";

const FX = { inr_per_usd: 90, date: "2026-10-12", source: "FBIL" };

test("money: USD and INR (only with a dated rate), small amounts keep their digits, unknown says unpriced", () => {
  assert.equal(money(12.5), "$12.50");
  assert.equal(money(0.0042), "$0.0042");
  assert.equal(money(12345.6), "$12,346");
  assert.equal(money(10, { currency: "INR", fx: FX }), "₹900.00");
  assert.equal(money(10, { currency: "INR", fx: null }), "$10.00", "no rate: stays in dollars, never a guessed rate");
  assert.equal(money(null), "unpriced");
  assert.equal(money(NaN), "unpriced");
});

test("pct, num, day, splitKey", () => {
  assert.equal(pct(0.1234), "12%");
  assert.equal(pct(0.1234, 1), "12.3%");
  assert.equal(pct(NaN), "–");
  assert.equal(num(1234), "1,234");
  assert.equal(num(25_000), "25k");
  assert.equal(num(2_500_000), "2.5M");
  assert.equal(day("2026-12-03"), "3 Dec 2026");
  assert.equal(day("nope"), "");
  assert.deepEqual(splitKey("openai|gpt-4o"), { provider: "openai", model: "gpt-4o" });
  assert.deepEqual(splitKey("x"), { provider: "", model: "x" });
});

test("chart geometry: points inside the box, nice y max, one-day series centred", () => {
  const s = [{ day: "a", cost: 1 }, { day: "b", cost: 7 }, { day: "c", cost: 3 }];
  const g = chartGeometry(s, { w: 600, h: 200 });
  assert.equal(g.max, 10);
  assert.equal(g.pts.length, 3);
  for (const [x, y] of g.pts) { assert.ok(x >= 0 && x <= 600); assert.ok(y >= 0 && y <= 200); }
  assert.match(g.line, /^M[\d.]+ [\d.]+L/);
  assert.equal(chartGeometry([]), null);
  assert.equal(chartGeometry([{ day: "a", cost: 0 }]).pts.length, 1);
  assert.equal(niceMax(0), 1); assert.equal(niceMax(23), 25); assert.equal(niceMax(0.3), 0.5);
});

const X = {
  summary: { byModel: [{ key: "openai|gpt-4o" }, { key: "anthropic|claude" }], byFeature: [{ key: "chat" }, { key: null }], unattributed: { customer: 0.25, feature: 0.1 },
    anomalies: { flags: [{ day: "2026-12-03" }], note: "" }, span: 45, perReq: 0.01,
    forecast: { month: "2026-12", projected: 200, low: 180, high: 220, lowConfidence: false, days: 45 } },
  providers: ["anthropic", "openai"], period: "6 Nov 2026 to 20 Dec 2026", records: 3050, files: 1, piiTotal: 0, piiTypes: "",
};

test("evidence: every kind gives a sentence from the X-ray; none without data", () => {
  for (const k of ["inventory", "providers", "features", "pii", "anomalies", "monitoring", "logs", "policy", "aiact"]) assert.ok(evidence(k, X).length > 20, k);
  assert.match(evidence("inventory", X), /2 models across 2 providers/);
  assert.match(evidence("you", X), /Needs your input/);
  assert.match(evidence("inventory", null), /Run the X-ray/);
});

test("fill: known values in, unknown visible as [name], never blank", () => {
  assert.equal(fill("Hi {{company}}, owner {{owner}}", { company: "Acme" }), "Hi Acme, owner [owner]");
  assert.equal(fill("<b>{{company}}</b>", { company: "<script>" }), "<b><script></b>", "plain text; the page sets it with textContent");
});

test("packValues + packMarkdown: the whole pack fills from the X-ray and keeps the notice top and bottom", () => {
  const v = packValues(X, { company: "Acme", owner: "CTO", budget: "300" }, { currency: "USD", fx: FX });
  assert.equal(v.model_count, 2);
  assert.equal(v.budget, "$300.00");
  assert.equal(v.unattributed_customer, "25%");
  assert.match(v.forecast_note, /range/);
  const inr = packValues(X, { budget: "27000" }, { currency: "INR", fx: FX });
  assert.equal(inr.budget, "₹27,000", "a budget typed in rupees stays the same rupees");
  const p = pack();
  const md = packMarkdown(p, v, X);
  assert.ok(md.startsWith("# AI audit pack: Acme"));
  assert.equal(md.split(p.notice).length - 1, 2);
  assert.ok(!/\{\{/.test(md), "no placeholder left unfilled");
  for (const c of p.controls) assert.ok(md.includes(c.ref));
  assert.doesNotMatch(md, /\bcompliant\b|\bcertified\b/i);
});
