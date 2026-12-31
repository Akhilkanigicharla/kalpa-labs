// GET /tab-lifeboat/api/stats?days=7: Tab Lifeboat visit and store-click totals per day, by source and page (no people in
// it, only counts). Read by the daily numbers report (.github/workflows/tl-report.yml). Logic: _tlb/count.mjs.
import { countStore, stats } from "./_tlb/count.mjs";
import { limited } from "./_tlb/core.mjs";

export default async (req, context) => {
  if (limited(context.ip, "tl-stats", 20)) return new Response('{"state":"slow-down"}', { status: 429, headers: { "content-type": "application/json", "retry-after": "60" } });
  let store = null; try { store = await countStore(); } catch { /* answered as not set up */ }
  return stats(req, { store });
};
export const config = { path: "/tab-lifeboat/api/stats", method: "GET" };
