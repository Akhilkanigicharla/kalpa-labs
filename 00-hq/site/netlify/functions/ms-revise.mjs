// POST /map-story/api/revise : one free change after the first video (see _mapstory/core.mjs).
// Input cap: readJson() in _mapstory/core.mjs answers 413 when the body's text .length > 4000 (MAX_BODY); fields are type-checked and allow-listed there.
// p/k must match the payment ID and 32-hex key patterns; the change is capped at 600. Rate limit: 10 a minute per visitor.
import { askChange, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => askChange(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/revise", method: "POST" };
