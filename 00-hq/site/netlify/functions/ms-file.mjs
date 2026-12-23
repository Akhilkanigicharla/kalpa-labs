// POST /map-story/api/file : the Map Story or Chart Story skill zip for a paid, unrefunded unlock (see _mapstory/core.mjs).
// Input cap: readJson() in _mapstory/core.mjs answers 413 when the body's text .length > 4000 (MAX_BODY); fields are type-checked and allow-listed there; skill must be "map" or "chart".
// The unlock is shape-checked (item, pid, exp, 64-hex sig) by checkUnlock() in _apps/pay-core.mjs. Rate limit: 20 a minute per visitor.
import { skillFile, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => skillFile(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/file", method: "POST" };
