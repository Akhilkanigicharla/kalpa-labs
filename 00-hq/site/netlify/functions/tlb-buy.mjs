// GET /tlb/buy?bill=month|year|lifetime[&cur=usd|eur|inr][&ref=CODE] : makes a Dodo checkout session for Tab Lifeboat Pro and sends the buyer there.
// Input cap: a link whose .length > 2000 gets 414; bill and cur are allow-listed (KINDS, CURS); ref is kept only if it matches REF_RE. Rate limit: 20 a minute per visitor. Until Akhil sets the DODO_* and TLB_* settings, or while Tab Lifeboat Pro is off sale in _apps/catalog.json, it answers 503 and nothing is sold.
import CATALOG from "./_apps/catalog.json" with { type: "json" };
import { checkoutBody, CURS, KINDS, limited, logLine, okCheckoutUrl, settings } from "./_tlb/core.mjs";
export const onSale = () => CATALOG.items["tlb-month-in"].on_sale === true; // the one switch for every Tab Lifeboat Pro checkout
export async function buy(req, { env = process.env, ip, fetchFn = fetch, open = onSale() } = {}) {
  if (req.url.length > 2000) return page("That link is too long", "Open Tab Lifeboat, go to Pro and choose your plan again.", 414);
  const s = settings(env);
  const q = new URL(req.url).searchParams; const bill = q.get("bill") || "";
  const cur = CURS.includes(q.get("cur") || "") ? q.get("cur") : "usd";   // the currency the extension showed; its own product, its own price
  if (!KINDS.includes(bill)) return page("Pick a plan", "Open Tab Lifeboat, go to Pro and choose monthly, yearly or lifetime.", 400);
  if (limited(ip, "tlb-buy", 20)) return page("Too many tries", "Please wait a minute, then try again from Tab Lifeboat.", 429);
  if (!open || s.missing.length) return page("Checkout opens soon", "Tab Lifeboat Pro isn't on sale yet. Your trial and everything you saved keep working.", 503);
  const r = await fetchFn(`${s.api}/checkouts`, { method: "POST", headers: { authorization: `Bearer ${s.apiKey}`, "content-type": "application/json" }, body: JSON.stringify(checkoutBody(s, bill, cur, q.get("ref") || "")), signal: AbortSignal.timeout(8000) }).catch(() => null);
  const j = r?.ok ? await r.json().catch(() => null) : null;
  if (!j || !okCheckoutUrl(j.checkout_url)) { logLine("buy", { bill, cur, result: "dodo-error", status: r?.status ?? 0 }); return page("Checkout isn't reachable right now", "Nothing was charged. Please try again in a minute from Tab Lifeboat, under Pro.", 502); }
  return new Response(null, { status: 303, headers: { location: j.checkout_url, "cache-control": "no-store", "referrer-policy": "no-referrer" } });
}
// Function answers don't get netlify.toml's [[headers]], so the page carries the site's own security headers (scorecard 22 Dec 2026).
const PAGE_HEADERS = { "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "x-frame-options": "DENY", "cross-origin-opener-policy": "same-origin",
  "strict-transport-security": "max-age=31536000; includeSubDomains", "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=()", "x-robots-tag": "noindex" };
/** A plain, readable page (not bare text) for every answer that isn't a redirect, with a way back. */
const esc = (t) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
function page(title, line, status) {
  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>${esc(title)} · Tab Lifeboat</title><style>body{margin:0;min-height:100vh;min-height:100svh;display:grid;place-items:center;padding:24px;font:16px/1.5 system-ui,sans-serif;background:#F6F1E7;color:#2A2024}@media (prefers-color-scheme:dark) and (max-width:0px){body{background:#1A1417;color:#F3EBE4}}main{max-width:480px}h1{font-size:24px;margin:0 0 8px}p{margin:0 0 16px}</style></head><body><main><h1>${esc(title)}</h1><p>${esc(line)}</p><p>Questions: hustlerlobo29@gmail.com</p></main></body></html>`;
  return new Response(html, { status, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", ...PAGE_HEADERS, ...(status === 429 ? { "retry-after": "60" } : {}) } });
}
export default async (req, context) => buy(req, { ip: context.ip });
export const config = { path: "/tlb/buy", method: "GET" };
