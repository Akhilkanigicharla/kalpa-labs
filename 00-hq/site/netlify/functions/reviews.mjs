// Public verified buyer reviews for one product (22 Dec 2026): GET /reviews/api/<family>/<item>, e.g. /reviews/api/kits/ssc-cgl.
// Only reviews the buyer agreed to show, every rating, with count and average. Logic and tests: _reviews/api.mjs.
// Rate limit: LIST_LIMIT calls a minute per visitor IP; answers are cached 5 minutes. Input cap: the path is the only input, and a
// part whose .length > 40 is answered 404 (okProduct in _reviews/core.mjs).
import { publicApi } from "./_reviews/api.mjs";

async function store() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "reviews", consistency: "strong" }); }
  catch { return null; }
}

export default async (req, context) => publicApi(req, { store: await store(), ip: context.ip });
export const config = { path: "/reviews/api/:family/:item", method: "GET" };
