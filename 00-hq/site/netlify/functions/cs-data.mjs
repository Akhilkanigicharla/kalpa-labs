// GET /chart-story/api/data : Chart Story live data (World Bank, Our World in Data, a published Google Sheet). See _chartdata/core.mjs.
// Input cap: query string 1,000 characters (414 above); every part is checked against an allow-list pattern there.
// Rate limit: 30 a minute per visitor (429). Upstream fetch: 8 s timeout (AbortSignal.timeout), 2 MB answer cap.
import { dataRequest } from "./_chartdata/core.mjs";
export default async (req, context) => dataRequest(req, { ip: context.ip });
// Netlify itself turns a visitor away after 30 calls a minute, before this function runs, so a flood can't use up the month's free
// credits. The free plan has room for two such rules: this one and the other live-data address.
export const config = { path: "/chart-story/api/data", method: "GET", rateLimit: { windowLimit: 30, windowSize: 60, aggregateBy: ["ip", "domain"] } };
