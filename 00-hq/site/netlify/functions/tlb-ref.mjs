// POST /tlb/api/ref {secret} : refer a friend (2.7). The referrer's extension sends its own invite secret (never tabs,
// never an email); the server makes the invite code from it and turns friends' paid licences older than 14 days into
// Pro days on the referrer's reward key. Only extension pages get CORS; 20 tries a minute per visitor.
import { blobStore, claimRefs, extCors, json, limited, settings } from "./_tlb/core.mjs";
export const MAX_BODY = 1000;
export async function refClaim(req, { env = process.env, store, ip, now = Date.now() } = {}) {
  const s = settings(env);
  const cors = extCors(req.headers.get("origin"), s.extIds);
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (req.method !== "POST") return json({ state: "bad" }, 405, { ...cors, allow: "POST, OPTIONS" });
  if (limited(ip, "tlb-ref", 20, now)) return json({ state: "slow-down" }, 429, { ...cors, "retry-after": "60" });
  if (s.missing.length) return json({ state: "not-set-up" }, 503, cors);
  const text = await req.text(); if (text.length > MAX_BODY) return json({ state: "bad" }, 413, cors);
  let body; try { body = JSON.parse(text); } catch { return json({ state: "bad" }, 400, cors); }
  store ??= await blobStore();
  return json(await claimRefs(s, store, body?.secret, now), 200, cors);
}
export default async (req, context) => refClaim(req, { ip: context.ip });
export const config = { path: "/tlb/api/ref", method: ["POST", "OPTIONS"] };
