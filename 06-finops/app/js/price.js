// List-price cost of a usage record from the live price table (src/feed/normalise.mjs makes it; prices are USD per 1M).
// Rules (kept from the Python engine, src/price/engine.py):
// - Unknown models are never priced at 0: they are "unpriced" and listed with their tokens.
// - Gateway cache hits cost nothing at the provider.
// - Batch rows use the published batch prices when the table has them.
// - Cache reads use the cache-read price when published, else the input price (never a guessed discount).
// A billing export's own amount ("billed") is the cost shown when present; the list price is kept for what-ifs.
import { canon, base, provider as prov } from "./canon.js";

export class Prices {
  constructor(table) {
    if (!table || typeof table !== "object" || !table.m) throw new Error("price table missing");
    this.t = table;
    this.m = table.m;
    this.cache = new Map();
  }
  get asOf() { return this.t.as_of; }
  get fx() { return this.t.fx; }

  // [row, matchedKey] or null. Provider-specific rows first (Azure and Bedrock prices can differ from the maker's).
  find(provider, model) {
    const key = `${provider}|${model}`;
    if (this.cache.has(key)) return this.cache.get(key);
    const p = prov(provider), c = canon(model), b = base(model);
    const names = [c, b];
    if (/-\d{3,4}$/.test(b)) names.push(b.replace(/-\d{3,4}$/, ""));   // Azure "gpt-4o-0806" style snapshots
    const tries = [...names.map((n) => `${p}|${n}`), ...names];
    let hit = null;
    for (const k of tries) if (k && this.m[k]) { hit = [this.m[k], k]; break; }
    this.cache.set(key, hit);
    return hit;
  }

  // {usd, key} with usd null when the model is unknown. r: a usage record (formats-api.js rec()).
  listCost(r, override = null) {
    if (r.cacheHit) return { usd: 0, key: "cache hit" };
    const hit = override ? [override, "what-if"] : this.find(r.provider, r.model);
    if (!hit) return { usd: null, key: null };
    const [p] = hit;
    const [pin, pout, pcr, pcw, bin, bout] = p;
    const unc = Math.max(0, r.inTok - r.cr - r.cw);
    const useBatch = r.batch && bin !== null && bout !== null;
    const inP = useBatch ? bin : pin, outP = useBatch ? bout : pout;
    const usd = (unc * inP + r.cr * (pcr ?? inP) + r.cw * (pcw ?? inP) + r.outTok * outP) / 1e6;
    return { usd, key: hit[1] };
  }
}

// Cost of each record: billed (from a billing export, in USD) or list price, else unpriced.
export function costRecords(records, prices) {
  let billed = 0, list = 0, unpriced = 0, otherCur = 0;
  for (const r of records) {
    const l = prices.listCost(r);
    r.list = l.usd;
    r.priceKey = l.key;
    if (r.billed !== null && r.billed !== undefined && String(r.billedCur || "USD").toUpperCase() === "USD") {
      r.cost = r.billed; r.costSrc = "billed"; billed++;
    } else if (l.usd !== null) {
      r.cost = l.usd; r.costSrc = "list"; list++;
      if (r.billed !== null && r.billed !== undefined) otherCur++;
    } else { r.cost = 0; r.costSrc = "unpriced"; unpriced++; }
  }
  return { billed, list, unpriced, otherCur };
}
