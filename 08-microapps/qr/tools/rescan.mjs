// Kalpa QR Pro nightly fraud re-scan (.github/workflows/qr-rescan.yml). Destinations can turn bad after a code is made
// (Maggi et al., WWW 2013), so every live code's host is checked against a public phishing list each night. Matches are
// FLAGGED, not switched off: a flagged code shows the "you're going to <site>" check page until a person looks
// (POST /api/admin/off switches it off). Usage: QR_API=https://… QR_ADMIN_TOKEN=… node rescan.mjs [--dry-run]
//
// Which list, and why (terms read 23 Dec 2026):
// - Phishing.Database ACTIVE domains (github.com/Phishing-Database/Phishing.Database, MIT licence; its README says the
//   data "should always remain free and open-source"). USED. Its maintainers have not been asked to confirm that the MIT
//   licence covers the data files for a paid product; ask contact@phish.co.za before Pro takes money (README, waits list).
// - URLhaus (abuse.ch): NOT used. abuse.ch terms 8.3 / 9.4 forbid commercial use without a licence; commercial access is
//   sold through the Spamhaus alliance.
// - OpenPhish Community feed: NOT used. Its Terms of Use forbid "any commercial purposes" incl. threat intelligence without
//   written consent.
// Another list can be added with QR_FEEDS (comma-separated URLs of plain host-per-line lists) once its terms allow it.
const FEEDS = ["https://phish.co.za/latest/phishing-domains-ACTIVE.txt"];
// Parents we never flag a whole platform for (a list line like "github.io" would flag every site hosted there).
const NEVER = new Set(["github.io", "githubusercontent.com", "google.com", "sites.google.com", "docs.google.com", "forms.gle", "blogspot.com",
  "wordpress.com", "weebly.com", "wixsite.com", "netlify.app", "vercel.app", "pages.dev", "workers.dev", "web.app", "firebaseapp.com",
  "000webhostapp.com", "azurewebsites.net", "amazonaws.com", "cloudfront.net", "herokuapp.com", "glitch.me", "linktr.ee", "bit.ly"]);
const TIMEOUT = 30_000;

// One host per line; comments (#, !), blanks, "0.0.0.0 host" hosts-file lines and URLs are all accepted.
export function parseFeed(text) {
  const out = new Set();
  for (const raw of String(text).split(/\r?\n/)) {
    let s = raw.trim().toLowerCase();
    if (!s || s.startsWith("#") || s.startsWith("!")) continue;
    s = s.replace(/^(0\.0\.0\.0|127\.0\.0\.1)\s+/, "");
    if (/^[a-z][a-z0-9+.-]*:\/\//.test(s)) { try { s = new URL(s).hostname; } catch { continue; } }
    s = s.split(/[\s/]/)[0].replace(/\.$/, "");
    if (/^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(s) && !NEVER.has(s)) out.add(s);
  }
  return out;
}

// The host of a code's target (web links only; UPI, tel and mailto have no host to check).
export function hostOf(target) {
  try { const u = new URL(target); return /^https?:$/.test(u.protocol) ? u.hostname.toLowerCase().replace(/\.$/, "") : null; } catch { return null; }
}

// A host matches when it, or any parent domain of it, is on the list ("login.bad.example" matches "bad.example").
export function listed(host, bad) {
  if (!host) return false;
  const parts = host.split(".");
  for (let i = 0; i < parts.length - 1; i++) if (bad.has(parts.slice(i).join("."))) return true;
  return false;
}

async function get(url, opts = {}, fetchImpl = fetch) {
  const r = await fetchImpl(url, { ...opts, signal: AbortSignal.timeout(TIMEOUT) });
  if (!r.ok) throw new Error(`${new URL(url).host} answered ${r.status}`);
  return r;
}

export async function run({ api, token, feeds = FEEDS, dry = false, fetchImpl = fetch, log = console.log } = {}) {
  const bad = new Set();
  for (const f of feeds) {
    try { const n = bad.size; for (const h of parseFeed(await (await get(f, {}, fetchImpl)).text())) bad.add(h); log(`feed ${new URL(f).host}: ${bad.size - n} hosts`); }
    catch (e) { log(`feed ${f} skipped: ${e.message}`); }
  }
  if (!bad.size) throw new Error("No list could be read, so nothing was checked.");
  const auth = { Authorization: `Bearer ${token}` };
  let after = "", seen = 0, pages = 0;
  const hits = [];
  do {
    const page = await (await get(`${api}/api/admin/targets?after=${encodeURIComponent(after)}`, { headers: auth }, fetchImpl)).json();
    for (const c of page.items) { seen++; if (listed(hostOf(c.target), bad)) hits.push(c.slug); }
    after = page.next;
    if (++pages > 2000) throw new Error("More than 2,000 pages of codes; stopping to be safe.");
  } while (after);
  log(`checked ${seen} codes, ${hits.length} on the list`);
  let flagged = 0;
  for (let i = 0; i < hits.length && !dry; i += 1000) {
    const r = await (await get(`${api}/api/admin/flag`, { method: "POST", headers: { ...auth, "Content-Type": "application/json" }, body: JSON.stringify({ slugs: hits.slice(i, i + 1000) }) }, fetchImpl)).json();
    flagged += r.flagged;
  }
  if (hits.length) log(`${dry ? "would flag" : "flagged"}: ${hits.join(" ")}`); // short names only, never the links
  return { seen, hits, flagged };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const api = (process.env.QR_API || "").replace(/\/$/, ""), token = process.env.QR_ADMIN_TOKEN || "";
  if (!api || !token) { console.log("QR_API or QR_ADMIN_TOKEN not set (Kalpa QR Pro not deployed yet): nothing to check."); process.exit(0); }
  if (!/^https:\/\//.test(api)) { console.error("QR_API must start with https://"); process.exit(2); }
  const extra = (process.env.QR_FEEDS || "").split(",").map((s) => s.trim()).filter((s) => s.startsWith("https://"));
  run({ api, token, feeds: [...FEEDS, ...extra], dry: process.argv.includes("--dry-run") })
    .catch((e) => { console.error(`rescan failed: ${e.message}`); process.exit(1); });
}
