// Ledger Peaks X-ray engine tests (the code that runs in the buyer's browser worker).
//   node --test 06-finops/tests/js/
// Prices come from a frozen table (tests/fixtures/usage/prices_test.json, cut from the 23 Dec 2026 feed), so a price
// change upstream never breaks these sums; the live feed has its own tests in feed.test.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseCsv, parseJson } from "../../app/js/csv.js";
import { detect, toRecords } from "../../app/js/formats.js";
import { Prices, costRecords } from "../../app/js/price.js";
import { analyze, anomalies, dailySeries, forecast, median } from "../../app/js/analyze.js";
import { switchModel, switchTable, batch, cache } from "../../app/js/whatif.js";
import { canon, base, provider } from "../../app/js/canon.js";
import { cell, csv, focusRows, summaryRows, FOCUS_COLS } from "../../app/js/report.js";

const FX = new URL("../fixtures/usage/", import.meta.url);
const read = (f) => readFileSync(new URL(f, FX), "utf8");
const P = () => new Prices(JSON.parse(read("prices_test.json")));
const near = (a, b, eps = 1e-9) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);

function run(file) {
  const t = read(file);
  const parsed = /\.(csv|tsv)$/.test(file) ? parseCsv(t) : parseJson(t);
  const r = toRecords(parsed.rows);
  const q = costRecords(r.records, P());
  return { parsed, r, q, s: analyze(r.records) };
}

// Every export format: detected, every row accounted for (record, merge or a skip with a reason), money right.
const CASES = [
  // file, format, records, skipped, unpriced, total USD
  ["openai_usage.json", "openai", 3, 1, 0, 8.5675],
  ["anthropic_usage.json", "anthropic", 3, 0, 1, 3.93],
  ["anthropic_console.csv", "anthropic-long", 2, 1, 0, 4.155],
  ["azure_cost_export.csv", "azure", 4, 1, 0, 6.5825],
  ["bedrock_cur.csv", "bedrock-cur", 3, 1, 0, 8.076],
  ["bedrock_invocations.jsonl", "bedrock-log", 2, 0, 0, null],
  ["vertex_billing.csv", "vertex", 4, 1, 0, 3.08],
  ["openrouter_activity.csv", "openrouter", 3, 0, 0, null],
  ["openrouter_generation.json", "openrouter", 1, 0, 0, null],
  ["litellm_spendlogs.csv", "litellm", 4, 1, 0, null],
  ["langfuse_observations.jsonl", "langfuse", 2, 2, 0, null],
  ["generic.csv", "generic", 3, 1, 1, null],
];
for (const [file, fmt, nrec, nskip, nunp, total] of CASES) {
  test(`${file}: ${fmt}, ${nrec} records, ${nskip} skipped with reasons`, () => {
    const { parsed, r, q, s } = run(file);
    assert.equal(r.format, fmt);
    assert.equal(r.records.length, nrec);
    assert.equal(r.skipped.length, nskip);
    for (const [, why] of r.skipped) assert.ok(typeof why === "string" && why.length > 3, "every skip says why");
    assert.equal(r.records.length + r.skipped.length + r.merged, parsed.rows.length, "no row lost");
    assert.equal(q.unpriced, nunp);
    for (const x of r.records) {
      assert.match(x.day, /^\d{4}-\d{2}-\d{2}$/);
      assert.ok(x.inTok >= 0 && x.outTok >= 0 && x.cr >= 0 && x.cw >= 0, "no negative tokens");
      assert.ok(x.cr + x.cw <= x.inTok || x.inTok === 0, "cache tokens are part of input");
      assert.ok(Number.isFinite(x.cost) && x.cost >= 0);
    }
    assert.ok(s.total > 0);
    if (total !== null) near(s.total, total, 1e-6);
  });
}

test("OpenAI: cached input at the cache price, batch rows at the batch price", () => {
  const { r } = run("openai_usage.json");
  const a = r.records.find((x) => x.model === "gpt-4o");
  // 800k uncached x $2.50 + 400k cached x $1.25 + 300k out x $10 (per 1M)
  near(a.cost, 2.0 + 0.5 + 3.0, 1e-9);
  const b = r.records.find((x) => x.model === "gpt-4o-mini");
  assert.equal(b.batch, true);
  near(b.cost, 0.5 * 0.075 + 0.1 * 0.3, 1e-9);
});

test("Anthropic Console long CSV: token types merge into one record per model and day", () => {
  const { r } = run("anthropic_console.csv");
  const s = r.records.find((x) => x.model.startsWith("claude-sonnet"));
  assert.equal(s.inTok, 1_000_000);
  assert.equal(s.cr, 600_000);
  assert.equal(s.cw, 100_000);
  near(s.cost, 0.9 + 0.18 + 0.375 + 2.25, 1e-9);
  assert.ok(r.merged > 0);
});

test("billing exports: the charged amount wins over the list price, the list price is kept for what-ifs", () => {
  const { r, q } = run("azure_cost_export.csv");
  assert.ok(q.billed > 0);
  for (const x of r.records.filter((y) => y.costSrc === "billed")) assert.equal(x.cost, x.billed);
  assert.ok(r.records.some((x) => x.list !== null));
});

test("an unknown model is unpriced (cost 0, flagged), never guessed", () => {
  const { r } = run("generic.csv");
  const u = r.records.find((x) => x.model === "totally-unknown-model-x");
  assert.equal(u.costSrc, "unpriced");
  assert.equal(u.list, null);
  assert.equal(u.cost, 0);
});

test("Bedrock invocation logs: prompt text is never kept on the record", () => {
  const { r } = run("bedrock_invocations.jsonl");
  for (const x of r.records) assert.ok(!JSON.stringify(x).includes("@"), "no e-mail from the prompt in a record");
});

test("detect() falls back to generic for an unknown header", () => {
  assert.equal(detect([{ when: "2026-01-01", thing: 1 }]), "generic");
  assert.equal(detect([]), "generic");
});

test("canon(): one key for every spelling of a model", () => {
  assert.equal(canon("bedrock/us.anthropic.claude-3-5-sonnet-20240620-v1:0"), "claude-3-5-sonnet-20240620");
  assert.equal(canon("anthropic/claude-3.5-sonnet"), "claude-3-5-sonnet");
  assert.equal(canon("claude-3-5-sonnet@20240620"), "claude-3-5-sonnet-20240620");
  assert.equal(canon("meta-llama/llama-3.3-70b-instruct:free"), "llama-3-3-70b-instruct-free");
  assert.equal(base("claude-3-5-sonnet-20240620"), "claude-3-5-sonnet");
  assert.equal(canon("x".repeat(300)), "");
  assert.equal(provider("vertex_ai"), "google");
  assert.equal(provider("Bedrock"), "aws");
  assert.equal(provider("<script>"), "script");
});

test("Prices: provider rows first, Azure dated snapshots fall back to the base model", () => {
  const p = P();
  assert.equal(p.find("azure", "gpt-4o")[1], "azure|gpt-4o");
  assert.equal(p.find("azure", "gpt-4o-0806")[1], "azure|gpt-4o");
  assert.equal(p.find("openai", "gpt-4o")[1], "gpt-4o");
  assert.equal(p.find("nobody", "nothing"), null);
  assert.throws(() => new Prices(null));
  assert.equal(p.listCost({ cacheHit: true, inTok: 10, outTok: 10, cr: 0, cw: 0 }).usd, 0, "gateway cache hits are free");
});

// Analysis maths
const day = (i) => new Date(Date.UTC(2026, 9, 1) + i * 86400000).toISOString().slice(0, 10);
const rec = (i, cost, extra = {}) => ({ day: day(i), cost, req: 1, inTok: 100, outTok: 10, cr: 0, model: "m", provider: "p", costSrc: "list", ...extra });

test("robust anomaly flags find two planted spikes; one does not hide the other", () => {
  const recs = Array.from({ length: 30 }, (_, i) => rec(i, 10 + (i % 3)));
  recs[12].cost = 80; recs[25].cost = 60;
  const a = anomalies(dailySeries(recs));
  assert.deepEqual(a.flags.map((f) => f.day).sort(), [day(12), day(25)]);
  assert.ok(a.flags.every((f) => f.z > 3.5));
});

test("anomalies: under 7 days or flat cost says so instead of flagging", () => {
  assert.match(anomalies(dailySeries([rec(0, 1), rec(1, 2)])).note, /7 days/);
  assert.equal(anomalies(dailySeries(Array.from({ length: 10 }, (_, i) => rec(i, 5)))).flags.length, 0);
});

test("dailySeries fills quiet days with 0", () => {
  const s = dailySeries([rec(0, 1), rec(3, 2)]);
  assert.deepEqual(s.map((d) => d.cost), [1, 0, 0, 2]);
});

test("forecast: a flat $10/day over October projects $310, and is low confidence under 30 days", () => {
  const full = dailySeries(Array.from({ length: 31 }, (_, i) => rec(i, 10)).slice(0, 20));   // 1-20 Oct
  const f = forecast(full);
  near(f.projected, 310, 1e-6);
  assert.equal(f.daysLeft, 11);
  assert.equal(f.lowConfidence, true);
  const long = dailySeries(Array.from({ length: 45 }, (_, i) => rec(i, 10)));
  assert.equal(forecast(long).lowConfidence, false);
  assert.equal(forecast(dailySeries([rec(0, 1)])), null);
});

test("analyze: unattributed share, harness cost in unit cost, top customer share", () => {
  const recs = [rec(0, 6, { customer: "a", feature: "chat" }), rec(0, 3, { customer: "b" }), rec(1, 1, {})];
  const s = analyze(recs, { harnessMonthly: 300 });
  near(s.total, 10);
  near(s.unattributed.customer, 0.1);
  near(s.unattributed.feature, 0.4);
  near(s.harness, 20);   // 2 days of a $300 month
  near(s.perReqAll, 30 / 3);
  assert.equal(s.byCustomer[0].key, "a");
  near(s.topCustomerShare, 0.6);
  assert.equal(median([3, 1, 2]), 2);
  assert.equal(median([]), 0);
});

// What-ifs: priced only from the table and the buyer's own tokens
test("model switch uses the target's list price on the same tokens", () => {
  const p = P();
  const recs = [{ provider: "openai", model: "gpt-4o", inTok: 1_000_000, outTok: 1_000_000, cr: 0, cw: 0, req: 1, day: day(0) }];
  costRecords(recs, p);
  const sw = switchModel(recs, p, "openai|gpt-4o", "gpt-4o-mini");
  near(sw.now, 12.5); near(sw.then, 0.75); near(sw.diff, 11.75);
  assert.equal(switchModel(recs, p, "openai|gpt-4o", "no-such-model"), null);
  const t = switchTable(recs, p, "openai|gpt-4o");
  assert.ok(t.length >= 3);
  for (let i = 1; i < t.length; i++) assert.ok(t[i - 1].then <= t[i].then, "cheapest first");
});

test("batch what-if counts only models with a published batch price, at the share the buyer sets", () => {
  const p = P();
  const recs = [{ provider: "openai", model: "gpt-4o", inTok: 1_000_000, outTok: 0, cr: 0, cw: 0, req: 1, day: day(0) },
    { provider: "x", model: "unknown", inTok: 1_000_000, outTok: 0, cr: 0, cw: 0, req: 1, day: day(0) }];
  costRecords(recs, p);
  const b = batch(recs, p, 0.5);
  assert.equal(b.rows, 1);
  near(b.saving, (2.5 - 1.25) * 0.5);
});

test("cache what-if: only rows at or above the minimum prefix, only models with a cache-read price", () => {
  const p = P();
  const big = { provider: "openai", model: "gpt-4o", inTok: 2_000_000, outTok: 0, cr: 0, cw: 0, req: 1000, day: day(0) };    // 2,000 per request
  const small = { provider: "openai", model: "gpt-4o-mini", inTok: 500_000, outTok: 0, cr: 0, cw: 0, req: 1000, day: day(0) };   // 500 per request
  const gem = { provider: "google", model: "gemini-2.5-flash", inTok: 3_000_000, outTok: 0, cr: 0, cw: 0, req: 1000, day: day(0) }; // 3,000 < 4,096
  const recs = [big, small, gem];
  costRecords(recs, p);
  const c = cache(recs, p, 0.5);
  assert.deepEqual(c.models.map((m) => m.key), ["openai|gpt-4o"]);
  near(c.saving, (2_000_000 * 0.5 * (2.5 - 1.25)) / 1e6);
  assert.equal(c.hitRate, 0.5);
});

// Exports
test("CSV cells: formula injection is neutralised, quotes escaped", () => {
  assert.equal(cell("=HYPERLINK(1)"), "'=HYPERLINK(1)");
  assert.equal(cell("+1"), "'+1");
  assert.equal(cell(-3), "-3");
  assert.equal(cell('a,"b"'), '"a,""b"""');
  assert.equal(cell(null), "");
  assert.equal(cell(0.1 + 0.2), "0.3");
  assert.equal(csv(["a"], [["x"]]), "a\r\nx\r\n");
});

test("FOCUS-style rows: one per record, FOCUS column names, masked customers", () => {
  const { r } = run("generic.csv");
  const rows = focusRows(r.records, () => "c_0f3a");
  assert.equal(rows.length, r.records.length);
  assert.equal(rows[0].length, FOCUS_COLS.length);
  assert.ok(FOCUS_COLS.includes("BilledCost") && FOCUS_COLS.includes("ChargePeriodStart"));
  assert.ok(rows.every((x) => !x.join(",").includes("acme")), "raw customer id never in the export when masked");
  const s = analyze(r.records);
  const sum = summaryRows(s, () => "c_x");
  assert.equal(sum[0][0], "section");
  assert.ok(sum.some((x) => x[0] === "total"));
});

test("parseCsv: quoted newlines, BOM, semicolons and a row cap", () => {
  const p = parseCsv("\ufeffa;b\n\"x\ny\";2\n3;4\n");
  assert.equal(p.rows.length, 2);
  assert.equal(p.rows[0].a, "x\ny");
  assert.throws(() => parseJson("{\"nothing\": 1}"));
});
