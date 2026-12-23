// HTTP side of the verified buyer reviews (rules in core.mjs). Stores and the payment-ID resolver are passed in, so tests
// need no network. Routes (review.mjs, reviews.mjs):
//   GET  /review/api/order?p=<payment id>&t=<token>   the buyer's form: product name + their own review (shown or not)
//   POST /review/api/save    {p, t, rating, text, name, consent, website}   create or replace (one per payment)
//   POST /review/api/delete  {p, t}                                         delete it (DPDP: same link, any time)
//   GET  /reviews/api/<family>/<item>                 public: shown reviews only, all ratings, count and average
import CATALOG from "../_kits/catalog.json" with { type: "json" };
import { limited } from "../_kits/pay-core.mjs";
import { reviewsOn, tokenOk, okProduct, cleanReview, ownReview, saveReview, deleteReview, listPublic } from "./core.mjs";

export const MAX_BODY = 8000;   // a 600-character review in \u escapes stays well under this
export const FORM_LIMIT = 20, LIST_LIMIT = 120;   // tries a minute per visitor IP (shared mobile IPs, so not lower)

const json = (status, obj, cache = "no-store") => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": cache, "x-content-type-options": "nosniff",
    "x-robots-tag": "noindex" } });

const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

// Families: each turns a payment ID into {product, name, page, test} or null. Kits read the sale record that the Razorpay
// webhook writes (_kits/webhook.mjs, Blobs store "kit-webhook", key sale:<payment id>): only a matched, captured sale counts.
export const FAMILIES = {
  kits: {
    known: (item) => own(CATALOG.items, item),
    async resolve(pid, { saleStore }) {
      if (!saleStore) return null;
      let rec = null;
      try { const v = await saleStore.get(`sale:${pid}`); rec = v ? JSON.parse(v) : null; } catch { return null; }
      if (!rec || rec.sale !== true || !own(CATALOG.items, String(rec.kit))) return null;
      const it = CATALOG.items[rec.kit];
      return { product: `kits/${rec.kit}`, name: it.name, page: it.page, test: rec.mode !== "live" };
    },
  },
};

async function resolve(pid, ctx) {
  for (const f of Object.values(FAMILIES)) { const r = await f.resolve(pid, ctx); if (r) return r; }
  return null;
}

async function body(req) {
  if (!(req.headers.get("content-type") || "").includes("application/json")) return null;
  if (Number(req.headers.get("content-length") || 0) > MAX_BODY) return null;
  const t = await req.text();
  if (t.length > MAX_BODY) return null;
  try { const v = JSON.parse(t); return v && typeof v === "object" && !Array.isArray(v) ? v : null; } catch { return null; }
}

const BAD_LINK = "This review link is not valid. Please use the link in your kit email, or write to hustlerlobo29@gmail.com.";
const log = (ev, o = {}) => console.log(JSON.stringify({ ev, ...o }));   // one JSON line, never review text or a token

export async function buyerApi(req, { env = process.env, store, saleStore, ip, now = Date.now() } = {}) {
  const raw = new URL(req.url).pathname, path = raw.endsWith("/") ? raw.slice(0, -1) : raw;
  const action = { "/review/api/order": "GET", "/review/api/save": "POST", "/review/api/delete": "POST" }[path];
  if (!action) return json(404, { error: "Not found." });
  if (req.method !== action) return json(405, { error: `Use ${action}.` });
  if (limited(ip, now, "review", FORM_LIMIT)) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  if (!reviewsOn(env) || !store) return json(503, { error: "Reviews are not open yet. Please try again later." });
  let b;
  if (action === "GET") { const u = new URL(req.url); b = { p: u.searchParams.get("p"), t: u.searchParams.get("t") }; }
  else { b = await body(req); if (!b) return json(400, { error: "Please reload the page and try again." }); }
  const pid = String(b.p || "");
  if (!tokenOk(pid, b.t, env)) return json(403, { error: BAD_LINK });
  const order = await resolve(pid, { saleStore });
  if (!order) return json(404, { error: "We could not find this order yet. Please try again later, or write to hustlerlobo29@gmail.com." });
  try {
    if (path === "/review/api/order") return json(200, { product: order.product, name: order.name, page: order.page, review: await ownReview(store, order.product, pid) });
    if (path === "/review/api/delete") {
      const had = await deleteReview(store, order.product, pid);
      log("review_deleted", { product: order.product, had });
      return json(200, { deleted: true, message: had ? "Your review is deleted." : "There was no review to delete." });
    }
    const c = cleanReview(b);
    if (!c.ok) return json(400, { error: c.error });
    const rec = await saveReview(store, order.product, pid, c.review, { now, test: order.test });
    log("review_saved", { product: order.product, rating: rec.rating, consent: rec.consent, edit: rec.at !== rec.updated });
    const shown = rec.consent && !rec.test;
    return json(200, { saved: true, shown, review: { rating: rec.rating, text: rec.text, name: rec.name, consent: rec.consent },
      message: shown ? "Thank you. Your review is saved and shown on the kit page."
        : rec.test ? "Thank you. Your review is saved. Reviews from test payments are never shown on the site."
        : "Thank you. Your review is saved. It is not shown on the site, because the box was not ticked." });
  } catch {
    log("review_store_failed", { product: order.product });
    return json(503, { error: "We could not save that just now. Please try again in a minute." });
  }
}

export async function publicApi(req, { env = process.env, store, ip, now = Date.now() } = {}) {
  if (req.method !== "GET") return json(405, { error: "Use GET." });
  if (limited(ip, now, "reviews-list", LIST_LIMIT)) return json(429, { error: "Too many tries. Please wait a minute." });
  const m = new URL(req.url).pathname.match(/^\/reviews\/api\/([^/]+)\/([^/]+)\/?$/);
  const product = m ? `${m[1]}/${m[2]}` : "";
  if (!okProduct(product) || !own(FAMILIES, m[1]) || !FAMILIES[m[1]].known(m[2])) return json(404, { error: "Unknown product." });
  if (!store) return json(200, { product, count: 0, average: null, reviews: [] }, "public, max-age=300");
  return json(200, await listPublic(store, product, env), "public, max-age=300");
}

