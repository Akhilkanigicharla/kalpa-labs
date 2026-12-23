// Automatic kit delivery (Akhil, 18 Dec 2026 IST: "Set off, fix it", after the ₹199 test sale on 17 Dec got no kit).
// Two parts, each switched on by a Netlify env var that Akhil sets himself (never in code):
//   * KIT_LINKS: JSON of kit id -> download link(s), e.g. {"ssc-cgl":"https://docs.google.com/spreadsheets/d/<id>/copy"}.
//     Only https links on docs.google.com or drive.google.com count. The bundle uses its own entry, or else every kit's link.
//     With a link, the pay page shows the kit's download button right after a verified payment.
//   * KIT_MAIL_URL + KIT_MAIL_SECRET: the Google Apps Script web app in 03-kits/delivery/kit-mailer.gs, deployed from the
//     support Gmail. It sends the buyer one email with the same links. Research 17 Dec 2026 (03-kits/delivery.md): mail sent
//     by Gmail itself passes gmail.com's own SPF/DKIM/DMARC; free consumer quota is 100 recipients a day.
// The script writes the email itself from the fields below (kit name, links on Google hosts, payment ID), so a leaked
// secret cannot turn it into a mailer for any text.
import CATALOG from "./catalog.json" with { type: "json" };

const HOSTS = new Set(["docs.google.com", "drive.google.com"]);
export const MAIL_URL = /^https:\/\/script\.google\.com\/macros\/s\/[A-Za-z0-9_-]{20,120}\/exec$/;

export function okLink(u) {
  try {
    const x = new URL(String(u));
    return x.protocol === "https:" && HOSTS.has(x.hostname) && !x.username && !x.password && String(u).length <= 500 ? x.href : "";
  } catch { return ""; }
}

function table(env) {
  try { const t = JSON.parse(String(env.KIT_LINKS || "").trim() || "{}"); return t && typeof t === "object" && !Array.isArray(t) ? t : {}; }
  catch { return {}; }   // a typo in KIT_LINKS must never break a sale: no links -> the kit goes out by hand
}

const own = (t, k) => Object.prototype.hasOwnProperty.call(t, k) ? [].concat(t[k]).map(okLink).filter(Boolean) : [];

// [{name, url}] for a kit, or [] when Akhil has not set a link for it (then it is sent by hand).
export function kitLinks(kit, env = process.env) {
  const item = Object.prototype.hasOwnProperty.call(CATALOG.items, kit) ? CATALOG.items[kit] : null, t = table(env);
  if (!item) return [];
  const mine = own(t, kit);
  if (mine.length) return mine.slice(0, 8).map((url, i) => ({ name: mine.length > 1 ? `${item.name} (file ${i + 1})` : item.name, url }));
  if (kit !== "bundle") return [];
  const all = Object.keys(CATALOG.items).filter((k) => k !== "bundle").map((k) => ({ k, url: own(t, k)[0] }));
  return all.every((x) => x.url) ? all.map((x) => ({ name: CATALOG.items[x.k].name, url: x.url })) : [];   // half a bundle is not a bundle
}

export const mailOn = (env = process.env) => MAIL_URL.test(String(env.KIT_MAIL_URL || "").trim()) && String(env.KIT_MAIL_SECRET || "").trim().length >= 24;

// One email to the buyer through the Apps Script. Never throws. {sent:true} only on the script's own JSON {ok:true}.
// review: the buyer's own review link (_reviews/core.mjs reviewLink), sent only when REVIEWS_ASK=on; the script writes the ask.
export async function mailKit({ to, kit, links, pid, review = "" }, { env = process.env, fetchImpl = fetch, timeoutMs = 3000 } = {}) {
  if (!mailOn(env)) return { sent: false, reason: "off" };
  if (!to || !links.length) return { sent: false, reason: !to ? "no_email" : "no_links" };
  try {
    const r = await fetchImpl(String(env.KIT_MAIL_URL).trim(), {
      method: "POST", redirect: "follow", headers: { "content-type": "application/json" }, signal: AbortSignal.timeout(timeoutMs),
      body: JSON.stringify({ secret: String(env.KIT_MAIL_SECRET).trim(), to, kit, links, pid, ...(review ? { review } : {}) }),
    });
    const j = await r.json().catch(() => null);   // Apps Script answers an HTML page on its own errors
    if (r.ok && j && j.ok === true) return { sent: true, left: Number.isInteger(j.left) ? j.left : null };
    return { sent: false, reason: j && typeof j.error === "string" ? j.error.slice(0, 60) : `http_${r.status}` };
  } catch (e) {
    return { sent: false, reason: e && e.name === "TimeoutError" ? "timeout" : "send_failed" };
  }
}
