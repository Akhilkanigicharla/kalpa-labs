#!/usr/bin/env node
// Checkout drop-off (23 Dec 2026, from Akhil's reel "5 Claude connectors": PostHog "shows where your site loses customers").
// Kalpa's pages promise no analytics and no cookies (privacy.html, cookies.html), so this answers the same question from
// records that already exist: every buy button makes a Razorpay order first, and Razorpay keeps its state.
//   created   = the buyer opened checkout and closed it without trying to pay  (lost before paying)
//   attempted = the buyer tried to pay and it failed                           (lost at the payment step)
//   paid      = money arrived (refunded orders are counted apart)
// Read-only: GET /v1/orders only. Never prints an email, a name, a phone, an order ID or a payment ID.
// Orders whose notes email is at example.com/.org/.net, or whose receipt says "test", are counted as tests, not buyers.
//
// Usage: RAZORPAY_KEY_ID=... RAZORPAY_KEY_SECRET=... node 00-hq/tools/checkout_dropoff.mjs [--days 30] [--fixture f.json]
// Output (stdout, one JSON object): {ok, read_at, days, items: {<item>: {created, attempted, paid, refunded, tests}}, total, error}
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const API = "https://api.razorpay.com/v1";
const PAGE = 100, MAX_PAGES = 20; // 2,000 orders a run is far above today's volume; the cap stops a runaway loop

export function itemOf(o) {
  const n = (o && o.notes) || {};
  const raw = n.item || n.kit || String((o && o.receipt) || "").split("-").slice(0, -1).join("-") || "unknown";
  return String(raw).toLowerCase().replace(/[^a-z0-9-]/g, "").slice(0, 40) || "unknown";
}

export function isTest(o) {
  const n = (o && o.notes) || {};
  const mail = String(n.email || "").toLowerCase();
  return /@example\.(com|org|net)$/.test(mail) || /(^|-)test(-|$)/.test(String((o && o.receipt) || "").toLowerCase());
}

export function stateOf(o) {
  const pays = (o && o.payments && Array.isArray(o.payments.items)) ? o.payments.items : [];
  if (pays.some((p) => p && p.status === "refunded")) return "refunded";
  if (o && o.status === "paid") return "paid";
  if (o && (o.status === "attempted" || (Number(o.attempts) || 0) > 0)) return "attempted";
  return "created";
}

const blank = () => ({ created: 0, attempted: 0, paid: 0, refunded: 0, tests: 0 });

export function summarize(orders) {
  const items = {}, total = blank();
  for (const o of orders || []) {
    const k = itemOf(o), row = (items[k] ||= blank());
    if (isTest(o)) { row.tests++; total.tests++; continue; }
    const s = stateOf(o); row[s]++; total[s]++;
  }
  const buyers = total.created + total.attempted + total.paid + total.refunded;
  total.lost_pct = buyers ? Math.round(((total.created + total.attempted) / buyers) * 100) : null;
  return { items, total };
}

export async function readOrders({ id, secret, days, now = Date.now(), fetchImpl = fetch }) {
  const auth = "Basic " + Buffer.from(`${id}:${secret}`).toString("base64");
  const from = Math.floor(now / 1000) - days * 86400, out = [];
  for (let page = 0; page < MAX_PAGES; page++) {
    const url = `${API}/orders?count=${PAGE}&skip=${page * PAGE}&from=${from}&expand[]=payments`;
    const r = await fetchImpl(url, { headers: { authorization: auth }, signal: AbortSignal.timeout(10000) });
    if (!r.ok) throw new Error(`razorpay ${r.status}`);
    const j = await r.json();
    const got = Array.isArray(j.items) ? j.items : [];
    out.push(...got);
    if (got.length < PAGE) break;
  }
  return out;
}

export async function main(argv = process.argv.slice(2), env = process.env, fetchImpl = fetch) {
  const arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
  const days = Math.min(Math.max(Number.parseInt(arg("--days", "30"), 10) || 30, 1), 365);
  const base = { ok: false, read_at: new Date().toISOString(), days, items: {}, total: blank(), error: null };
  try {
    let orders;
    const fx = arg("--fixture", "");
    if (fx) orders = JSON.parse(readFileSync(fx, "utf8")).items || [];
    else if (env.RAZORPAY_KEY_ID && env.RAZORPAY_KEY_SECRET) orders = await readOrders({ id: env.RAZORPAY_KEY_ID, secret: env.RAZORPAY_KEY_SECRET, days, fetchImpl });
    else return { ...base, error: "no RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET (read-only key) set; nothing read" };
    return { ...base, ok: true, ...summarize(orders) };
  } catch (e) {
    return { ...base, error: String((e && e.message) || e).replace(/rzp_[A-Za-z0-9_]+/g, "rzp_***").slice(0, 200) };
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const r = await main();
  process.stdout.write(JSON.stringify(r) + "\n");
}
