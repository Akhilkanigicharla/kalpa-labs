/*
 * A101: real-estate numbers for the owner. Pure functions (no network), used by
 * functions/dayclose.js (9 PM block under the close-the-day list) and functions/morning.js (7 AM list).
 * Inputs are rows from Supabase: leads {contact, name, status, score, details, created_at, updated_at},
 * messages {contact, direction, created_at}, bookings {contact, name, service, date_iso, slot, status, confirmed_at, created_at}.
 * Bad rows are skipped, never thrown on. Times are UTC ISO; days are IST (UTC+5:30).
 */
const { dayLabel, slotToMinutes } = require("./automations.js");
const ISO = /^\d{4}-\d{2}-\d{2}$/;
const IST_MS = 330 * 60000;
const ms = (t) => { const v = Date.parse(t); return Number.isFinite(v) ? v : null; };
const istDay = (t) => { const v = ms(t); return v == null ? null : new Date(v + IST_MS).toISOString().slice(0, 10); };
const addDays = (iso, k) => { const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + k); return d.toISOString().slice(0, 10); };
const rows = (a) => (Array.isArray(a) ? a.filter((r) => r && typeof r === "object") : []);
const cut = (s, n = 40) => { const c = Array.from(String(s).replace(/\s+/g, " ").trim()); return c.length > n ? c.slice(0, n - 1).join("") + "…" : c.join(""); };
const listingOf = (lead, booking) => {
  const d = (lead && lead.details) || {};
  if (d.service) return cut(d.service);
  if (d.listing) return cut(d.listing);
  if (d.area) return "Area: " + cut(d.area, 30);
  return booking && booking.service && !/BHK|plot/i.test(booking.service) ? cut(booking.service) : "";
};
const dur = (sec) => (sec < 60 ? `${sec} sec` : sec < 3600 ? `${Math.round(sec / 60)} min` : `${Math.round(sec / 360) / 10} h`);
const median = (xs) => { const s = xs.slice().sort((a, b) => a - b), m = s.length >> 1; return s.length % 2 ? s[m] : Math.round((s[m - 1] + s[m]) / 2); };
const names = (rs) => { const ns = rs.map((r) => cut(r.name || "", 24) || "Buyer"); return ns.slice(0, 5).join(", ") + (ns.length > 5 ? ` +${ns.length - 5} more` : ""); };

/** Numbers for one IST day: new buyers per listing (today + last 7 days), first-reply speed, visits booked, show-ups. */
function dayStats(data, day) {
  if (!ISO.test(day || "")) throw new Error("day must be YYYY-MM-DD");
  const leads = rows(data && data.leads), messages = rows(data && data.messages), bookings = rows(data && data.bookings);
  const weekFrom = addDays(day, -6);
  const per = new Map(); let newToday = 0, newWeek = 0; const todays = [];
  for (const l of leads) {
    const d = istDay(l.created_at); if (!d || d < weekFrom || d > day) continue;
    const name = listingOf(l) || "Not said"; const row = per.get(name) || { name, today: 0, week: 0 };
    row.week++; newWeek++; if (d === day) { row.today++; newToday++; todays.push(l); }
    per.set(name, row);
  }
  const listings = [...per.values()].sort((a, b) => b.today - a.today || b.week - a.week || a.name.localeCompare(b.name));
  // First reply: from the buyer's first message (or the lead's arrival when we wrote first, e.g. Meta forms) to our first message after it.
  const byContact = new Map();
  for (const m of messages) { const t = ms(m.created_at); if (t == null || !m.contact) continue; (byContact.get(m.contact) || byContact.set(m.contact, []).get(m.contact)).push({ t, dir: m.direction }); }
  const secs = []; let waiting = 0;
  for (const l of todays) {
    const ms_ = byContact.get(l.contact); if (!ms_) continue; // no chat logged for this lead: not counted either way
    const ins = ms_.filter((m) => m.dir === "in").map((m) => m.t);
    const start = ins.length ? Math.min(...ins) : ms(l.created_at); if (start == null) continue;
    const outs = ms_.filter((m) => m.dir === "out" && m.t >= start).map((m) => m.t);
    if (outs.length) secs.push(Math.round((Math.min(...outs) - start) / 1000)); else waiting++;
  }
  const reply = { answered: secs.length, within60: secs.filter((x) => x <= 60).length, waiting, medianSec: secs.length ? median(secs) : null, slowestSec: secs.length ? Math.max(...secs) : null };
  const madeToday = bookings.filter((b) => istDay(b.created_at) === day && b.status !== "cancelled");
  const booked = { total: madeToday.length, forToday: madeToday.filter((b) => b.date_iso === day).length };
  const recent = bookings.filter((b) => ISO.test(b.date_iso || "") && b.date_iso >= weekFrom && b.date_iso <= day);
  const visits7 = { came: recent.filter((b) => b.status === "completed").length, noShow: recent.filter((b) => b.status === "no_show").length };
  return { day, newToday, newWeek, listings, reply, booked, visits7 };
}

/** The 9 PM block under the close-the-day list. "" when there is nothing to say. */
function dayBlock(s) {
  const out = [];
  if (s.newWeek) {
    out.push(`👥 New buyers today: ${s.newToday} (7 days: ${s.newWeek})`);
    const top = s.listings.slice(0, 5), rest = s.listings.slice(5);
    for (const l of top) out.push(`  • ${l.name}: ${l.today} today · ${l.week} in 7 days`);
    if (rest.length) out.push(`  • ${rest.length} other listings: ${rest.reduce((a, l) => a + l.today, 0)} today · ${rest.reduce((a, l) => a + l.week, 0)} in 7 days`);
  }
  const r = s.reply;
  if (r.answered) out.push(`⚡ First reply: middle ${dur(r.medianSec)} · ${r.within60} of ${r.answered} within 60 sec · slowest ${dur(r.slowestSec)}`);
  if (r.waiting) out.push(`⏳ ${r.waiting} ${r.waiting === 1 ? "buyer" : "buyers"} still waiting for a first reply`);
  if (s.booked.total) out.push(`📅 Site visits booked today: ${s.booked.total} (${s.booked.forToday} for today)`);
  const v = s.visits7, seen = v.came + v.noShow;
  if (seen) out.push(`🚶 Last 7 days: ${v.came} came, ${v.noShow} no-show (show-up ${Math.round((100 * v.came) / seen)}%, target 45%+)`);
  return out.length ? "🏠 Today's numbers\n" + out.join("\n") : "";
}

/** The 7 AM list: today's site visits by time (confirmed or not) + hot buyers from the last 3 days with no visit booked. "" when empty. */
function morningList(data, day) {
  if (!ISO.test(day || "")) throw new Error("day must be YYYY-MM-DD");
  const leads = rows(data && data.leads), bookings = rows(data && data.bookings);
  const leadOf = new Map(leads.filter((l) => l.contact).map((l) => [l.contact, l]));
  const today = bookings.filter((b) => b.date_iso === day && b.status === "confirmed")
    .sort((a, b) => (slotToMinutes(a.slot) ?? 9999) - (slotToMinutes(b.slot) ?? 9999));
  const ahead = new Set(bookings.filter((b) => ISO.test(b.date_iso || "") && b.date_iso >= day && b.status === "confirmed").map((b) => b.contact));
  const since = addDays(day, -3);
  const hot = leads.filter((l) => l.score === "hot" && !["booked", "won", "lost", "opted_out"].includes(l.status) && !ahead.has(l.contact)
    && (istDay(l.updated_at || l.created_at) || "") >= since);
  if (!today.length && !hot.length) return "";
  const lines = today.map((b, i) => {
    const where = listingOf(leadOf.get(b.contact), b);
    return `${i + 1}. ${cut(b.slot || "", 12)} · ${cut(b.name || "", 24) || "Buyer"}${where ? " · " + where : ""} · ${b.confirmed_at ? "✅ confirmed" : "⏳ not confirmed yet"}`;
  });
  const head = today.length ? `☀️ Good morning! Site visits today (${dayLabel(day)}): ${today.length}` : `☀️ Good morning! No site visits today (${dayLabel(day)}).`;
  return [head, ...lines, ...(hot.length ? ["", `📞 Hot buyers with no visit booked: ${names(hot)}`] : [])].join("\n");
}

module.exports = { dayStats, dayBlock, morningList, istDay };
