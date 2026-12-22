// GET /apps/stand/ : order page for the printed Kalpa QR shop stand (₹399, Hyderabad). Logic and tests: _apps/stand.mjs.
// Input: none read (GET, no body, query ignored). Input cap: a link whose .length > 2000 gets 414 before any work.
// Rate limit: standPage() answers 429 past PAGE_LIMIT page loads a minute per visitor (per function copy).
import { standPage } from "./_apps/stand.mjs";
export default async (req, context) => req.url.length > 2000
  ? new Response("That link is too long.", { status: 414, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" } })
  : standPage({ ip: context.ip });
export const config = { path: ["/apps/stand", "/apps/stand/"], method: "GET" };
