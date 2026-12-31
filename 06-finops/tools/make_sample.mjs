// Writes 06-finops/app/data/sample.csv: the made-up usage export behind "Try it with sample data" (generic CSV format).
//   node 06-finops/tools/make_sample.mjs
// Deterministic (seeded), so the file only changes when this script does. A made-up SaaS with four AI features,
// 24 customers, some untagged traffic, and one planted runaway day (3 Dec 2026) for the anomaly flag to find.
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const OUT = fileURLToPath(new URL("../app/data/sample.csv", import.meta.url));
let seed = 42;
const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
const pick = (xs) => xs[Math.floor(rnd() * xs.length)];

// feature: provider, model, input per request, output per request, cached share of input, requests a day per customer
const FEATURES = [
  ["support-chat", "openai", "gpt-4o", 2600, 320, 0.15, 14],
  ["ticket-tagging", "openai", "gpt-4o-mini", 700, 40, 0, 60],
  ["doc-summary", "anthropic", "claude-sonnet-4-5", 5200, 650, 0.3, 4],
  ["semantic-search", "google", "gemini-2.5-flash", 1800, 120, 0, 25],
];
const CUSTOMERS = Array.from({ length: 24 }, (_, i) => `cust_${String(i + 1).padStart(3, "0")}`);
// a few big customers carry most traffic (Pareto-like weights)
const WEIGHT = CUSTOMERS.map((_, i) => 1 / (i + 1) ** 0.9);
const START = Date.UTC(2026, 10, 6), DAYS = 45;   // 6 Nov - 20 Dec 2026

const rows = [["date", "provider", "model", "input_tokens", "output_tokens", "cache_read_tokens", "requests", "customer", "feature"]];
for (let d = 0; d < DAYS; d++) {
  const day = new Date(START + d * 86400000).toISOString().slice(0, 10);
  const weekend = [0, 6].includes(new Date(START + d * 86400000).getUTCDay());
  const growth = 1 + d * 0.012;
  // runaway retry loop: one customer's summaries re-sent all day
  if (day === "2026-12-03") rows.push([day, "anthropic", "claude-sonnet-4-5", 900 * 5200, 900 * 650, 0, 900, CUSTOMERS[2], "doc-summary"]);
  for (const [feature, provider, model, inReq, outReq, cached, perDay] of FEATURES) {
    for (let c = 0; c < CUSTOMERS.length; c++) {
      if (rnd() > 0.55 + WEIGHT[c]) continue;
      let req = Math.round(perDay * WEIGHT[c] * 6 * growth * (weekend ? 0.45 : 1) * (0.7 + rnd() * 0.6));
      if (req < 1) continue;
      const inTok = Math.round(req * inReq * (0.85 + rnd() * 0.3));
      const outTok = Math.round(req * outReq * (0.8 + rnd() * 0.4));
      const untagged = rnd() < 0.12;
      rows.push([day, provider, model, inTok, outTok, Math.round(inTok * cached), req, untagged ? "" : CUSTOMERS[c], untagged ? "" : feature]);
    }
  }
}
writeFileSync(OUT, rows.map((r) => r.join(",")).join("\n") + "\n");
console.log(`sample.csv: ${rows.length - 1} rows, ${DAYS} days`);
