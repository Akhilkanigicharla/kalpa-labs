// Sample: a store-credit kiosk's own backend (what a developer writes to use PinVeil). Plain Node http, no framework.
// Run: PINVEIL_SECRET_KEY=pv_secret_test_… node examples/shop/server.mjs   (or `node dev/server.mjs` runs it for you)
// Env: PINVEIL_SECRET_KEY (server only), PINVEIL_API (default: PinVeil's API), PORT (default 4100),
//      PINVEIL_WEBHOOK_SECRET (pv_hook_…, only if you add a webhook in the dashboard).
import http from "node:http";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { PinVeil, verifyWebhook } from "../../packages/node/src/index.mjs";   // in your app: "@kalpalabs/pinveil-node"

const FILES = { "/": ["public/index.html", "text/html"], "/kiosk.js": ["public/kiosk.js", "text/javascript"],
  "/kiosk.css": ["public/kiosk.css", "text/css"], "/pinveil.min.js": ["../../sdk/pinveil.min.js", "text/javascript"] };

export function createShop({ env = process.env, apiBase = env.PINVEIL_API || "https://kalpalabs.dpdns.org/pinveil/api/v1" } = {}) {
  const pv = new PinVeil(env.PINVEIL_SECRET_KEY, { apiBase });
  const open = new Map();                       // session -> customer: the browser can't swap one for another
  const events = [];                            // signed webhooks we accepted (a real shop would store them)
  const csp = `default-src 'self'; img-src 'self' ${new URL(apiBase).origin}; connect-src 'self' ${new URL(apiBase).origin}; frame-ancestors 'none'; base-uri 'none'; object-src 'none'`;

  async function route(req, path, raw) {
    const method = req.method;
    if (method === "GET" && FILES[path]) return [200, FILES[path][1], await readFile(new URL(FILES[path][0], import.meta.url))];
    if (method === "POST" && path === "/webhook") {
      try { events.push(verifyWebhook(raw, req.headers["pinveil-signature"], env.PINVEIL_WEBHOOK_SECRET)); return [200, "text/plain", "ok"]; }
      catch { return [400, "text/plain", "bad signature"]; }
    }
    const b = JSON.parse(raw.toString() || "{}");
    if (method === "POST" && path === "/start") {
      try {
        const s = await pv.sessions.create({ user: String(b.customer), mode: b.mode });
        open.set(s.session, String(b.customer));
        setTimeout(() => open.delete(s.session), 600_000).unref();
        return json({ session: s.session, token: s.token, pairUrl: s.pair_url, apiBase });
      } catch (e) {
        if (e.code === "locked") return json({ error: e.retryAfterS ? `Too many wrong tries. Please wait ${e.retryAfterS} seconds, then try again.` : "This PIN is locked. Please ask staff for help." });
        return json({ error: e.status === 404 || e.status === 400 ? "We don't know that customer number." : "Can't start the keypad. Please ask staff." });
      }
    }
    if (method === "POST" && path === "/finish") {
      const customer = open.get(b.session);
      open.delete(b.session);
      if (!customer) return json({ approved: false });
      const r = await pv.verify(b.session).catch(() => null);   // the only answer we trust; read once
      return json({ approved: !!r && r.result === "match" && r.user === customer, wait_s: r ? r.retry_after_s : 0 });
    }
    return [404, "text/plain", "not found"];
  }
  const json = (o) => [200, "application/json", JSON.stringify(o)];

  const server = http.createServer(async (req, res) => {
    const chunks = []; let size = 0;
    for await (const c of req) { size += c.length; if (size > 4096) return void res.writeHead(413).end(); chunks.push(c); }
    const [status, type, body] = await route(req, new URL(req.url, "http://x").pathname, Buffer.concat(chunks))
      .catch(() => [400, "text/plain", "bad request"]);
    res.writeHead(status, { "content-type": type, "content-security-policy": csp, "x-content-type-options": "nosniff",
      "referrer-policy": "no-referrer", "x-frame-options": "DENY", "cache-control": "no-store" }).end(body);
  });
  return { server, events, env };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) createShop().server.listen(Number(process.env.PORT || 4100), "127.0.0.1");
