// GET /map-story/api/status?p=&k= : where a made-for-you video is (see _mapstory/core.mjs). Rate limit: 60 a minute per visitor.
import { orderStatus, msStore } from "./_mapstory/core.mjs";
export default async (req, context) => orderStatus(req, { ip: context.ip, store: await msStore() });
export const config = { path: "/map-story/api/status", method: "GET" };
