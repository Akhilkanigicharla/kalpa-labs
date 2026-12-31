// POST /chart-story/api/skill : the Chart Story skill zip for a paid, unrefunded Chart Story Pro unlock (see _chartdata/skill.mjs).
// Input cap: readJson() answers 413 over 4,000 characters. Rate limit: 20 a minute per visitor.
import { skillZip } from "./_chartdata/skill.mjs";
import { msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => skillZip(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/chart-story/api/skill", method: "POST" };
