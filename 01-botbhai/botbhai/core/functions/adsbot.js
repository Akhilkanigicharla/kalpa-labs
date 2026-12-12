/*
 * Meta ads bot — runs every morning (netlify.toml schedule). For each client with an ad account:
 * pulls yesterday's per-ad results from the Marketing API, judges each ad against the setup's target
 * cost-per-lead, pauses losers if the client allowed autopilot (never more than half the ads a day), and WhatsApps
 * the owner a report. On Mondays it also sends every owner a 7-day lead summary with the WhatsApp cost (A287),
 * and on the 1st of each month last month's ROI report (bookings, revenue estimate, message cost).
 */
const L = require("./_lib.js");
const { db, dbAll, graph, sendTemplate, sendText, templatesFor, clientToken } = require("./_lib.js");
const { judgeAds, capPauses, adsReport, weeklySummary } = require("../automations.js");
const Cost = require("../costmeter.js");
const { SETUPS } = require("../../setups/index.js");
const ADS = { salon: require("../../setups/salon/ads.config.json"), realestate: require("../../setups/realestate/ads.config.json"), gym: require("../../setups/gym/ads.config.json"), examkits: require("../../setups/examkits/ads.config.json") };

// Owner reports (IST): Mondays the 7-day lead summary + WhatsApp cost (A287); the 1st of each month last month's ROI.
async function ownerReports(nowMs) {
  const ist = new Date(nowMs + 330 * 60000), monday = ist.getUTCDay() === 1, first = ist.getUTCDate() === 1;
  if (!monday && !first) return;
  const month = Cost.prevMonthIst(nowMs);
  for (const c of await dbAll("clients?active=eq.true&phone_number_id=not.is.null&owner_whatsapp=not.is.null&select=*")) {
    try {
      const cfg = Object.assign({}, (SETUPS[c.niche] || {}), c.config || {}), name = cfg.business || c.name;
      const since = new Date(Math.min(nowMs - 8 * 864e5, Date.parse(month + "-01T00:00:00+05:30"))).toISOString();
      const charges = await dbAll(`wa_charges?client_id=eq.${c.id}&at=gte.${L.enc(since)}&select=wamid,category,billable,at&order=wamid.asc`);
      const texts = [];
      if (monday) {
        const leads = await db(`leads?client_id=eq.${c.id}&select=score,status,source,created_at,updated_at&order=updated_at.desc&limit=2000`);
        texts.push(weeklySummary(name, leads, nowMs) + "\n" + Cost.weeklyCostLine(charges, nowMs));
      }
      if (first) {
        const bookings = await dbAll(`bookings?client_id=eq.${c.id}&date_iso=gte.${month}-01&date_iso=lt.${ist.toISOString().slice(0, 7)}-01&select=id,service,status,date_iso`);
        texts.push(Cost.monthlyRoi({ business: name, month, bookings, charges, catalog: cfg.catalog, avgTicket: Number(cfg.avg_ticket) || 0 }).text);
      }
      for (const text of texts) await sendText(c.phone_number_id, c.owner_whatsapp, text).catch(() => sendTemplate(c.phone_number_id, c.owner_whatsapp, templatesFor(c.niche).owner_report, { summary: text.split("\n")[1] }));
    } catch (e) { console.error("owner report", c.name, e.message); await L.opsAlert("adsweekly", e); }
  }
}

exports.handler = async () => {
  await ownerReports(Date.now());
  const clients = await dbAll("clients?active=eq.true&meta_ad_account_id=not.is.null&select=*");
  for (const c of clients) {
    try {
      const adsToken = await clientToken(c.id, "meta_ads");
      if (!adsToken) continue;
      const rules = Object.assign({}, ADS[c.niche].rules, (c.config || {}).ads_rules);
      const ins = await graph(`act_${c.meta_ad_account_id}/insights?level=ad&date_preset=yesterday&fields=ad_id,ad_name,spend,impressions,clicks,actions&limit=200`, { token: adsToken });
      const verdicts = capPauses(judgeAds(ins.data || [], rules));
      const autopilot = !!(c.config || {}).ads_autopilot;
      if (autopilot) for (const v of verdicts.filter((x) => x.verdict === "pause")) await graph(v.ad_id, { method: "POST", token: adsToken, body: { status: "PAUSED" } });
      await db("ad_stats", { method: "POST", prefer: "return=minimal", body: verdicts.map((v) => ({ client_id: c.id, day: new Date(Date.now() - 864e5).toISOString().slice(0, 10), ad_id: v.ad_id, ad_name: v.ad_name, spend: v.spend, leads: v.leads, cpl: v.cpl, verdict: v.verdict })) });
      const report = adsReport((c.config || {}).business || c.name, verdicts, autopilot);
      if (c.owner_whatsapp) {
        // inside 24h window a plain text works; otherwise use the approved owner_report utility template
        await sendText(c.phone_number_id, c.owner_whatsapp, report).catch(() => sendTemplate(c.phone_number_id, c.owner_whatsapp, templatesFor(c.niche).owner_report, { summary: report.split("\n")[1] }));
      }
    } catch (e) { console.error("adsbot", c.name, e.message); await L.opsAlert("adsbot", e); }
  }
  return { statusCode: 200, body: "ok" };
};
exports._ownerReports = ownerReports;
