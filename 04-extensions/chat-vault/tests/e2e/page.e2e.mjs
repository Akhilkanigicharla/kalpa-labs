// The SearchMyAIChats product page (00-hq/site/chat-vault/) at 390 px and 1280 px, light and dark, for review.
// Serves the site folder locally; no network. Checks no sideways scroll and that every image loaded.
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { chromium } from "playwright";

const site = path.resolve(import.meta.dirname, "../../../../00-hq/site");
const out = path.resolve(import.meta.dirname, "../../design/screens");
fs.mkdirSync(out, { recursive: true });
const types = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".png": "image/png", ".webp": "image/webp", ".woff": "font/woff", ".woff2": "font/woff2", ".svg": "image/svg+xml", ".ico": "image/x-icon" };
const server = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (p.endsWith("/")) p += "index.html";
  const f = path.join(site, p);
  if (!f.startsWith(site) || !fs.existsSync(f)) { res.statusCode = 404; return res.end(); }
  res.setHeader("content-type", types[path.extname(f)] ?? "application/octet-stream");
  res.end(fs.readFileSync(f));
}).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch();
let failed = false;
for (const [w, h] of [[390, 844], [1280, 860]]) {
  for (const scheme of ["light", "dark"]) {
    const pg = await browser.newPage({ viewport: { width: w, height: h }, colorScheme: scheme });
    await pg.goto(`${base}/chat-vault/`, { waitUntil: "networkidle" });
    await pg.evaluate(() => document.fonts.ready);
    const r = await pg.evaluate(() => ({ sw: document.documentElement.scrollWidth, vw: document.documentElement.clientWidth,
      broken: [...document.images].filter((i) => !i.complete || !i.naturalWidth).map((i) => i.src) }));
    const ok = r.sw <= r.vw + 1 && !r.broken.length;
    console.log(`  ${ok ? "✓" : "✗"} page ${w} ${scheme}: no sideways scroll, images loaded ${r.broken.join(" ")}`);
    if (!ok) failed = true;
    await pg.screenshot({ path: `${out}/page-${w}-${scheme}.png`, fullPage: true });
    await pg.close();
  }
}
await browser.close(); server.close();
process.exit(failed ? 1 : 0);
