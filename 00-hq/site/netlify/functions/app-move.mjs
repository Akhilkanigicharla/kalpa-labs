// POST /apps/api/move-link, move-open and move-mail : a paid app on another device with one tap. Logic and tests: _apps/move.mjs, _apps/mail-link.mjs.
// Input cap: readJson() refuses a body over 2,000 characters. Rate limit: 10 a minute per visitor (per function copy).
import { moveLink, moveOpen } from "./_apps/move.mjs";
import { moveMail } from "./_apps/mail-link.mjs";
import { appStore } from "./_apps/sales.mjs";
const PARTS = { "move-link": moveLink, "move-open": moveOpen, "move-mail": moveMail };
export default async (req, context) => PARTS[new URL(req.url).pathname.split("/")[3]](req, { ip: context.ip, store: await appStore() });
export const config = { path: ["/apps/api/move-link", "/apps/api/move-open", "/apps/api/move-mail"], method: "POST" };
