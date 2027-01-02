// GET /apps/sheet/:group/ : the pay sheet, shown in a frame over the app (site script /pay/sheet.js), so a buyer never leaves
// what they are making. One price, one button. India pays with Razorpay's own window, other countries with PayPal's own buttons;
// both are allowed only in this frame, by this page's own Content-Security-Policy, so the app's page keeps its strict one.
// Buyers abroad whom Dodo Payments sells to go on to the full checkout page, where it handles sales tax and VAT (pay-core.mjs).
// PayPal's policy and nonce: developer.paypal.com/sdk/js/csp. Razorpay's hosts: the same list as the checkout page.
import { randomBytes } from "node:crypto";
import SHEETS from "./sheets.json" with { type: "json" };
import { product, price, sellerOf, limited, offLine, ICON, PAGE_LIMIT, SUPPORT } from "./pay-core.mjs";
import { paypalKeys } from "./paypal.mjs";

const RZP = "https://*.razorpay.com", PP = "https://*.paypal.com https://*.paypalobjects.com";
const PAYERS = '"https://api.razorpay.com" "https://checkout.razorpay.com" "https://www.paypal.com"';
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const plain = (status, words) =>
  new Response(words, { status, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });

// In: a name from sheets.json. Out: that sheet {title, points, offers}, or null.
export const sheetOf = (group) => (Object.hasOwn(SHEETS, group) && group !== "_note" ? SHEETS[group] : null);

// What the frame's script needs to know about one offer.
function offerData(o, side, { env, country }) {
  const id = o[side], p = product(id), { via, live } = sellerOf(id, country, env);
  const words = { label: o.label, note: o.note, price: price(p).replace(/\.00$/, ""), off: offLine(p) };
  return { id, ...words, via, unlocks: p.unlocks, page: `/apps/pay/${id}/`, live: p.on_sale && live };
}

// Each buyer's frame allows one payment company only. Razorpay's window writes its own styles, so its frame allows inline styles, like
// the checkout page does; PayPal's script passes our nonce on to the styles it adds.
function policy(nonce, via) {
  const rzp = via === "razorpay", hosts = { razorpay: RZP, paypal: PP }[via] || "",
    scripts = { razorpay: "https://checkout.razorpay.com", paypal: PP }[via] || "";
  return ["default-src 'none'", `script-src 'self' 'nonce-${nonce}' ${scripts}`,
    `style-src 'self' ${rzp ? "'unsafe-inline'" : `'nonce-${nonce}'`} ${scripts}`, `img-src 'self' data: ${hosts}`,
    `font-src 'self' ${rzp ? RZP : ""}`, `connect-src 'self' ${hosts}`, `frame-src ${hosts || "'none'"}`,
    "base-uri 'none'", "form-action 'none'", "object-src 'none'", "frame-ancestors 'self'"].map((x) => x.trim()).join("; ");
}

// In: the sheet's name, the buyer's country, and side ("in" or "intl") when they chose it. Out: the page, a Response.
export function sheetPage(group, { env = process.env, nonce = randomBytes(16).toString("base64"), ip, country = "", side = "" } = {}) {
  if (ip && limited(ip, Date.now(), "page", PAGE_LIMIT)) return plain(429, "Too many requests. Please wait a minute.");
  const s = sheetOf(group);
  if (!s) return plain(404, "This pay sheet does not exist.");
  const at = side === "in" || side === "intl" ? side : country === "IN" ? "in" : "intl";
  const offers = s.offers.map((o) => offerData(o, at, { env, country })), via = offers[0].via, pp = paypalKeys(env);
  const paypal = via === "paypal" && pp ? { id: pp.id, currency: product(offers[0].id).currency } : null;
  const data = { group, side: at, offers, support: SUPPORT, paypal, nonce };
  const other = at === "in" ? "Paying from outside India?" : "Paying from India? Use UPI or a card in rupees";
  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light"><title>Pay for ${esc(s.title)}</title>
<link rel="stylesheet" href="/pay/frame.css">
<script type="application/json" id="data">${JSON.stringify(data).replace(/</g, "\\u003c")}</script>
<script src="/pay/orders.js" defer></script><script src="/pay/frame.js" defer></script>
${via === "razorpay" ? `<script nonce="${nonce}" src="https://checkout.razorpay.com/v1/checkout.js" async></script>` : ""}</head>
<body><main class="sheet" id="sheet" role="dialog" aria-modal="true" aria-labelledby="h">
<div class="top"><h1 id="h" tabindex="-1">${esc(s.title)}</h1>
<button type="button" id="x" class="x" aria-label="Close without paying"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
<section id="buy">
<p class="price"><b id="price"></b> <span id="label"></span></p><p class="note" id="note"></p>
<ul>${s.points.map((t) => `<li>${ICON.check}<span>${esc(t)}</span></li>`).join("")}</ul>
<label class="tick"><input type="checkbox" id="ok"><span>I am 18 or older and I agree to the
<a href="/terms" target="_blank" rel="noopener">Terms</a>, <a href="/refunds" target="_blank" rel="noopener">Refund</a> and
<a href="/shipping" target="_blank" rel="noopener">Delivery</a> policies.</span></label>
<button type="button" id="pay" class="btn" hidden></button><div id="paypal" hidden></div><a id="full" class="btn" hidden target="_top"></a>
<p id="msg" role="status" aria-live="polite"></p>
<p class="small"><button type="button" class="link" id="other"></button></p>
<p class="small">${ICON.lock}<span id="trust"></span></p>
<p class="small"><button type="button" class="link" id="side" data-side="${at === "in" ? "intl" : "in"}">${other}</button></p></section>
<section id="wait" hidden><span class="spin" id="spin" aria-hidden="true"></span><h2 id="waitH" tabindex="-1"></h2><p id="waitP"></p>
<button type="button" class="btn plain" id="again" hidden>Check now</button></section>
<section id="done" hidden><span class="mark">${ICON.check}</span><h2 id="doneH" tabindex="-1">Paid. Pro is on.</h2>
<p id="doneP">Your receipt comes by email from <span id="from"></span>.</p></section>
</main></body></html>`;
  const headers = { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "content-security-policy": policy(nonce, via),
    "x-robots-tag": "noindex", "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin",
    "x-frame-options": "SAMEORIGIN", "cross-origin-opener-policy": "same-origin-allow-popups", "strict-transport-security": "max-age=31536000",
    "permissions-policy": `camera=(), microphone=(), geolocation=(), payment=(self ${PAYERS})` };
  return new Response(html, { status: 200, headers });
}
