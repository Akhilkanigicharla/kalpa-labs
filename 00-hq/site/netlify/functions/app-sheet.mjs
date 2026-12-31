// GET /apps/sheet/:group/ : the pay sheet shown in a frame over a paid app. Logic and tests: _apps/sheet.mjs.
// Rate limit: 60 page loads a minute per visitor (per function copy).
import { sheetPage } from "./_apps/sheet.mjs";
export default async (req, context) => sheetPage(String(context.params.group || "").slice(0, 40), { ip: context.ip,
  country: context.geo && context.geo.country ? context.geo.country.code : "", side: new URL(req.url).searchParams.get("from") || "" });
export const config = { path: ["/apps/sheet/:group", "/apps/sheet/:group/"], method: "GET" };
