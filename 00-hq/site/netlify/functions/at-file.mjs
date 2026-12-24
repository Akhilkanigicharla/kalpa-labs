// GET /agent-team/api/file?t=<token> : the template zip for a link made by /agent-team/api/link in the last 10 minutes
// (HMAC-signed with the unlock key; see _agentteam/core.mjs). Only the token is read from the request. Rate limit: 20 a minute.
import { zipFile, atStore } from "./_agentteam/core.mjs";
export default async (req, context) => zipFile(req, { ip: context.ip, store: await atStore() });
export const config = { path: "/agent-team/api/file", method: ["GET", "HEAD"] };
