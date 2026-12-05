/*
 * A287 · WhatsApp message cost meter + monthly ROI report for the shop owner.
 * Meta's delivery webhooks carry a `pricing` object (category, billable, type) for every message we send, so we
 * record that per message (no phone number, no text: DPDP data minimisation) and price it with Meta's rate card.
 * Free entry point windows and the 1,000 free service messages a month arrive as billable:false, so they cost ₹0.
 * Volume-tier discounts (utility/authentication, big senders only) are ignored, so the meter is a safe upper bound.
 */
const RATES = {
  // Meta "Cost per message in INR", market India, effective 1 Oct 2026; fetched 6 Dec 2026 from the INR list-rates
  // file linked on the page below, cross-checked with msg91.com/in/pricing/whatsapp. Rates exclude GST.
  source: "https://developers.facebook.com/docs/whatsapp/pricing",
  effective: "2026-10-01",
  inr: { marketing: 0.8631, utility: 0.115, authentication: 0.115, service: 0.115 },
};
const CATS = Object.keys(RATES.inr);
const r2 = (x) => Math.round(x * 100) / 100;
const inr = (x, dp = 0) => "₹" + Number(x).toLocaleString("en-IN", { minimumFractionDigits: dp, maximumFractionDigits: dp });

// Meta status webhook entry → row for the wa_charges table, or null when it isn't a priced delivery.
function chargeFromStatus(s, clientId) {
  if (!s || typeof s.id !== "string" || !s.id || !s.pricing || typeof s.pricing !== "object") return null;
  if (s.status !== "delivered" && s.status !== "read") return null; // Meta charges delivered messages
  const p = s.pricing, cat = String(p.category || "").toLowerCase();
  const sec = Number(s.timestamp);
  return {
    wamid: s.id.slice(0, 128), client_id: clientId,
    category: CATS.includes(cat) ? cat : "other",
    type: typeof p.type === "string" ? p.type.slice(0, 40) : "",
    billable: p.billable === true,
    at: new Date(Number.isFinite(sec) && sec > 0 ? sec * 1000 : Date.now()).toISOString(),
  };
}

function costOf(rows, rates = RATES.inr) {
  const by = {}; for (const c of CATS) by[c] = { count: 0, paid: 0, rupees: 0 };
  let free = 0, total = 0;
  for (const r of rows || []) {
    if (!r || !by[r.category]) continue;
    const b = by[r.category]; b.count++;
    if (r.billable === true) { b.paid++; b.rupees += rates[r.category]; total += rates[r.category]; } else free++;
  }
  for (const c of CATS) by[c].rupees = r2(by[c].rupees);
  return { by, free, total: r2(total) };
}

function weeklyCostLine(rows, nowMs) {
  const week = (rows || []).filter((r) => r && nowMs - Date.parse(r.at) <= 7 * 864e5 && Date.parse(r.at) <= nowMs);
  const c = costOf(week);
  const parts = CATS.filter((k) => c.by[k].paid).map((k) => `${k} ${c.by[k].paid}`);
  if (!parts.length) return `💬 WhatsApp cost, last 7 days: ${inr(c.total, 2)} (no paid messages)`;
  return `💬 WhatsApp cost, last 7 days: ${inr(c.total, 2)} before GST (paid: ${parts.join(", ")}; ${c.free} free)`;
}

// "₹1,200" → 1200, "from ₹15,000" → 15000 (minimum price), junk → null
function priceOf(s) {
  const m = String(s == null ? "" : s).slice(-200).replace(/,/g, "").match(/\d+(\.\d+)?/);
  return m ? Number(m[0]) : null;
}

const COUNTED = new Set(["confirmed", "completed"]); // cancelled, no_show and rescheduled (re-booked as a new row) don't count
function monthlyRoi({ business, month, bookings, charges, catalog, avgTicket }) {
  const prices = new Map();
  for (const it of catalog || []) {
    const p = priceOf(it && it.price); if (p == null) continue;
    for (const name of [it.name, ...(it.aliases || [])]) if (name) prices.set(String(name).trim().toLowerCase(), p);
  }
  let booked = 0, revenue = 0, unpriced = 0;
  for (const b of bookings || []) {
    if (!b || !COUNTED.has(b.status) || String(b.date_iso || "").slice(0, 7) !== month) continue;
    booked++;
    const p = prices.get(String(b.service || "").trim().toLowerCase()) ?? (avgTicket > 0 ? avgTicket : null);
    if (p == null) unpriced++; else revenue += p;
  }
  const inMonth = (charges || []).filter((r) => r && String(r.at || "").slice(0, 7) === month);
  const c = costOf(inMonth), cost = c.total;
  const roi = cost > 0 ? Math.round(revenue / cost) : null;
  const [y, m] = month.split("-").map(Number);
  const label = new Date(Date.UTC(y || 2000, (m || 1) - 1, 1)).toLocaleString("en-IN", { month: "long", year: "numeric", timeZone: "UTC" });
  const name = String(business || "Your business").slice(0, 80);
  const lines = [
    `📊 ${name} — ${label}`,
    `Bookings: ${booked}${unpriced ? ` (${unpriced} booking${unpriced > 1 ? "s" : ""} had no price)` : ""}`,
    `Revenue estimate: ${inr(revenue)} (price list × bookings)`,
    `WhatsApp cost: ${inr(cost, 2)} before GST (${c.free} free messages)`,
    roi ? `Every ₹1 on WhatsApp brought about ₹${roi.toLocaleString("en-IN")} of bookings` : "No paid WhatsApp messages this month",
  ];
  return { booked, unpriced, revenue, cost, roi, text: lines.join("\n") };
}

// Month before the current IST month, "YYYY-MM"
function prevMonthIst(nowMs) {
  const d = new Date(nowMs + 330 * 60000); d.setUTCDate(1); d.setUTCMonth(d.getUTCMonth() - 1);
  return d.toISOString().slice(0, 7);
}

module.exports = { RATES, chargeFromStatus, costOf, weeklyCostLine, priceOf, monthlyRoi, prevMonthIst };
