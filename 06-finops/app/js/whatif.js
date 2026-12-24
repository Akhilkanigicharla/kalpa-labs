// What-ifs priced only from the live price table and the buyer's own token counts. Each answer says what it assumes.
// - Model switch: the same tokens at another model's list price. Routing research (FrugalGPT, arXiv 2305.05176; RouteLLM,
//   arXiv 2406.18665; both preprints) shows cheaper models can keep quality on SOME requests, so the app says to test on
//   the buyer's own evals and shows the full-switch figure, never a promised saving.
// - Batch: traffic on models with a published batch price, at the share the buyer says can wait up to 24 hours.
// - Prompt cache: models with a published cache-read price, only rows whose average input per request reaches the
//   provider's minimum cacheable prefix (1,024 tokens OpenAI and Anthropic, 4,096 Google: "Don't Break the Cache",
//   arXiv 2601.06007, preprint), at the hit rate the buyer sets. Shown before cache-write charges, with the write price.
export const MIN_PREFIX = { google: 4096 };
export const DEFAULT_PREFIX = 1024;
export const CANDIDATES = ["gpt-5-mini", "gpt-4o-mini", "gpt-4-1-mini", "claude-haiku-4-5", "claude-3-5-haiku", "gemini-2-5-flash",
  "gemini-2-5-flash-lite", "deepseek-chat", "mistral-small-latest"];

const listed = (r) => r.list !== null && r.list !== undefined;

export function switchModel(records, prices, fromKey, toKey) {
  const target = prices.m[toKey];
  if (!target) return null;
  let now = 0, then = 0, rows = 0, skipped = 0;
  for (const r of records) {
    if (`${r.provider || "?"}|${r.model}` !== fromKey) continue;
    if (!listed(r) || r.cacheHit) { skipped++; continue; }
    now += r.list;
    then += prices.listCost(r, target).usd;
    rows++;
  }
  return rows ? { from: fromKey, to: toKey, now, then, diff: now - then, rows, skipped } : null;
}

// For the top model: what the same tokens cost on each candidate the table prices (sorted cheapest first).
export function switchTable(records, prices, fromKey, extra = []) {
  const keys = [...new Set([...extra, ...CANDIDATES])].filter((k) => prices.m[k]);
  return keys.map((k) => switchModel(records, prices, fromKey, k)).filter(Boolean).sort((a, b) => a.then - b.then);
}

export function batch(records, prices, share = 1) {
  let now = 0, then = 0, rows = 0;
  for (const r of records) {
    if (r.batch || r.cacheHit || !listed(r)) continue;
    const hit = prices.find(r.provider, r.model);
    if (!hit || hit[0][4] === null || hit[0][5] === null) continue;
    now += r.list;
    then += prices.listCost({ ...r, batch: true }).usd;
    rows++;
  }
  const s = Math.min(1, Math.max(0, share));
  return { eligibleCost: now, fullSaving: now - then, saving: (now - then) * s, share: s, rows };
}

export function cache(records, prices, hitRate = 0.5) {
  const h = Math.min(0.95, Math.max(0, hitRate));
  const by = new Map();
  for (const r of records) {
    if (r.cacheHit || !listed(r)) continue;
    const hit = prices.find(r.provider, r.model);
    if (!hit) continue;
    const [pin, , pcr, pcw] = hit[0];
    const minIn = MIN_PREFIX[r.provider] || DEFAULT_PREFIX;
    if (pcr === null || pcr >= pin) continue;
    if (r.req > 0 && r.inTok / r.req < minIn) continue;
    const unc = Math.max(0, r.inTok - r.cr - r.cw);
    const k = `${r.provider || "?"}|${r.model}`;
    let g = by.get(k);
    if (!g) by.set(k, (g = { key: k, uncached: 0, cachedNow: 0, input: 0, pin, pcr, pcw, saving: 0 }));
    g.uncached += unc; g.cachedNow += r.cr; g.input += r.inTok;
    g.saving += (unc * h * (pin - pcr)) / 1e6;
  }
  const models = [...by.values()].sort((a, b) => b.saving - a.saving);
  return { hitRate: h, saving: models.reduce((s, g) => s + g.saving, 0), models };
}
