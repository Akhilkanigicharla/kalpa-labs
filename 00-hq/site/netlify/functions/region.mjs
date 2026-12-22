// GET /api/region : {country, region, hold} for the visitor, from Netlify's own geolocation (context.geo.country.code,
// Functions API docs, read 22 Dec 2026). Nothing is stored; the answer is per visitor, so it is never cached.
// Used by /region.js to show rupees in India and dollars elsewhere (netlify/functions/_region/core.mjs has the rules).
import { regionFor, limited, dodoOn } from "./_region/core.mjs";

const HEAD = { "content-type": "application/json; charset=utf-8", "cache-control": "private, no-store", "vary": "*",
  "x-content-type-options": "nosniff" };

export default async (req, context, { env = process.env } = {}) => {
  // 429 past LIMIT a minute per visitor; the page then falls back to the browser's time zone.
  if (limited(context && context.ip)) return new Response(JSON.stringify({ error: "Too many requests" }), { status: 429, headers: HEAD });
  const code = context && context.geo && context.geo.country ? context.geo.country.code : "";
  // EU/EEA/UK visitors are held only until Dodo (seller of record for them) is switched on.
  return new Response(JSON.stringify(regionFor(code, { hold: !dodoOn(env) })), {
    status: 200,
    headers: HEAD });
};
export const config = { path: "/api/region", method: "GET" };
