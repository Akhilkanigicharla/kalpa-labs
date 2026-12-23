// PinVeil local dev server: everything on your machine, nothing deployed and nothing sent to the internet.
//   - http://localhost:4000/pinveil/ : the PinVeil site (sandbox, dashboard, docs, status, phone page) and the SDK
//   - http://localhost:4000/pinveil/api/v1/* : the REAL API handler (00-hq/site/netlify/functions/_pinveil/v2.mjs)
//     with an in-memory store in place of Netlify Blobs and a FAKE PINVEIL_SECRET (data is lost when it stops)
//   - http://localhost:4100/ : the sample store-credit kiosk (examples/shop) using a test project made at start
// Run: (cd 00-hq/site && npm ci --ignore-scripts) then `node 08-microapps/pinveil/dev/server.mjs`.
// Dev-only differences from production: the per-IP limit is raised (every request here comes from one machine), and
// webhooks to https://hooks.example.com/... are handed to the sample shop's /webhook instead of the internet; every
// other webhook host counts as private and is refused, as the real SSRF guard would refuse it.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { handle, LIMITS } from "../../../00-hq/site/netlify/functions/_pinveil/v2.mjs";
import { newKeys, storeKeys } from "../../../00-hq/site/netlify/functions/_pinveil/projects.mjs";
import { sha, tok } from "../../../00-hq/site/netlify/functions/_pinveil/common.mjs";
import { createShop } from "../examples/shop/server.mjs";
import { PinVeil } from "../packages/node/src/index.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// A made-up value for local runs only. The real one is set by the owner in Netlify and never committed.
export const DEV_SECRET = "dev-only-FAKE-secret-not-for-production-0123456789";
export const HOOK_HOST = "hooks.example.com";
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png",
  ".woff2": "font/woff2", ".woff": "font/woff", ".txt": "text/plain", ".xml": "application/xml", ".json": "application/json" };
// The production headers from netlify.toml, minus HSTS and upgrade-insecure-requests (this server is plain http).
const SITE_HEADERS = { "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "x-frame-options": "DENY",
  "cross-origin-opener-policy": "same-origin", "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
  "content-security-policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'" };

// In-memory stand-in for a Netlify Blobs store (strong consistency, ETags, onlyIfMatch / onlyIfNew).
export function memStore() {
  const m = new Map(); let n = 0;
  return {
    async get(k, o = {}) { const e = m.get(k); return e ? (o.type === "json" ? JSON.parse(e.raw) : e.raw) : null; },
    async getWithMetadata(k, o = {}) { const e = m.get(k); return e ? { data: o.type === "json" ? JSON.parse(e.raw) : e.raw, etag: e.etag, metadata: {} } : null; },
    async setJSON(k, v, o = {}) {
      if ((o.onlyIfNew && m.has(k)) || (o.onlyIfMatch && (!m.has(k) || m.get(k).etag !== o.onlyIfMatch))) return { modified: false };
      m.set(k, { raw: JSON.stringify(v), etag: `"e${++n}"` });
      return { modified: true, etag: `"e${n}"` };
    },
    async delete(k) { m.delete(k); },
    async list({ prefix = "", directories = false } = {}) {
      const blobs = [], dirs = new Set();
      for (const [k, { etag }] of m) {
        if (!k.startsWith(prefix)) continue;
        const rest = k.slice(prefix.length), i = rest.indexOf("/");
        if (directories && i >= 0) dirs.add(prefix + rest.slice(0, i)); else blobs.push({ key: k, etag });
      }
      return { blobs, directories: [...dirs] };
    },
  };
}

const listen = (server, port) => new Promise((ok, no) => { server.once("error", no); server.listen(port, "127.0.0.1", () => ok(server.address().port)); });

async function readAll(req, max) {
  const chunks = []; let size = 0;
  for await (const c of req) { size += c.length; if (size > max) break; chunks.push(c); }
  return Buffer.concat(chunks);
}

function serveStatic(req, res) {
  let rel = decodeURIComponent(new URL(req.url, "http://x").pathname.replace(/^\/pinveil\/?/, "/"));
  if (rel.endsWith("/")) rel += "index.html"; else if (!path.extname(rel)) rel += ".html";
  const file = path.join(ROOT, rel), bad = rel.includes("/.") || rel.includes("node_modules") || !file.startsWith(ROOT + path.sep);
  if (bad || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    res.writeHead(404, { ...SITE_HEADERS, "content-type": TYPES[".html"] });
    return void fs.createReadStream(path.join(ROOT, "404.html")).pipe(res);
  }
  res.writeHead(200, { ...SITE_HEADERS, "content-type": TYPES[path.extname(file)] || "application/octet-stream", "cache-control": "no-store" });
  fs.createReadStream(file).pipe(res);
}

// Makes a project the way the dashboard does (keys stored only as hashes), owned by a dev owner on the free plan.
async function seedProject(store, origins) {
  const now = Date.now(), pid = "prj_" + tok(16), oid = "own_" + tok(16), keys = newKeys("test");
  const rec = await storeKeys(store, pid, "test", keys, now);
  await store.setJSON("owner/" + oid, { id: oid, name: "Corner Store", uid: tok(16), plan: "free", created: new Date(now).toISOString(), projects: [pid], creds: [] });
  await store.setJSON("proj/" + pid, { id: pid, owner: oid, name: "Corner Store", created: new Date(now).toISOString(), origins, keys: { test: rec }, webhooks: {} });
  for (const o of origins) await store.setJSON("orig/" + sha(o), { p: [pid] });
  return { pid, secretKey: keys.sk, publishableKey: keys.pk };
}

export async function startDev({ apiPort = 4000, shopPort = 4100, minReplyMs = 700, log = console.log } = {}) {
  LIMITS.IP_PER_MIN = 10_000;                     // dev only: all traffic here comes from 127.0.0.1
  LIMITS.MIN_REPLY_MS = minReplyMs;
  const store = memStore();
  let hookTarget = null;
  const deps = {
    lookup: async (host) => [{ address: host === HOOK_HOST ? "93.184.216.34" : "10.255.255.1", family: 4 }],
    fetch: async (url, init) => {
      const u = new URL(url);
      if (u.hostname !== HOOK_HOST || !hookTarget) throw new Error("dev server: webhook host not routed");
      return fetch(hookTarget + u.pathname + u.search, init);
    },
  };
  const api = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url, "http://" + (req.headers.host || "localhost"));
      if (url.pathname === "/") { res.writeHead(302, { location: "/pinveil/" }); return void res.end(); }
      if (!url.pathname.startsWith("/pinveil/api/v1/")) return serveStatic(req, res);
      const headers = new Headers();
      for (const [k, v] of Object.entries(req.headers)) if (!["connection", "keep-alive", "transfer-encoding", "content-length"].includes(k)) headers.set(k, Array.isArray(v) ? v.join(", ") : v);
      const body = req.method === "GET" || req.method === "HEAD" ? undefined : await readAll(req, 64 * 1024);
      const r = await handle(new Request(url, { method: req.method, headers, body }), { ip: req.socket.remoteAddress || "?", store, secret: DEV_SECRET,
        now: Date.now(), deps, waitUntil: (p) => { Promise.resolve(p).catch(() => {}); } });
      const out = {};
      r.headers.forEach((v, k) => { if (k !== "set-cookie") out[k] = v; });
      const cookies = r.headers.getSetCookie();
      if (cookies.length) out["set-cookie"] = cookies;
      res.writeHead(r.status, out).end(Buffer.from(await r.arrayBuffer()));
    } catch (e) {
      res.writeHead(500, { "content-type": "text/plain" }).end("dev server error");
    }
  });
  const ap = await listen(api, apiPort), apiOrigin = `http://localhost:${ap}`, apiBase = apiOrigin + "/pinveil/api/v1";
  // The shop's production origin goes on the allowed list; http://localhost on any port is allowed for TEST keys by the API.
  const project = await seedProject(store, ["https://shop.example.com"]);
  const shop = createShop({ env: { PINVEIL_SECRET_KEY: project.secretKey, PINVEIL_WEBHOOK_SECRET: process.env.PINVEIL_WEBHOOK_SECRET }, apiBase });
  const sp = await listen(shop.server, shopPort), shopOrigin = `http://localhost:${sp}`;
  hookTarget = shopOrigin;
  log(`PinVeil dev server (fake secret, in-memory store; nothing leaves this machine)
  Site, dashboard, docs:  ${apiOrigin}/pinveil/
  API:                    ${apiBase}
  Sample shop (kiosk):    ${shopOrigin}/
  Test project ${project.pid}: secret key ${project.secretKey} (local test key, made at start)
  Webhooks: set https://${HOOK_HOST}/webhook in the dashboard; they are delivered to the shop's /webhook.`);
  return {
    apiOrigin, apiBase, shopOrigin, store, shop, ...project,
    // The shop reads its webhook secret from this env object on each request.
    setWebhookSecret: (s) => { shop.env.PINVEIL_WEBHOOK_SECRET = s; },
    close: () => Promise.all([api, shop.server].map((s) => new Promise((ok) => { s.closeAllConnections(); s.close(ok); }))),
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const dev = await startDev({ apiPort: Number(process.env.PORT || 4000), shopPort: Number(process.env.SHOP_PORT || 4100) });
  // A demo customer, enrolled by the "merchant" through the API with the node kit, so the kiosk works at once.
  await new PinVeil(dev.secretKey, { apiBase: dev.apiBase }).accounts.set("cust_42", "4821");
  console.log("  Demo customer: cust_42, PIN 4821 (try all three ways to type it at the kiosk).");
}
