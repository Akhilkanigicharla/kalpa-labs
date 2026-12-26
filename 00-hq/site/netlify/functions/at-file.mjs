// GET /agent-team/api/file?t=<token> : the template zip for a link made by /agent-team/api/link in the last 10 minutes
// (HMAC-signed with the unlock key; see _agentteam/core.mjs). Only the token is read from the request; input cap: a token with
// t.length > 120 is refused with 403 before anything else (a real one is 111 characters). Rate limit: 20 a minute.
import { zipFile, atStore } from "./_agentteam/core.mjs";
export default async (req, context) => zipFile(req, { ip: context.ip, store: await atStore() });
export const config = { path: "/agent-team/api/file", method: ["GET", "HEAD"] };
