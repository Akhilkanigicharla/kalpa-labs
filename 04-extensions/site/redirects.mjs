// The old GitHub Pages address of the Tab Lifeboat site named the code repository (Akhil, 22 Dec 2026: never show it).
// The Chrome Web Store listing still links there until its field is changed, and old copies of the extension may open it.
// This builds tiny stand-in pages into site/_redirect: each one sends the visitor straight to the same page on
// https://kalpalabs.dpdns.org/tab-lifeboat/ and says nothing else. Publishing them is extension-site.yml with "redirect"
// chosen, which stays manual and waits for Akhil's go.
//   node 04-extensions/site/redirects.mjs
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
export const NEW_HOME = "https://kalpalabs.dpdns.org/tab-lifeboat/";
// Every page the old site served. The home page and the not-found page go to the new home page.
export const PAGES = fs.readdirSync(here).filter((f) => f.endsWith(".html")).sort();
export const target = (file) => (file === "index.html" || file === "404.html" ? NEW_HOME : NEW_HOME + file);

export function page(file) {
  const to = target(file);
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tab Lifeboat has moved</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="${to}">
<meta http-equiv="refresh" content="0; url=${to}">
<script>location.replace(${JSON.stringify(to)} + location.search + location.hash);</script>
</head>
<body>
<p>Tab Lifeboat has moved. <a href="${to}">Continue to the page</a>.</p>
</body>
</html>
`;
}

export function build(out = path.join(here, "_redirect")) {
  fs.rmSync(out, { recursive: true, force: true });
  fs.mkdirSync(out, { recursive: true });
  for (const f of PAGES) fs.writeFileSync(path.join(out, f), page(f));
  return out;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) console.log(`${PAGES.length} stand-in pages → ${path.relative(process.cwd(), build())}/`);
