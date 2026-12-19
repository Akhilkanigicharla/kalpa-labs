// POST /map-story/api/file : the Map Story skill zip for a paid, unrefunded unlock (see _mapstory/core.mjs).
// Input cap: readJson() in _mapstory/core.mjs refuses a body over 4000 characters. Rate limit: 20 a minute per visitor.
import { skillFile, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => skillFile(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/file", method: "POST" };
