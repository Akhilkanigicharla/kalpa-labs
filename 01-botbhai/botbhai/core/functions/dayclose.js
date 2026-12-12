/*
 * Close-the-day agent (M10) — runs at 9 PM IST. Sends each owner today's numbered list of confirmed visits.
 * The owner replies on WhatsApp ("all done", "all done except 3", "no show 2"); whatsapp.js applies it to
 * bookings.status (completed / no_show). Review asks and referral invites go only to completed visits, so a
 * day nobody marks gets no review asks at all (safe default).
 * Manual run for a past day: /.netlify/functions/dayclose?date=2026-10-12
 */
const { BotBhai } = require("../../setups/index.js");
const L = require("./_lib.js");
const Push = require("./push.js");
const { dayCloseList, ownerNudges } = require("../automations.js");
const RE = require("../realestate.js"); // A101: real-estate owners also get today's numbers
const { load: loadRealEstate } = require("./morning.js");

exports.handler = async (event) => {
  const q = (event && event.queryStringParameters) || {};
  const day = /^\d{4}-\d{2}-\d{2}$/.test(q.date || "") ? q.date : L.istTodayIso();
  let lists = 0;
  const clients = await L.dbAll("clients?active=eq.true&phone_number_id=not.is.null&owner_whatsapp=not.is.null&select=*");
  for (const c of clients) {
    try {
      const rows = await L.db(`bookings?client_id=eq.${c.id}&date_iso=eq.${day}&status=eq.confirmed&select=id,name,service,slot&limit=500`);
      const list = dayCloseList(rows, day);
      let numbers = ""; // A101: a failure here never blocks the list
      if (c.niche === "realestate") {
        try { numbers = RE.dayBlock(RE.dayStats(await loadRealEstate(c.id, day, true), day)); }
        catch (e) { console.error("re-numbers", c.id, e.message); await L.logError(c.id, "re-numbers", e); await L.opsAlert("re-numbers", e); }
      }
      if (!list) { // no visits to mark today: still send the numbers, nothing to reply to
        if (numbers) try { await L.sendText(c.phone_number_id, c.owner_whatsapp, numbers); lists++; } catch (e) { console.error("re-numbers send", c.id, e.message); }
        continue;
      }
      let nudges = ""; // A80: a few lines for the owner; a failure here never blocks the list
      try {
        const from = new Date(Date.parse(day + "T00:00:00Z") - 90 * 864e5).toISOString().slice(0, 10);
        nudges = ownerNudges(await L.db(`bookings?client_id=eq.${c.id}&date_iso=gte.${from}&select=contact,name,date_iso,status,confirmed_at&limit=5000`), day);
      } catch (e) { console.error("nudges", c.id, e.message); await L.logError(c.id, "nudges", e); await L.opsAlert("nudges", e); }
      let shown = true;
      try { await L.sendText(c.phone_number_id, c.owner_whatsapp, list.text + (nudges ? "\n\n" + nudges : "") + (numbers ? "\n\n" + numbers : "")); }
      catch (e) { // outside the 24 h window: the approved utility template, then the list arrives once they reply
        shown = false;
        const tpl = L.templatesFor(c.niche).owner_report;
        if (tpl) await L.sendTemplate(c.phone_number_id, c.owner_whatsapp, tpl, { summary: `${rows.length} visits today. Reply to mark who came` });
      }
      const [sess] = await L.db(`sessions?client_id=eq.${c.id}&contact=eq.${L.enc(c.owner_whatsapp)}&select=state&limit=1`);
      const state = Object.assign({}, sess ? sess.state : BotBhai.newState(), { dayclose: { date_iso: day, ids: list.ids, text: list.text, shown } });
      await L.db("sessions?on_conflict=client_id,contact", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: { client_id: c.id, contact: c.owner_whatsapp, state, updated_at: new Date().toISOString() } });
      lists++;
    } catch (e) { console.error("dayclose", c.id, e.message); await L.logError(c.id, "dayclose", e); await L.opsAlert("dayclose", e); }
  }
  let pushes = 0; // A134: the day's summary on the owner app (also for salons without WhatsApp, e.g. the Telegram pilot)
  try { pushes = await Push.daySummaries(day); } catch (e) { console.error("summary push", e.message); }
  return { statusCode: 200, body: `lists sent ${lists}` + (pushes ? `, summary pushes ${pushes}` : "") };
};
