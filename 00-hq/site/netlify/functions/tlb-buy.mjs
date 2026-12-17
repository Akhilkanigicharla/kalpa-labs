// GET /tlb/buy?bill=week|month|lifetime : makes a Dodo checkout session for Tab Lifeboat Pro and sends the buyer there.
// Rate limit: 20 a minute per visitor. Until Akhil sets the DODO_* and TLB_* settings it answers 503 and nothing is sold.
import { checkoutBody, KINDS, limited, okCheckoutUrl, settings } from "./_tlb/core.mjs";
export async function buy(req, { env = process.env, ip, fetchFn = fetch } = {}) {
  const s = settings(env);
  const bill = new URL(req.url).searchParams.get("bill") || "";
  if (!KINDS.includes(bill)) return new Response("Pick weekly, monthly or lifetime.", { status: 400 });
  if (limited(ip, "tlb-buy", 20)) return new Response("Too many tries. Please wait a minute.", { status: 429, headers: { "retry-after": "60" } });
  if (s.missing.length) return new Response("Tab Lifeboat Pro checkout opens soon.", { status: 503 });
  const r = await fetchFn(`${s.api}/checkouts`, { method: "POST", headers: { authorization: `Bearer ${s.apiKey}`, "content-type": "application/json" }, body: JSON.stringify(checkoutBody(s, bill)) }).catch(() => null);
  const j = r?.ok ? await r.json().catch(() => null) : null;
  if (!j || !okCheckoutUrl(j.checkout_url)) return new Response("Checkout isn't reachable right now. Nothing was charged. Please try again in a minute.", { status: 502 });
  return new Response(null, { status: 303, headers: { location: j.checkout_url, "cache-control": "no-store", "referrer-policy": "no-referrer" } });
}
export default async (req, context) => buy(req, { ip: context.ip });
export const config = { path: "/tlb/buy", method: "GET" };
