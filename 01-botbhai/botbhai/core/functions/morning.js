/*
 * A101: 7 AM morning list for real-estate owners: today's site visits by time (confirmed or not) and hot buyers
 * from the last 3 days with no visit booked. Sends nothing on an empty day. The 9 PM numbers block lives in
 * dayclose.js and uses load() below. Manual run for a day: /.netlify/functions/morning?date=2026-12-04
 */
const L = require("./_lib.js");
const R = require("../realestate.js");

const istStart = (iso) => new Date(Date.parse(iso + "T00:00:00+05:30")).toISOString();
const shift = (iso, k) => { const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + k); return d.toISOString().slice(0, 10); };

/** Rows the real-estate numbers need for one IST day (bounded queries, one client only). */
async function load(clientId, day, withMessages) {
  const from = shift(day, -6), dayStart = istStart(day), dayEnd = istStart(shift(day, 1));
  const [leads, byDate, madeToday, messages] = await Promise.all([
    L.db(`leads?client_id=eq.${clientId}&updated_at=gte.${istStart(from)}&select=contact,name,status,score,details,created_at,updated_at&limit=5000`),
    L.db(`bookings?client_id=eq.${clientId}&date_iso=gte.${from}&date_iso=lte.${shift(day, 60)}&select=id,contact,name,service,date_iso,slot,status,confirmed_at,created_at&limit=5000`),
    L.db(`bookings?client_id=eq.${clientId}&created_at=gte.${dayStart}&select=id,contact,name,service,date_iso,slot,status,confirmed_at,created_at&limit=2000`),
    withMessages ? L.db(`messages?client_id=eq.${clientId}&created_at=gte.${dayStart}&created_at=lte.${dayEnd}&select=contact,direction,created_at&limit=5000`) : [],
  ]);
  const seen = new Set(); const bookings = [];
  for (const b of [...(byDate || []), ...(madeToday || [])]) { const k = b.id || JSON.stringify(b); if (!seen.has(k)) { seen.add(k); bookings.push(b); } }
  return { leads: leads || [], bookings, messages: messages || [] };
}

exports.load = load;
exports.handler = async (event) => {
  const q = (event && event.queryStringParameters) || {};
  const day = /^\d{4}-\d{2}-\d{2}$/.test(q.date || "") ? q.date : L.istTodayIso();
  let sent = 0;
  const clients = await L.dbAll("clients?active=eq.true&niche=eq.realestate&phone_number_id=not.is.null&owner_whatsapp=not.is.null&select=*");
  for (const c of clients) {
    try {
      const text = R.morningList(await load(c.id, day, false), day); if (!text) continue;
      try { await L.sendText(c.phone_number_id, c.owner_whatsapp, text); }
      catch (e) { // outside the 24 h window: the approved utility template; the full list comes with the 9 PM message
        const tpl = L.templatesFor(c.niche).owner_report;
        if (!tpl) throw e;
        await L.sendTemplate(c.phone_number_id, c.owner_whatsapp, tpl, { summary: text.split("\n")[0].replace(/^☀️ /, "") });
      }
      sent++;
    } catch (e) { console.error("morning", c.id, e.message); await L.opsAlert("morning", e); }
  }
  return { statusCode: 200, body: `morning lists sent ${sent}` };
};
