// POST /tab-lifeboat/api/hit: counts one Tab Lifeboat page view or Chrome Web Store button click (logic: _tlb/count.mjs).
// 30 hits a minute per visitor, kept in this function's memory only (the IP is never stored).
import { countStore, hit } from "./_tlb/count.mjs";
import { limited } from "./_tlb/core.mjs";

export default async (req, context) => {
  let store = null; try { store = await countStore(); } catch { /* counting is best effort */ }
  return hit(req, { store, ip: context.ip, limited: (ip) => limited(ip, "tl-hit", 30) });
};
export const config = { path: "/tab-lifeboat/api/hit", method: "POST" };
