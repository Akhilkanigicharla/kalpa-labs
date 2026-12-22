#!/usr/bin/env node
// Money autopilot (19 Dec 2026, Akhil: "company run its self with all the agents even your tokens are out ... only goal to
// earn money"): one read-only list of every real sale, taken from the records the checkout functions already write in
// Netlify Blobs. The daily CEO job (ceo_autopilot.py) reads this list; nothing here changes, refunds or sends anything.
//
//   kit-webhook   sale:<pay_id>  {kit, sale: true|false, at, mail}           exam kits (Razorpay), price from _kits/catalog.json
//   app-sales     sale:<pid>     {item, provider, amount, currency, at, state} apps + QR stand (Razorpay, PayPal)
//   tlb-licences  pay:<id>       {lic, state, at}  + lic:<id> {kind}          Tab Lifeboat (week / month / lifetime)
//
// Output (stdout, one JSON object): {ok, read_at, sales: [{at, world, item, provider, amount, currency, state}], errors}
// Never prints an email, a name, a licence key or a payment ID; the payment company keeps those.
// Usage: NETLIFY_AUTH_TOKEN=... NETLIFY_SITE_ID=... node 00-hq/tools/sales_ledger.mjs [--fixture file.json]
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const FN = join(HERE, "../site/netlify/functions");
const KITS = JSON.parse(readFileSync(join(FN, "_kits/catalog.json"), "utf8")).items || {};
// Tab Lifeboat prices Akhil said yes to on 22 Dec 2026 ($4 a month, $36 a year, $19 lifetime; weekly dropped), in cents.
export const TLB_PRICE = { month: 400, year: 3600, lifetime: 1900 };

export function kitSale(rec) {
  if (!rec || rec.sale !== true || !rec.kit) return null;
  const k = KITS[rec.kit];
  return { at: rec.at || null, world: "b3", item: rec.kit, provider: "razorpay", amount: k ? k.paise : null, currency: "INR", state: "paid" };
}

export function appSale(rec) {
  if (!rec || !rec.item) return null;
  const world = rec.item === "qr-stand" ? "b8" : "b2";
  return { at: rec.at || null, world, item: rec.item, provider: rec.provider || null, amount: Number.isInteger(rec.amount) ? rec.amount : null,
    currency: rec.currency || null, state: rec.state || "paid" };
}

export function tlbSale(pay, lic) {
  if (!pay || pay.state !== "paid") return null;
  const kind = lic && TLB_PRICE[lic.kind] !== undefined ? lic.kind : null;
  const state = lic && lic.status === "revoked" ? "refunded" : "paid";
  return { at: typeof pay.at === "number" ? new Date(pay.at).toISOString() : pay.at || null, world: "b4", item: `tab-lifeboat-${kind || "plan"}`,
    provider: "dodo", amount: kind ? TLB_PRICE[kind] : null, currency: "USD", state };
}

async function listAll(store, prefix) {
  const out = [];
  const r = await store.list({ prefix });
  for (const b of r.blobs || []) out.push(b.key);
  return out;
}

async function readStores(siteID, token) {
  const { getStore } = await import("@netlify/blobs");
  const sales = [], errors = [];
  const open = (name) => getStore({ name, siteID, token, consistency: "strong" });
  const take = async (name, fn) => {
    try { await fn(open(name)); } catch (e) { errors.push(`${name}: ${String(e && e.message || e).replace(/[A-Za-z0-9_-]{30,}/g, "…").slice(0, 120)}`); }
  };
  await take("kit-webhook", async (s) => {
    for (const k of await listAll(s, "sale:")) { const x = kitSale(await s.get(k, { type: "json" })); if (x) sales.push(x); }
  });
  await take("app-sales", async (s) => {
    for (const k of await listAll(s, "sale:")) { const x = appSale(await s.get(k, { type: "json" })); if (x) sales.push(x); }
  });
  await take("tlb-licences", async (s) => {
    for (const k of await listAll(s, "pay:")) {
      const pay = await s.get(k, { type: "json" });
      const lic = pay && pay.lic ? await s.get(`lic:${pay.lic}`, { type: "json" }) : null;
      const x = tlbSale(pay, lic); if (x) sales.push(x);
    }
  });
  return { sales, errors };
}

export const SITE_NAME = "kalpa-labs.netlify.app";

export async function main(argv = process.argv.slice(2), env = process.env, fetchImpl = fetch) {
  const read_at = new Date().toISOString();
  const fx = argv.indexOf("--fixture");
  if (fx >= 0) {   // tests and pull-request dry runs: raw store records from a file, same parsing as the live read
    const raw = JSON.parse(readFileSync(argv[fx + 1], "utf8"));
    const sales = [...(raw.kits || []).map(kitSale), ...(raw.apps || []).map(appSale), ...(raw.tlb || []).map(([p, l]) => tlbSale(p, l))].filter(Boolean);
    return { ok: true, read_at, source: "fixture", sales, errors: [] };
  }
  const token = String(env.NETLIFY_AUTH_TOKEN || "").trim();
  if (!token) return { ok: false, read_at, source: "netlify", sales: [], errors: ["NETLIFY_AUTH_TOKEN not set (GitHub secret)"] };
  let siteID = String(env.NETLIFY_SITE_ID || "").trim();
  if (!/^[0-9a-f-]{36}$/.test(siteID)) {   // a site name or nothing: ask Netlify for the site's id (same default as autopilot.py)
    try {
      const r = await fetchImpl(`https://api.netlify.com/api/v1/sites/${encodeURIComponent(siteID || SITE_NAME)}`, { headers: { Authorization: `Bearer ${token}` } });
      siteID = r.ok ? String((await r.json()).id || "") : "";
      if (!siteID) return { ok: false, read_at, source: "netlify", sales: [], errors: [`site id not found (HTTP ${r.status})`] };
    } catch (e) { return { ok: false, read_at, source: "netlify", sales: [], errors: [`site id lookup failed: ${e && e.name}`] }; }
  }
  const { sales, errors } = await readStores(siteID, token);
  return { ok: errors.length < 3, read_at, source: "netlify", sales, errors };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  main().then((r) => { process.stdout.write(JSON.stringify(r) + "\n"); }).catch((e) => {
    process.stdout.write(JSON.stringify({ ok: false, sales: [], errors: [String(e && e.message || e).slice(0, 120)] }) + "\n");
  });
}
