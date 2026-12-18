// GET /apps/stand/ : order page for the printed Kalpa QR shop stand (₹399, Hyderabad). Logic and tests: _apps/stand.mjs.
// Input: none read (GET, no body, query ignored).
// Rate limit: standPage() answers 429 past PAGE_LIMIT page loads a minute per visitor (per function copy).
import { standPage } from "./_apps/stand.mjs";
export default async (req, context) => standPage({ ip: context.ip });
export const config = { path: ["/apps/stand", "/apps/stand/"], method: "GET" };
