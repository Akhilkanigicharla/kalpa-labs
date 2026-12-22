// POST /map-story/api/link : the order status link again after a restore (see _mapstory/core.mjs).
// Input cap: readJson() in _mapstory/core.mjs answers 413 when the body's text .length > 4000 (MAX_BODY); fields are type-checked and allow-listed there.
// The unlock is shape-checked by checkUnlock() in _apps/pay-core.mjs. Rate limit: 20 a minute per visitor.
import { linkAgain, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => linkAgain(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/link", method: "POST" };
