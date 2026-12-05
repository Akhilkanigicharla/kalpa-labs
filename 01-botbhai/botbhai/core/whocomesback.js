// A103 "Who comes back" for client listing pages: Umami (MIT, github.com/umami-software/umami, v3.5.1 LICENSE
// read 5 Dec 2026) cookieless page counts on the client's OWN Umami server, instead of Meta/Google retargeting.
// The Umami tracker (src/tracker/index.ts) sets no cookies and sends {type, payload} to <host>/api/send.
// We always turn on: data-do-not-track (browser "Do Not Track" is obeyed) and data-exclude-search (query strings
// can carry names or numbers, so they are never sent). Pure functions, no network.

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const HOSTNAME = /^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i;
const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** Umami host must be https (http only for localhost tests). Returns the origin or throws. */
function cleanHost(host) {
  let u;
  try { u = new URL(String(host || "")); } catch (e) { throw new Error("umami host is not a URL"); }
  const local = u.hostname === "localhost" || u.hostname === "127.0.0.1";
  if (!(u.protocol === "https:" || (u.protocol === "http:" && local))) throw new Error("umami host must be https");
  if (u.username || u.password) throw new Error("umami host must not carry a login");
  return u.origin;
}

/** The <script> tag for a listing page. cfg = { host, websiteId, domains: ["homes.example.in"] } */
function umamiTag(cfg) {
  const host = cleanHost(cfg && cfg.host);
  if (!UUID.test(String(cfg.websiteId || ""))) throw new Error("websiteId must be the Umami website UUID");
  const domains = (cfg.domains || []).map((d) => String(d).trim().toLowerCase()).filter(Boolean);
  if (domains.some((d) => !HOSTNAME.test(d))) throw new Error("domains must be plain host names");
  const dom = domains.length ? ` data-domains="${esc(domains.join(","))}"` : "";
  return `<script defer src="${esc(host)}/script.js" data-website-id="${esc(cfg.websiteId.toLowerCase())}" data-do-not-track="true" data-exclude-search="true"${dom}></script>`;
}

// Draft by Claude, 5 Dec 2026; free-model cross-check queued as K219. Only facts our setup guarantees.
const NOTE = {
  en: "Privacy: {biz} counts visits to this page with Umami on its own server. No cookies, no ad tracking, and we never get your name or number from it. We only see totals, like how many people came back. Questions? {contact}",
  te: "గోప్యత: {biz} ఈ పేజీ సందర్శనలను తమ సొంత సర్వర్‌లోని Umami తో లెక్కిస్తుంది. కుకీలు లేవు, ప్రకటనల ట్రాకింగ్ లేదు, మీ పేరు లేదా నంబర్ మాకు రాదు. ఎంత మంది మళ్లీ వచ్చారు లాంటి మొత్తాలు మాత్రమే చూస్తాం. ప్రశ్నలు? {contact}",
  hi: "प्राइवेसी: {biz} इस पेज की विज़िट अपने सर्वर पर Umami से गिनता है। कोई कुकी नहीं, कोई विज्ञापन ट्रैकिंग नहीं, और आपका नाम या नंबर हमें नहीं मिलता। हम सिर्फ़ कुल संख्या देखते हैं, जैसे कितने लोग दोबारा आए। सवाल? {contact}",
  tenglish: "Privacy: {biz} ee page visits ni own server lo Umami tho count chestundi. Cookies levu, ads tracking ledu, mee peru leda number maaku raadu. Entha mandi malli vachharu lanti totals matrame chustam. Questions? {contact}",
  hinglish: "Privacy: {biz} is page ki visits apne server par Umami se ginta hai. Koi cookies nahi, koi ad tracking nahi, aur aapka naam ya number humein nahi milta. Hum sirf totals dekhte hain, jaise kitne log wapas aaye. Sawaal? {contact}",
};
const LANGS = Object.keys(NOTE);

/** Privacy note HTML in one of the 5 Kalpa languages (falls back to English). */
function privacyNote(lang, biz, contact) {
  const key = LANGS.includes(lang) ? lang : "en";
  const text = esc(NOTE[key]).replace("{biz}", esc(biz || "This business")).replace("{contact}", esc(contact || ""));
  return `<p class="kl-privacy" id="kl-privacy" lang="${key === "te" ? "te" : key === "hi" ? "hi" : "en"}">${text.trim()}</p>`;
}

/** A small private test page (noindex) with the tag + note; used by tools/test_umami_e2e.py. */
function testPage(cfg) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Listing test</title>${umamiTag(cfg)}
<style>body{font:16px/1.5 system-ui,sans-serif;margin:0 16px}.kl-privacy{font-size:14px;max-width:60ch}</style></head>
<body><h1>3 BHK, Tellapur (test listing)</h1>${privacyNote(cfg.lang, cfg.biz, cfg.contact)}</body></html>
`;
}

module.exports = { umamiTag, privacyNote, testPage, cleanHost, LANGS, NOTE };

if (require.main === module) { // node core/whocomesback.js <host> <websiteId> [domain] → test page on stdout
  const [host, websiteId, domain] = process.argv.slice(2);
  process.stdout.write(testPage({ host, websiteId, domains: domain ? [domain] : [], biz: "Skyline Homes Realty", contact: "hello@example.in" }));
}
