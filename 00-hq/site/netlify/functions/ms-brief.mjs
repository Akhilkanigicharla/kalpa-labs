// POST /map-story/api/brief : saves an unpaid made-for-you video brief and returns its id (see _mapstory/core.mjs).
// Input cap: 4000 characters. Rate limit: 10 a minute per visitor. Bot check: honeypot + minimum fill time.
import { saveBrief, msStore } from "./_mapstory/core.mjs";
export default async (req, context) => saveBrief(req, { ip: context.ip, store: await msStore() });
export const config = { path: "/map-story/api/brief", method: "POST" };
