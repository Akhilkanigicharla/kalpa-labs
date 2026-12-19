// POST /map-story/api/revise : one free change after the first video (see _mapstory/core.mjs).
// Input cap: 4000 characters. Rate limit: 10 a minute per visitor.
import { askChange, msStore } from "./_mapstory/core.mjs";
export default async (req, context) => askChange(req, { ip: context.ip, store: await msStore() });
export const config = { path: "/map-story/api/revise", method: "POST" };
