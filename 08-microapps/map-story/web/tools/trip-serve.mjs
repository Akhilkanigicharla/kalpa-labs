// Local test server for the trip maker: the site as it is, plus map data built on this machine (tools/trip/README.md).
// node tools/trip-serve.mjs <data folder> [port]   The data folder holds roads/, places/ and sat/.
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SITE = fileURLToPath(new URL("../../../../00-hq/site/", import.meta.url)), DATA = path.resolve(process.argv[2] || "."), PORT = +process.argv[3] || 8123, BASE = "/map-story/trip/";
const TYPES = { ".js": "text/javascript", ".html": "text/html", ".webp": "image/webp", ".svg": "image/svg+xml", ".json": "application/json", ".css": "text/css", ".woff2": "font/woff2", ".mp3": "audio/mpeg" };
const inside = (root, p) => { const f = path.join(root, p); return f.startsWith(root) ? f : null; };
http.createServer((req, res) => {
  const p = decodeURIComponent(req.url.split("?")[0]), sat = p.startsWith(`${BASE}sat/`), data = p.startsWith(`${BASE}data/`) && !p.startsWith(`${BASE}data/flags/`);
  const f = sat ? inside(DATA, p.slice(BASE.length)) : data ? inside(DATA, p.slice(BASE.length + 5)) : inside(SITE, p.endsWith("/") ? `${p}index.html` : p);
  fs.readFile(f || "", (e, b) => {
    if (e) { res.writeHead(404); return res.end(); }
    const h = { "content-type": TYPES[path.extname(f)] || "application/octet-stream", "cache-control": "max-age=600" };
    if (b[0] === 31 && b[1] === 139) h["content-encoding"] = "gzip";
    res.writeHead(200, h); res.end(b);
  });
}).listen(PORT, "127.0.0.1", () => console.log(`http://localhost:${PORT}${BASE}`));
