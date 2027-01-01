// GET /map-story/api/status?p=&k= : where a made-for-you video is (see _mapstory/core.mjs). Rate limit: 60 a minute per visitor.
import { orderStatus, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
// Input cap: a link whose .length > 2000 gets 414 before anything is read.
export default async (req, context) => req.url.length > 2000
  ? new Response(JSON.stringify({ error: "That link is too long." }), { status: 414, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } })
  : orderStatus(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/status", method: "GET" };
