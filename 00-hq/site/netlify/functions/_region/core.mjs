// Kalpa worldwide pricing (22 Dec 2026, Akhil: "All our products are world wide so prepare them accordingly").
// One rule for every page and function: which price a visitor sees and which payment path they get.
//   in    = India: rupees through Razorpay.
//   intl  = everyone else: US dollars through PayPal (off until Akhil sets the PayPal keys).
//   hold  = EU + UK (+ EEA): shown in dollars, but direct sale waits. Both charge VAT on digital sales from a
//           non-EU/UK seller from the first sale, with no threshold (EU non-Union OSS; HMRC "digital services to
//           UK consumers"), so selling there needs VAT registration or a merchant of record. Sources:
//           00-hq/research/worldwide-2026-12-22/legal-tax.md section 5. Akhil decides; HOLD_EU_UK=false opens them.
// Used by netlify/functions/region.mjs (server). /region.js (browser) copies the EU/UK list and India zones; tests/region.test.mjs checks they match.
export const HOLD_EU_UK = true;
export const EU_EEA_UK = new Set(["AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE","IT","LV","LT","LU","MT","NL",
  "PL","PT","RO","SK","SI","ES","SE","IS","LI","NO","GB"]);
// India's IANA zones (the browser fallback when the server can't see a country).
export const INDIA_TZ = new Set(["Asia/Kolkata", "Asia/Calcutta"]);

export function regionFor(country, { hold = HOLD_EU_UK } = {}) {
  const c = typeof country === "string" && /^[A-Za-z]{2}$/.test(country) ? country.toUpperCase() : "";
  if (!c) return { country: "", region: "", hold: false };          // unknown: the page shows both prices
  if (c === "IN") return { country: c, region: "in", hold: false };
  return { country: c, region: "intl", hold: hold && EU_EEA_UK.has(c) };
}

// Browser fallback when /api/region fails: India's time zone means India, any other known zone means abroad.
export function regionFromTimeZone(tz) {
  if (typeof tz !== "string" || !tz.includes("/")) return "";
  return INDIA_TZ.has(tz) ? "in" : "intl";
}

// Rate limit (engineering check, rate limiting): one page view asks once, so 30 a minute per visitor IP is plenty;
// shared mobile IPs in India are why it isn't lower. Per function copy, like _apps/pay-core.mjs.
export const LIMIT = 30;
const hits = new Map();
export function limited(ip, now = Date.now(), max = LIMIT) {
  const k = ip || "?", t = (hits.get(k) || []).filter((x) => now - x < 60_000);
  t.push(now); hits.set(k, t);
  if (hits.size > 5000) hits.clear();
  return t.length > max;
}
