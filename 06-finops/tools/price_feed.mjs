// Writes 06-finops/app/data/prices.json from the live public price sources (run by .github/workflows/lp-prices.yml).
//   node 06-finops/tools/price_feed.mjs [--out FILE] [--litellm FILE] [--openrouter FILE] [--if-changed]   (files: offline runs and tests)
// --if-changed: keep the old file when no price moved and it is under 7 days old (the daily Action then commits nothing).
// Exit 0 with the table written, 1 when no source answered and no earlier table exists. Never writes a smaller-than-half
// table over a good one (a broken source would otherwise wipe most prices): exit 2 and keep the old file.
import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { build, fxFrom, SOURCES } from "../src/feed/normalise.mjs";

const HERE = fileURLToPath(new URL("..", import.meta.url));
const MAX_BYTES = 30 * 1024 * 1024;
const arg = (k) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };

async function getJson(url, ms = 20000) {
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(ms), headers: { accept: "application/json", "user-agent": "ledger-peaks-price-feed" } });
    if (!r.ok) return null;
    const t = await r.text();
    return t.length > MAX_BYTES ? null : JSON.parse(t);
  } catch { return null; }
}
const fromFile = async (f) => { try { return JSON.parse(await readFile(f, "utf8")); } catch { return null; } };

const out = arg("--out") || `${HERE}app/data/prices.json`;
const prev = await fromFile(out);
const [litellm, openrouter] = await Promise.all([
  arg("--litellm") ? fromFile(arg("--litellm")) : getJson(SOURCES[0].url),
  arg("--openrouter") ? fromFile(arg("--openrouter")) : getJson(SOURCES[1].url),
]);
const fx = fxFrom(await fromFile(`${HERE}src/price/data/usd_inr.json`));
let table;
try { table = build({ litellm, openrouter, fx, prev }); } catch (e) { console.error(String(e.message)); process.exit(1); }
const n = Object.keys(table.m).length, before = prev && prev.m ? Object.keys(prev.m).length : 0;
if (before && n < before / 2) { console.error(`refused: ${n} models now vs ${before} before`); process.exit(2); }
if (process.argv.includes("--if-changed") && prev && JSON.stringify(prev.m) === JSON.stringify(table.m)
  && Date.now() - Date.parse(prev.as_of) < 7 * 86400_000) {
  console.log(`prices.json: no price changed since ${prev.as_of}; kept`);
  process.exit(0);
}
await writeFile(out, JSON.stringify(table) + "\n");
console.log(`prices.json: ${n} models, as of ${table.as_of}; ${table.sources.map((s) => `${s.id} ${s.ok ? "ok" : "kept"} ${s.count}`).join(", ")}`);
