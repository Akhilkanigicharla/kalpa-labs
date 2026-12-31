// Builds the Tab Lifeboat site into site/_dist for GitHub Pages (also used by the tests and screenshots).
// CONTACT_EMAIL (a GitHub repository variable Akhil sets) goes into the policy; `--release` refuses to build without it.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..", "..");
const dist = path.join(here, "_dist");
const release = process.argv.includes("--release");
const email = process.env.CONTACT_EMAIL || "";
if (release && !/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(email)) throw new Error("Set the CONTACT_EMAIL repository variable before publishing the privacy policy");
const updated = process.env.POLICY_UPDATED || "18 October 2026";   // the terms page; the privacy pages carry their own date (23 Dec 2026 rewrite)

fs.rmSync(dist, { recursive: true, force: true });
fs.mkdirSync(path.join(dist, "vendor/fonts"), { recursive: true });
fs.copyFileSync(path.join(root, "00-hq/design/tokens.css"), path.join(dist, "vendor/tokens.css"));
for (const f of ["tap.css", "tap.js"]) fs.copyFileSync(path.join(root, "00-hq/design", f), path.join(dist, "vendor", f)); // Kalpa tap feedback
// Kalpa UI type + spacing system (00-hq/design/kui, 23 Dec 2026): IBM Plex Sans for every heading and text, loaded after site.css
fs.cpSync(path.join(root, "00-hq/design/kui"), path.join(dist, "vendor/kui"), { recursive: true, filter: (s) => !/\.(mjs|md|py|js)$/.test(s) });
for (const f of ["anek-latin-latin-600-normal.woff", "anek-latin-latin-700-normal.woff", "rozha-one-latin-400-normal.woff"]) fs.copyFileSync(path.join(root, "00-hq/design/fonts", f), path.join(dist, "vendor/fonts", f));
fs.cpSync(path.join(here, "..", "src/public/icon"), path.join(dist, "icon"), { recursive: true });
// The home page shows the real popup, cut from the store screenshot store/screenshot-1-save-{light,dark}.png (x 866-1224, y 42-734)
fs.cpSync(path.join(here, "shots"), path.join(dist, "shots"), { recursive: true });
fs.copyFileSync(path.join(here, "site.css"), path.join(dist, "site.css"));
fs.copyFileSync(path.join(here, "404.html"), path.join(dist, "404.html")); // GitHub Pages serves this for unknown paths
// v0.5: the page Chrome opens after someone removes the extension (noindex, not in the sitemap)
for (const f of ["uninstall.html", "uninstall.js", "uninstall-i18n.js"]) fs.copyFileSync(path.join(here, f), path.join(dist, f));
fs.copyFileSync(path.join(here, "count.js"), path.join(dist, "count.js")); // cookie-free visit counter, Kalpa site only (24 Dec 2026)
// Keyboard users can jump past the top bar (launch20 row 15); the counter loads on every page but 404.
const a11y = (html, count = true) => {
  let out = html.includes('class="skip"') ? html : html.replace(/<body([^>]*)>/, '<body$1>\n<a class="skip" href="#main">Skip to content</a>');
  out = /<main[^>]*\bid=/.test(out) ? out : out.replace(/<main(?=[\s>])/, '<main id="main"');
  return count && !out.includes('src="count.js"') ? out.replace("</head>", '<script src="count.js" defer></script>\n</head>') : out;
};
for (const [f, count] of [["uninstall.html", true], ["404.html", false]]) fs.writeFileSync(path.join(dist, f), a11y(fs.readFileSync(path.join(dist, f), "utf8"), count));

const pages = { index: "Home", privacy: "Privacy", terms: "Terms & refunds" };
// pages built the same way but not in the top bar (linked from the home page and footer)
const extra = { compare: "Compare", "switch-onetab": "From OneTab", "switch-session-buddy": "From Session Buddy", "privacy-ro": "Confidențialitate (română)" };
// SEO (00-hq/design/SEO-CHECKS.md). GitHub Pages project URL; override with SITE_URL when a custom domain is set.
const SITE = (process.env.SITE_URL || "https://kalpalabs.dpdns.org/tab-lifeboat").replace(/\/$/, "");
const urlOf = (p) => (p === "index" ? `${SITE}/` : `${SITE}/${p}`);
const SEO = {
  index: { title: null, desc: "A Chrome extension that saves all your tabs and groups in one click and keeps automatic snapshots, so a crash or update never wipes them." },
  privacy: { title: "Privacy policy · Tab Lifeboat Chrome extension", desc: "Your saved tabs stay in your browser. What can leave your computer and only when you choose, who handles it, your rights, and how to delete it." },
  "privacy-ro": { title: "Politica de confidențialitate · extensia Chrome Tab Lifeboat", desc: "Filele salvate rămân în browserul tău. Ce poate pleca de pe calculator doar când alegi tu, cine lucrează cu datele, drepturile tale și ștergerea lor." },
  compare: { title: null, desc: "Tab Lifeboat, OneTab, Session Buddy and Tab Session Manager side by side: auto-save, tab groups, sharing, storage and price, with sources." },
  "switch-onetab": { title: null, desc: "Move your saved OneTab lists into Tab Lifeboat in two minutes: export from OneTab, paste or choose the file, import. Nothing is uploaded." },
  "switch-session-buddy": { title: null, desc: "Move your Session Buddy collections into Tab Lifeboat: export as JSON from Session Buddy, choose the file, import. Nothing is uploaded." },
  terms: { title: "Terms and refunds · Tab Lifeboat Chrome extension", desc: "The terms for using Tab Lifeboat, what the free and Pro plans include, and how refunds work. Made by Kalpa Labs, Hyderabad." },
};
const esc = (t) => t.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
const ORG = { "@type": "Organization", "@id": `${SITE}/#org`, name: "Kalpa Labs", url: "https://kalpalabs.dpdns.org/",
  address: { "@type": "PostalAddress", addressLocality: "Hyderabad", addressRegion: "Telangana", addressCountry: "IN" } };
function seoHead(p, title) {
  const { desc } = SEO[p], url = urlOf(p);
  const graph = p === "index"
    ? [ORG, { "@type": "WebSite", "@id": `${SITE}/#site`, name: "Tab Lifeboat", url: `${SITE}/`, publisher: { "@id": `${SITE}/#org` } },
       { "@type": "SoftwareApplication", name: "Tab Lifeboat", applicationCategory: "BrowserApplication", operatingSystem: "Chrome",
         description: desc, publisher: { "@id": `${SITE}/#org` } }]
    : [ORG, { "@type": "WebPage", name: title, url, description: desc, isPartOf: { "@type": "WebSite", url: `${SITE}/` } }];
  return `<link rel="canonical" href="${url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Tab Lifeboat">
<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${url}"><meta property="og:image" content="${SITE}/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Tab Lifeboat: your tabs, backed up automatically.">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="${SITE}/og.png">
<script type="application/ld+json">${JSON.stringify({ "@context": "https://schema.org", "@graph": graph })}</script>
`;
}
// Quiet top bar (pro pass 18 Dec 2026): brand left, two short links right; "current" marks the page in the bar.
const navLinks = { privacy: "Privacy", terms: "Terms" };
const nav = (cur) => `<header class="top"><div class="wrap bar"><a class="brand" href="index.html"${cur === "index" ? ' aria-current="page"' : ""}><img src="icon/128.png" alt="" width="32" height="32">Tab Lifeboat</a>
<nav class="links" aria-label="Site">${Object.entries(navLinks).map(([p, label]) => `<a href="${p}.html"${p === cur ? ' aria-current="page"' : ""}>${label}</a>`).join("")}</nav></div></header>`;
const footLinks = [["privacy.html", "Privacy"], ["terms.html", "Terms &amp; refunds"], ["https://kalpalabs.dpdns.org/cookies", "Cookies"], ["switch-onetab.html", "From OneTab"], ["switch-session-buddy.html", "From Session Buddy"], ["compare.html", "Compare"], [`mailto:${email || "{{CONTACT_EMAIL}}"}`, "Contact"]];
const footer = `<footer class="foot"><div class="wrap">
<p class="foot-brand"><img src="icon/128.png" alt="" width="24" height="24"><span><b>Tab Lifeboat</b> is made by Kalpa Labs, Hyderabad, India.</span></p>
<ul class="foot-links">${footLinks.map(([h, l]) => `<li><a href="${h}">${l}</a></li>`).join("")}</ul>
<p class="foot-copy">© ${new Date().getUTCFullYear()} Kalpa Labs · <a href="https://kalpalabs.dpdns.org/terms">Kalpa Labs terms</a></p>
</div></footer>`;   // launch20 rows 2 and 16 (22 Dec 2026)
for (const p of [...Object.keys(pages), ...Object.keys(extra)]) {
  const html = fs.readFileSync(path.join(here, `${p}.html`), "utf8").replace(/\{\{NAV:([\w-]+)\}\}/, (_, c) => nav(c)).replace("{{FOOTER}}", footer)
    .replaceAll("{{UPDATED}}", updated).replaceAll("{{CONTACT_EMAIL}}", email || "{{CONTACT_EMAIL}}");
  let out = html;
  if (SEO[p].title) out = out.replace(/<title>[^<]*<\/title>/, `<title>${esc(SEO[p].title)}</title>`);
  out = out.replace(/<meta name="description"[^>]*>\s*/, "");
  const title = (out.match(/<title>([^<]*)<\/title>/) || [, "Tab Lifeboat"])[1];
  out = out.replace("</head>", `<meta name="description" content="${esc(SEO[p].desc)}">\n${seoHead(p, title)}</head>`);
  fs.writeFileSync(path.join(dist, `${p}.html`), a11y(out));
}
// No page may ship a raw "{{...}}" placeholder (18 Dec 2026: "{{NAV:switch-onetab}}" showed on the OneTab page because the
// NAV pattern had no hyphen). A preview build without CONTACT_EMAIL keeps only that one placeholder on purpose.
for (const f of fs.readdirSync(dist).filter((n) => n.endsWith(".html"))) {
  const left = fs.readFileSync(path.join(dist, f), "utf8").replaceAll(email ? "\u0000" : "{{CONTACT_EMAIL}}", "").match(/\{\{[^}]*\}\}/);
  if (left) throw new Error(`${f}: placeholder ${left[0]} was not replaced`);
}
fs.copyFileSync(path.join(here, "og.png"), path.join(dist, "og.png"));
fs.writeFileSync(path.join(dist, "robots.txt"), `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`);
const day = new Date().toISOString().slice(0, 10);
fs.writeFileSync(path.join(dist, "sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${[...Object.keys(pages), ...Object.keys(extra)].map((p) => `  <url><loc>${urlOf(p)}</loc><lastmod>${day}</lastmod></url>`).join("\n")}\n</urlset>\n`);
fs.writeFileSync(path.join(dist, "llms.txt"), `# Tab Lifeboat\n\n> A Chrome extension by Kalpa Labs (Hyderabad, India) that saves all your tabs and tab groups in one click and keeps automatic snapshots on your own computer, so a crash or an update never wipes them (keep the backup file for a reinstall). No account; your tabs stay on your computer unless you share them (usage counts are optional and anonymous).\n\n- Install (free): https://chromewebstore.google.com/detail/tab-lifeboat/kkdmhgljkdoclnifiegbiaklgjmnbfcc\n\n## Pages\n\n${Object.entries(pages).map(([p, l]) => `- [${l}](${urlOf(p)})`).join("\n")}\n`);
console.log(`site built → ${dist}${email ? "" : " (no CONTACT_EMAIL yet: preview only)"}`);
