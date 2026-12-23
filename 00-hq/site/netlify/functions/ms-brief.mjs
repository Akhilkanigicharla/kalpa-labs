// POST /map-story/api/brief : saves an unpaid made-for-you video brief and returns its id (see _mapstory/core.mjs).
// Input cap: readJson() in _mapstory/core.mjs answers 413 when the body's text .length > 4000 (MAX_BODY); fields are type-checked and allow-listed there.
// checkBrief() caps topic 200, facts 1200, places 300. Rate limit: 10 a minute per visitor. Bot check: honeypot + minimum fill time.
import { saveBrief, msStore } from "./_mapstory/core.mjs";
export default async (req, context) => saveBrief(req, { ip: context.ip, store: await msStore() });
export const config = { path: "/map-story/api/brief", method: "POST" };
