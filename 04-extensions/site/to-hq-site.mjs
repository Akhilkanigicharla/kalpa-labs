// Copies the Tab Lifeboat pages into the main Kalpa site at https://kalpalabs.dpdns.org/tab-lifeboat/ (Akhil, 22 Dec 2026:
// don't show the code repo link anywhere; the old GitHub Pages address named the repo). Run from the repo root:
//   CONTACT_EMAIL=<support address> node 04-extensions/site/to-hq-site.mjs
// It builds with SITE_URL set to the main site, then copies the pages next to tab-lifeboat/thanks/ (kept as is).
// robots.txt, sitemap.xml, llms.txt and 404.html stay out: the main site has its own (its sitemap lists these pages).
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..", "..");
const dist = path.join(here, "_dist");
const out = path.join(root, "00-hq/site/tab-lifeboat");
export const SITE_URL = "https://kalpalabs.dpdns.org/tab-lifeboat";
const SKIP = new Set(["robots.txt", "sitemap.xml", "llms.txt", "404.html"]);

execFileSync(process.execPath, [path.join(here, "build.mjs"), "--release"], { stdio: "inherit", env: { ...process.env, SITE_URL } });
fs.mkdirSync(out, { recursive: true });
for (const name of fs.readdirSync(dist)) {
  if (SKIP.has(name)) continue;
  fs.cpSync(path.join(dist, name), path.join(out, name), { recursive: true });
}
console.log(`Tab Lifeboat pages copied → ${path.relative(root, out)}/`);
