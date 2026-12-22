// Verified buyer review form API (22 Dec 2026). Logic and tests: _reviews/api.mjs, _reviews/core.mjs, tests/reviews.test.mjs.
//   GET /review/api/order · POST /review/api/save · POST /review/api/delete   (each needs the buyer's signed link: p + t)
// Input cap: buyerApi() refuses a body whose text .length > 8000 (MAX_BODY). Rate limit: FORM_LIMIT tries a minute per visitor IP.
// Off until Akhil sets REVIEW_SECRET in Netlify (answers 503 until then).
import { buyerApi } from "./_reviews/api.mjs";

async function stores() {
  try {
    const { getStore } = await import("@netlify/blobs");
    return { store: getStore({ name: "reviews", consistency: "strong" }), saleStore: getStore({ name: "kit-webhook", consistency: "strong" }) };
  } catch { return {}; }   // no Blobs (local tests): 503
}

export default async (req, context) => buyerApi(req, { ...(await stores()), ip: context.ip });
export const config = { path: ["/review/api/order", "/review/api/save", "/review/api/delete"], method: ["GET", "POST"] };
