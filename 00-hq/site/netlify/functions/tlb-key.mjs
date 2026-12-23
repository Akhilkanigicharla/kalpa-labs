// GET /tlb/api/key?payment_id=…|subscription_id=…&email=… : the thank-you page asks for the buyer's licence key with
// what Dodo put on the return_url. The email must match the purchase. Input cap: a link whose .length > 2000 gets 414.
// 30 a minute per visitor.
import { blobStore, json, limited, lookup, settings } from "./_tlb/core.mjs";
export async function key(req, { env = process.env, store, ip, now = Date.now() } = {}) {
  if (limited(ip, "tlb-key", 30)) return json({ state: "slow-down" }, 429, { "retry-after": "60" });
  if (settings(env).missing.length) return json({ state: "not-set-up" }, 503);
  if (req.url.length > 2000) return json({ state: "bad-request" }, 414);
  const q = new URL(req.url).searchParams;
  store ??= await blobStore();
  return json(await lookup(store, { paymentId: q.get("payment_id") || "", subscriptionId: q.get("subscription_id") || "", email: q.get("email") || "" }, now));
}
export default async (req, context) => key(req, { ip: context.ip });
export const config = { path: "/tlb/api/key", method: "GET" };
