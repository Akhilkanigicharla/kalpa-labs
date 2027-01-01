// The Map Story order path on this computer, for test_mapstory_order.py: the real pages and the real server code
// (brief, checkout, claim, link, status, change, video, restore). Only Razorpay and Netlify Blobs are faked. No network.
// Run: node 00-hq/site/tests/mapstory_order_server.mjs   -> prints its port on the first line
import { createHmac } from "node:crypto";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import { checkUnlock, createOrder, payPage, restoreUnlock, verifyPayment } from "../netlify/functions/_apps/pay-core.mjs";
import { endSale } from "../netlify/functions/_apps/sales.mjs";
import { askChange, claimBrief, linkAgain, orderStatus, saveBrief, videoFile } from "../netlify/functions/_mapstory/core.mjs";

const SITE = fileURLToPath(new URL("..", import.meta.url));
const env = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: "u".repeat(40) };
const CSP = /for = "\/map-story\/\*"[\s\S]*?Content-Security-Policy = "([^"]+)"/.exec(await readFile(join(SITE, "netlify.toml"), "utf8"))[1];
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2" };

function memStore() {
  const m = new Map(); let n = 0;
  const as = (v, type) => (type === "json" ? JSON.parse(v) : type === "stream" ? new Blob([v]).stream() : v);
  return {
    async get(k, o = {}) { return m.has(k) ? as(m.get(k).v, o.type) : null; },
    async getWithMetadata(k, o = {}) { return m.has(k) ? { data: as(m.get(k).v, o.type), etag: m.get(k).etag, metadata: {} } : null; },
    async set(k, v, o = {}) {
      if (o.onlyIfNew && m.has(k) || o.onlyIfMatch && m.get(k)?.etag !== o.onlyIfMatch) return { modified: false };
      m.set(k, { v, etag: String(++n) }); return { modified: true };
    },
    async setJSON(k, v, o) { return this.set(k, JSON.stringify(v), o); },
  };
}
const store = memStore(), salesStore = memStore();

const orders = new Map(), payments = new Map();   // Razorpay's side
async function razorpay(url, o = {}) {
  const [, what, id] = /\/v1\/(orders|payments)\/?(\w*)$/.exec(url) || [];
  if (what === "orders" && o.method === "POST") {
    const r = { ...JSON.parse(o.body), id: `order_TEST${String(orders.size + 1).padStart(4, "0")}` };
    orders.set(r.id, r); return Response.json(r);
  }
  const r = (what === "orders" ? orders : payments).get(id);
  return r ? Response.json(r) : Response.json({}, { status: 404 });
}

let busy = 0, visitor = 0;   // "busy" answers left to give; each request is a new visitor, so the limits never mix into the steps
const test = {
  // the buyer pays in Razorpay's window: what Razorpay would hand to the page
  pay({ order_id }) {
    const o = orders.get(order_id), id = `pay_TEST${String(payments.size + 1).padStart(4, "0")}`;
    payments.set(id, { id, order_id, status: "captured", amount: o.amount, currency: o.currency, amount_refunded: 0, created_at: Math.floor(Date.now() / 1000) });
    return { razorpay_order_id: order_id, razorpay_payment_id: id,
      razorpay_signature: createHmac("sha256", env.RAZORPAY_KEY_SECRET).update(`${order_id}|${id}`).digest("hex") };
  },
  async worker({ pid, ...change }) {   // the video worker's part, as worker.py writes it
    const key = `order:${pid}`;
    if (change.video_key) await store.set(change.video_key, "MP4DATA");
    await store.setJSON(key, { ...await store.get(key, { type: "json" }), ...change }); return {};
  },
  async order({ pid }) { return store.get(`order:${pid}`, { type: "json" }); },
  async refund({ pid }) { payments.get(pid).amount_refunded = payments.get(pid).amount; return endSale({ pid, state: "refunded", provider: "razorpay" }, { store: salesStore, env }); },
  busy({ times }) { busy = times; return {}; },
};
const app = { env, store: salesStore, fetchImpl: razorpay }, ms = { env, store, salesStore, fetchImpl: razorpay };
const API = {
  "/apps/api/order": (r, ip) => createOrder(r, { ...app, ip }), "/apps/api/verify": (r, ip) => verifyPayment(r, { ...app, ip }),
  "/apps/api/unlock": (r, ip) => checkUnlock(r, { ...app, ip }), "/apps/api/restore": (r, ip) => restoreUnlock(r, { ...app, ip }),
  "/map-story/api/brief": (r, ip) => saveBrief(r, { ...ms, ip }), "/map-story/api/claim": (r, ip) => claimBrief(r, { ...ms, ip }),
  "/map-story/api/link": (r, ip) => linkAgain(r, { ...ms, ip }), "/map-story/api/status": (r, ip) => orderStatus(r, { ...ms, ip }),
  "/map-story/api/video": (r, ip) => videoFile(r, { ...ms, ip }), "/map-story/api/revise": (r, ip) => askChange(r, { ...ms, ip }),
};

async function answer(req) {
  const url = new URL(req.url), ip = `10.1.${++visitor >> 8}.${visitor & 255}`;
  if (url.pathname.startsWith("/test/")) return Response.json(await test[url.pathname.slice(6)](await req.json()) ?? null);
  if (url.pathname in API) return busy > 0 ? (busy--, Response.json({ error: "Too many checks. Please wait a minute." }, { status: 429 })) : API[url.pathname](req, ip);
  const pay = /^\/apps\/pay\/([\w-]+)\/$/.exec(url.pathname);
  if (pay) return payPage(pay[1], { env, ip, country: "IN" });
  const file = normalize(join(SITE, url.pathname.endsWith("/") ? url.pathname + "index.html" : url.pathname));
  if (!file.startsWith(SITE)) return new Response("", { status: 404 });
  const body = await readFile(file).catch(() => null);
  return new Response(body, { status: body ? 200 : 404, headers: { "content-type": TYPES[extname(file)] || "application/octet-stream",
    ...(url.pathname.startsWith("/map-story/") ? { "content-security-policy": CSP } : {}) } });
}

const server = createServer(async (q, s) => {
  const chunks = []; for await (const c of q) chunks.push(c);
  const r = await answer(new Request(`http://127.0.0.1${q.url}`, { method: q.method, headers: q.headers, body: chunks.length ? Buffer.concat(chunks) : undefined }))
    .catch((e) => { console.error(e); return new Response("", { status: 500 }); });
  s.writeHead(r.status, Object.fromEntries(r.headers)); s.end(Buffer.from(await r.arrayBuffer()));
});
server.listen(0, "127.0.0.1", () => console.log(server.address().port));
