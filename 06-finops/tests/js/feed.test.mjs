// Live price feed (src/feed/normalise.mjs + tools/price_feed.mjs) and the bundled dated table the app reads first.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { execFileSync, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { build, fromLitellm, fromOpenrouter, fxFrom, SOURCES } from "../../src/feed/normalise.mjs";
import { Prices } from "../../app/js/price.js";

const F = (p) => JSON.parse(readFileSync(new URL(`../fixtures/feed/${p}`, import.meta.url), "utf8"));
const TOOL = fileURLToPath(new URL("../../tools/price_feed.mjs", import.meta.url));
const NOW = new Date("2026-12-24T06:00:00Z");

test("LiteLLM rows become USD per 1M; junk, missing and non-token prices are left out", () => {
  const m = fromLitellm(F("litellm_min.json"));
  assert.deepEqual(m["gpt-4o"], [2.5, 10, 1.25, null, 1.25, 5, 0]);
  assert.equal(m["azure|gpt-4o"][0], 2.5, "the plainest Azure row (azure/gpt-4o) wins over azure/eu/");
  assert.deepEqual(m["claude-sonnet-4-5-20250929"].slice(0, 4), [3, 15, 0.3, 3.75]);
  assert.ok(m["claude-sonnet-4-5"], "dateless alias");
  assert.deepEqual(m["text-embedding-3-small"].slice(0, 2), [0.02, 0]);
  assert.equal(m["dall-e-3"], undefined, "image models are not token-priced");
  assert.equal(m["junk-model"], undefined, "over $10,000 per 1M is junk");
  assert.equal(m["no-output-price"], undefined, "no output price: unpriced, never 0");
  assert.deepEqual(fromLitellm(null), {});
});

test("OpenRouter strings parse; bad prices dropped; free models kept at 0", () => {
  const m = fromOpenrouter(F("openrouter_min.json"));
  assert.deepEqual(m["openrouter|claude-3-5-haiku"], [0.8, 4, 0.08, 1, null, null, 1]);
  assert.deepEqual(m["openrouter|llama-3-3-70b-instruct-free"].slice(0, 2), [0, 0]);
  assert.equal(m["openrouter|model"], undefined);
  assert.deepEqual(fromOpenrouter({}), {});
});

test("build(): dated table, both sources, OpenRouter fills models LiteLLM lacks", () => {
  const t = build({ litellm: F("litellm_min.json"), openrouter: F("openrouter_min.json"), now: NOW });
  assert.equal(t.as_of, NOW.toISOString());
  assert.equal(t.unit, "USD per 1M tokens");
  assert.ok(t.m["claude-3-5-haiku"], "OpenRouter-only model gets a plain key");
  assert.equal(t.m["gpt-4o"][6], 0, "the maker's price (LiteLLM) stays the plain key");
  assert.equal(t.m["openrouter|gpt-4o"][6], 1, "OpenRouter's own price is its own row");
  assert.ok(t.sources.every((s) => s.ok));
  assert.ok(new Prices(t).find("openai", "gpt-4o"));
});

test("build(): one source down keeps its rows from the last good table, with the old date", () => {
  const prev = build({ litellm: F("litellm_min.json"), openrouter: F("openrouter_min.json"), now: new Date("2026-12-20T00:00:00Z") });
  const t = build({ litellm: F("litellm_min.json"), openrouter: null, now: NOW, prev });
  assert.equal(t.sources[1].ok, false);
  assert.equal(t.sources[1].fetched_at, "2026-12-20T00:00:00.000Z");
  assert.ok(t.m["openrouter|claude-3-5-haiku"]);
  assert.throws(() => build({ litellm: null, openrouter: null, now: NOW }), /no price source/);
});

test("fxFrom: the newest FBIL rate with its date, or null", () => {
  assert.deepEqual(fxFrom({ rates: [{ date: "2026-10-01", inr_per_usd: 88 }, { date: "2026-10-12", inr_per_usd: 89.5 }] }),
    { inr_per_usd: 89.5, date: "2026-10-12", source: "FBIL reference rate (RBI)" });
  assert.equal(fxFrom({ rates: [] }), null);
  assert.equal(fxFrom(null), null);
});

test("price_feed.mjs writes a table from files; refuses to halve a good table (exit 2)", () => {
  const d = mkdtempSync(join(tmpdir(), "lp-"));
  const out = join(d, "prices.json");
  const lit = fileURLToPath(new URL("../fixtures/feed/litellm_min.json", import.meta.url));
  const orr = fileURLToPath(new URL("../fixtures/feed/openrouter_min.json", import.meta.url));
  execFileSync(process.execPath, [TOOL, "--out", out, "--litellm", lit, "--openrouter", orr]);
  const t = JSON.parse(readFileSync(out, "utf8"));
  assert.ok(Object.keys(t.m).length > 5);
  // A previous table twice as big as what the sources now give: the tool keeps the old file.
  const big = { ...t, m: Object.fromEntries(Array.from({ length: 200 }, (_, i) => [`m${i}`, [1, 1, null, null, null, null, 0]])) };
  writeFileSync(out, JSON.stringify(big));
  const empty = join(d, "empty.json"); writeFileSync(empty, "{}");
  const r = spawnSync(process.execPath, [TOOL, "--out", out, "--litellm", lit, "--openrouter", empty]);
  assert.equal(r.status, 2);
  assert.equal(Object.keys(JSON.parse(readFileSync(out, "utf8")).m).length, 200);
});

test("the bundled app/data/prices.json is a valid, dated table with the main models", () => {
  const t = JSON.parse(readFileSync(new URL("../../app/data/prices.json", import.meta.url), "utf8"));
  assert.equal(t.v, 1);
  assert.ok(Date.parse(t.as_of) > Date.parse("2026-12-01"));
  assert.ok(Object.keys(t.m).length > 1000);
  for (const k of ["gpt-4o", "gpt-4o-mini", "claude-sonnet-4-5", "gemini-2-5-flash"]) assert.ok(t.m[k], k);
  for (const r of Object.values(t.m)) {
    assert.equal(r.length, 7);
    assert.ok(r[0] >= 0 && r[1] >= 0);
  }
  assert.ok(t.sources.find((s) => s.id === "litellm").licence === "MIT");
  assert.equal(SOURCES.length, 2);
  assert.ok(readFileSync(new URL("../../app/data/prices.json", import.meta.url)).length < 400_000, "small enough for a phone");
});

test("price_feed.mjs --if-changed keeps a fresh file whose prices did not move", () => {
  const d = mkdtempSync(join(tmpdir(), "lp-"));
  const out = join(d, "prices.json");
  const lit = fileURLToPath(new URL("../fixtures/feed/litellm_min.json", import.meta.url));
  const orr = fileURLToPath(new URL("../fixtures/feed/openrouter_min.json", import.meta.url));
  execFileSync(process.execPath, [TOOL, "--out", out, "--litellm", lit, "--openrouter", orr]);
  const first = readFileSync(out, "utf8");
  const msg = execFileSync(process.execPath, [TOOL, "--out", out, "--litellm", lit, "--openrouter", orr, "--if-changed"]).toString();
  assert.match(msg, /kept/);
  assert.equal(readFileSync(out, "utf8"), first);
});
