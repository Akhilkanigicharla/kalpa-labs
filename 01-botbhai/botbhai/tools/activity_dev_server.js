// Test-only server for A136: functions/activity.js on the in-memory fake DB + the built owner pages (web/dist).
// Prints one JSON line { port, agent_key, dash_key } and serves until killed. Never touches a real database.
const http = require("http");
const fs = require("fs");
const path = require("path");
const DASH = "11111111-2222-3333-4444-555555555555", CID = "aaaaaaaa-0000-4000-8000-000000000001";
require("../core/functions/_fake.js")({ clients: [{ id: CID, name: "Glow Studio", niche: "salon", dashboard_token: DASH, active: true, config: {} }] });
process.env.BILLING_ADMIN_KEY = "admin-key-0123456789-0123456789-0123456789";
const F = require("../core/functions/activity.js");
const DIST = path.join(__dirname, "..", "web", "dist");
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".webmanifest": "application/manifest+json", ".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2" };

const srv = http.createServer((req, res) => {
  const u = new URL(req.url, "http://x");
  if (u.pathname === "/.netlify/functions/activity") {
    let body = ""; req.on("data", (c) => { body += c; });
    req.on("end", async () => {
      const r = await F.handler({ httpMethod: req.method, headers: req.headers, body: body || undefined, queryStringParameters: Object.fromEntries(u.searchParams) });
      res.writeHead(r.statusCode, r.headers); res.end(r.body);
    });
    return;
  }
  if (u.pathname === "/.netlify/functions/leads") { // just enough of leads.js for the dashboard to open
    const ok = req.headers.authorization === "Bearer " + DASH;
    res.writeHead(ok ? 200 : 401, { "Content-Type": "application/json" });
    return res.end(JSON.stringify(ok ? { client: { name: "Glow Studio", niche: "salon" }, today: new Date().toISOString().slice(0, 10), waiting: 0, leads: [], bookings: [], messages: [] } : {}));
  }
  if (u.pathname.startsWith("/.netlify/functions/")) { res.writeHead(404, { "Content-Type": "application/json" }); return res.end("{}"); }
  const file = path.normalize(path.join(DIST, decodeURIComponent(u.pathname === "/" ? "/index.html" : u.pathname)));
  if (!file.startsWith(DIST) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end("no"); }
  res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] || "application/octet-stream" }); fs.createReadStream(file).pipe(res);
});
srv.listen(0, "127.0.0.1", async () => {
  const r = await F.handler({ httpMethod: "POST", headers: { authorization: "Bearer " + process.env.BILLING_ADMIN_KEY }, body: JSON.stringify({ action: "agent_key", client_id: CID, agent: "social" }) });
  console.log(JSON.stringify({ port: srv.address().port, agent_key: JSON.parse(r.body).key, dash_key: DASH }));
});
