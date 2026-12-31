// Ledger Peaks live price table (23 Dec 2026). One normaliser for three callers: the GitHub Action that writes the dated
// app/data/prices.json (tools/price_feed.mjs), the /ledger-peaks/api/prices function (fresh table, 12 h cache) and tests.
// Sources (public, no key):
//   LiteLLM model_prices_and_context_window.json, MIT (outside enterprise/), USD per token
//   OpenRouter GET /api/v1/models, USD per token as strings; fills models LiteLLM lacks and adds "openrouter|<model>" rows
// Output prices are USD per 1M tokens: [input, output, cache read, cache write, batch input, batch output, source index].
// A missing price is null, never 0: a model with no input or output price is left out, so the app shows it "unpriced".
import { canon, base, provider } from "../../app/js/canon.js";

export const SOURCES = [
  { id: "litellm", url: "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json", licence: "MIT" },
  { id: "openrouter", url: "https://openrouter.ai/api/v1/models", licence: "OpenRouter public API" },
];
const MODES = new Set(["chat", "completion", "responses", "embedding", undefined, null]);
const RANK = ["openai", "anthropic", "google", "mistral", "deepseek", "x-ai", "cohere", "azure", "aws", "groq", "together", "fireworks"];
const rank = (p) => { const i = RANK.indexOf(p); return i < 0 ? 99 : i; };
const PER_M = 1e6;
export const MAX_MODELS = 6000;

function perM(v) {
  const n = typeof v === "string" ? Number(v) : v;
  if (typeof n !== "number" || !Number.isFinite(n) || n < 0 || n > 0.01) return null;   // > $10,000 per 1M tokens is junk
  return Number((n * PER_M).toPrecision(6));
}

function row(inp, out, cr, cw, bi, bo, src) {
  return inp === null || out === null ? null : [inp, out, cr, cw, bi, bo, src];
}

// Several LiteLLM rows can give one model name (regions, gov clouds, resellers, dated snapshots). The plainest row wins:
// fewest path parts ("gpt-4o" over "azure/eu/gpt-4o"), then a dateless name, then the model maker over a reseller.
const score = (key, p) => [key.split("/").length, /\d{8}|\d{4}-\d{2}-\d{2}/.test(key) ? 1 : 0, rank(p), key.length];
const better = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i]; return false; };

export function fromLitellm(json) {
  const best = new Map();
  const put = (k, s, r) => { const prev = best.get(k); if (!prev || better(s, prev.s)) best.set(k, { s, r }); };
  if (!json || typeof json !== "object") return {};
  for (const [key, v] of Object.entries(json)) {
    if (key === "sample_spec" || !v || typeof v !== "object" || !MODES.has(v.mode)) continue;
    const r = row(perM(v.input_cost_per_token), perM(v.mode === "embedding" ? (v.output_cost_per_token ?? 0) : v.output_cost_per_token),
      perM(v.cache_read_input_token_cost), perM(v.cache_creation_input_token_cost), perM(v.input_cost_per_token_batches),
      perM(v.output_cost_per_token_batches), 0);
    const c = canon(key), b = base(key), p = provider(v.litellm_provider || key.split("/")[0]), s = score(key, p);
    if (!r || !c) continue;
    for (const k of new Set([c, b])) {
      put(k, s, r);
      if (["azure", "aws", "google", "openrouter"].includes(p)) put(`${p}|${k}`, s, r);   // their own price rows
    }
  }
  return Object.fromEntries([...best].map(([k, { r }]) => [k, r]));
}

export function fromOpenrouter(json) {
  const out = {};
  const list = json && Array.isArray(json.data) ? json.data : [];
  for (const m of list) {
    const p = m && m.pricing, c = canon(m && m.id);
    if (!p || !c) continue;
    const r = row(perM(p.prompt), perM(p.completion), perM(p.input_cache_read), perM(p.input_cache_write), null, null, 1);
    if (r) for (const k of new Set([c, base(m.id)])) out[`openrouter|${k}`] ??= r;
  }
  return out;
}

// litellm / openrouter: parsed JSON or null when that source failed. prev: the last good table, whose rows from a failed
// source are kept (with that source's old fetched_at), so one outage never empties the table.
export function build({ litellm, openrouter, now = new Date(), fx = null, prev = null }) {
  const at = now.toISOString();
  const pSrc = (prev && prev.sources) || [];
  const keep = (i) => Object.fromEntries(Object.entries((prev && prev.m) || {}).filter(([, r]) => r[6] === i));
  const a = litellm ? fromLitellm(litellm) : keep(0);
  const b = openrouter ? fromOpenrouter(openrouter) : keep(1);
  const m = { ...a };
  for (const [k, r] of Object.entries(b)) {
    m[k] = r;
    const c = k.slice("openrouter|".length);
    if (!(c in m)) m[c] = r;   // a model only OpenRouter lists
  }
  const keys = Object.keys(m).sort().slice(0, MAX_MODELS);
  const sources = SOURCES.map((s, i) => ({ ...s, ok: !!(i ? openrouter : litellm),
    fetched_at: (i ? openrouter : litellm) ? at : (pSrc[i] && pSrc[i].fetched_at) || null,
    count: keys.filter((k) => m[k][6] === i).length }));
  if (!sources.some((s) => s.fetched_at)) throw new Error("no price source answered and there is no earlier table");
  const asOf = sources.map((s) => s.fetched_at).filter(Boolean).sort().pop();
  return { v: 1, as_of: asOf, built_at: at, unit: "USD per 1M tokens", cols: ["in", "out", "cache_read", "cache_write", "batch_in", "batch_out", "src"],
    sources, fx, m: Object.fromEntries(keys.map((k) => [k, m[k]])) };
}

// The newest FBIL USD/INR reference rate kept in src/price/data/usd_inr.json (shown with its date, never guessed).
export function fxFrom(json) {
  const r = json && Array.isArray(json.rates) ? json.rates[json.rates.length - 1] : null;
  const n = r && Number(r.inr_per_usd);
  return n > 0 ? { inr_per_usd: n, date: r.date, source: "FBIL reference rate (RBI)" } : null;
}
