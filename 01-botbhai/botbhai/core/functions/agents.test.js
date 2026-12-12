// Run: node core/functions/agents.test.js — Meta lead follow-up, ads bot and reminder agents against fakes.
const assert = require("assert");
const crypto = require("crypto");
const { appointmentUtc } = require("../automations.js");
process.env.SITE_URL = "https://botbhai.example"; const { store, graph } = require("./_fake.js")({
  clients: [
    { id: "re1", name: "Skyline Homes", niche: "realestate", phone_number_id: "PN1", owner_whatsapp: "919000000001", meta_page_id: "100200300", meta_ad_account_id: "111", active: true, config: { business: "Skyline Homes Realty", voice_followup: true, ads_autopilot: true } },
    { id: "gy1", name: "IronPulse", niche: "gym", phone_number_id: "PN2", owner_whatsapp: "919000000002", active: true, config: { business: "IronPulse Fitness", address: "Madhapur" } },
    { id: "sa1", name: "Glow Studio", niche: "salon", phone_number_id: "PN3", owner_whatsapp: "919000000003", active: true, config: { business: "Glow Studio", review_link: "https://g.page/r/test" } },
  ],
  vault: [{ name: "client:re1:meta_page", secret: "pt" }, { name: "client:re1:meta_ads", secret: "at" }],
});
const sign = (b) => "sha256=" + crypto.createHmac("sha256", "appsecret").update(b).digest("hex");

(async () => {
  console.log("BotBhai agent tests");
  // 1. Meta lead → WhatsApp welcome within the same request
  graph.responses["420042"] = { ad_id: "AD9", form_id: "F1", created_time: "2026-10-12T06:00:00+0000", field_data: [
    { name: "full_name", values: ["Anil Reddy"] }, { name: "phone_number", values: ["+91 98765 43210"] }, { name: "budget", values: ["₹1Cr – ₹2Cr"] }, { name: "bhk", values: ["3 BHK"] }] };
  const body = JSON.stringify({ object: "page", entry: [{ changes: [{ field: "leadgen", value: { leadgen_id: "420042", page_id: "100200300", form_id: "F1", ad_id: "AD9" } }] }] });
  const t0 = Date.now();
  await require("./metaleads.js").handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(body) }, body });
  const lead = store.leads.find((l) => l.contact === "919876543210");
  assert.ok(lead && lead.source === "meta_ads" && lead.details.budget === "₹1Cr – ₹2Cr" && lead.details.consent === "meta_lead_form");
  const welcome = graph.sent.find((m) => m.type === "template" && m.to === "919876543210");
  assert.strictEqual(welcome.template.name, "bb_re_welcome"); assert.strictEqual(welcome.template.components[0].parameters[0].text, "Anil Reddy");
  assert.ok(graph.sent.some((m) => m.to === "919000000001" && /Meta lead: Anil Reddy/.test(m.text.body)));
  assert.strictEqual(store.jobs[0].type, "voice_call");
  console.log(`  ✓ Meta lead saved, WhatsApp welcome sent, owner alerted, voice call queued (${Date.now() - t0} ms)`);

  // 2. Ads bot pauses a bad ad and reports
  graph.responses["act_111/insights"] = { data: [
    { ad_id: "A1", ad_name: "3BHK Tellapur reel", spend: "3000", actions: [{ action_type: "lead", value: "10" }] },
    { ad_id: "A2", ad_name: "Plots carousel", spend: "2500", actions: [] }] };
  await require("./adsbot.js").handler();
  assert.ok(graph.calls.some((c) => c.path === "A2" && c.method === "POST" && c.body.status === "PAUSED" && c.auth === "Bearer at"), "ads token comes from the Vault");
  assert.ok(!graph.calls.some((c) => c.path === "A1" && c.method === "POST"));
  assert.strictEqual(store.ad_stats.length, 2);
  const rep = graph.sent.filter((m) => m.to === "919000000001").pop().text.body;
  assert.match(rep, /Spend ₹5,500 · Leads 10 · ₹550\/lead/); assert.match(rep, /Plots carousel: ⏸ paused/);
  console.log("  ✓ ads bot paused the zero-lead ad and sent the owner report");

  // 3. Reminders: booking tomorrow + gym member expiring in 7 days
  const appt = Date.now() + 24 * 3.6e6; const d = new Date(appt + 330 * 60000);
  const iso = d.toISOString().slice(0, 10); const h = d.getUTCHours(), m = d.getUTCMinutes();
  const slot = `${((h + 11) % 12) + 1}:${String(m).padStart(2, "0")} ${h >= 12 ? "PM" : "AM"}`;
  assert.ok(Math.abs(appointmentUtc(iso, slot) - appt) < 60000);
  store.leads.push({ id: "L9", client_id: "gy1", contact: "919811111111", name: "Sai", status: "booked", details: { goal: "Weight loss", date: "next monday", date_iso: iso, slot } });
  const exp = new Date(Date.now() + 330 * 60000 + 7 * 864e5).toISOString().slice(0, 10);
  store.members.push({ id: "M1", client_id: "gy1", phone: "919822222222", name: "Kiran", plan: "Quarterly plan", expires_on: exp, opted_out: false, reminders: {} });
  const r = await require("./reminders.js").handler();
  assert.strictEqual(r.body, "sent 2");
  const rem = graph.sent.find((x) => x.to === "919811111111" && x.template && x.template.name === "bb_gym_reminder_day");
  assert.ok(rem); assert.strictEqual(rem.template.components[0].parameters[0].image.link, "https://botbhai.example/cards/demo/gym-day_before.png");
  assert.ok(graph.sent.some((x) => x.to === "919822222222" && x.template.name === "bb_gym_renew_7"));
  assert.ok(store.leads.find((l) => l.id === "L9").details.reminders.day_before);
  const again = await require("./reminders.js").handler(); assert.strictEqual(again.body, "sent 0");
  console.log("  ✓ reminder agent: trial reminder + renewal sent once, not repeated");

  // 4. M10: 9 PM close-the-day list → owner replies "all done except 2" → review ask only to the one who came
  const visit = Date.now() - 24 * 3.6e6; const vd = new Date(visit + 330 * 60000);
  const vIso = vd.toISOString().slice(0, 10); const vh = vd.getUTCHours(), vm = vd.getUTCMinutes();
  const vSlot = `${((vh + 11) % 12) + 1}:${String(vm).padStart(2, "0")} ${vh >= 12 ? "PM" : "AM"}`;
  for (const [id, contact, name] of [["B1", "919833333331", "Priya"], ["B2", "919833333332", "Ravi"]]) {
    store.bookings.push({ id, client_id: "sa1", contact, name, service: "Hair spa", date_iso: vIso, slot: vSlot, status: "confirmed" });
    store.leads.push({ id: "L" + id, client_id: "sa1", contact, name, status: "booked", marketing_opt_in: true, details: { service: "Hair spa", date_iso: vIso, slot: vSlot, reminders: { day_before: "x", two_hours: "x" } } });
  }
  await require("./reminders.js").handler();
  assert.ok(!graph.sent.some((x) => x.template && x.template.name === "bb_salon_review"), "no review ask before the owner closes the day");
  const dc = await require("./dayclose.js").handler({ queryStringParameters: { date: vIso } });
  assert.strictEqual(dc.body, "lists sent 1");
  const list = graph.sent.filter((x) => x.to === "919000000003" && x.text && /Close the day/.test(x.text.body)).pop();
  assert.ok(list && /1\. .*Priya/.test(list.text.body) && /2\. .*Ravi/.test(list.text.body), JSON.stringify(list));
  assert.ok(/💡 For you:\n📅 Tomorrow has no bookings yet\./.test(list.text.body), "A80: owner nudges ride under the list: " + list.text.body);
  const ownerSession = store.sessions.find((x) => x.client_id === "sa1" && x.contact === "919000000003");
  assert.deepStrictEqual(ownerSession.state.dayclose.ids, ["B1", "B2"]);
  const ob = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "PN3" }, contacts: [{ profile: { name: "Owner" } }], messages: [{ from: "919000000003", id: "wamid.owner1", type: "text", text: { body: "all done except 2" } }] } }] }] });
  await require("./whatsapp.js").handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(ob) }, body: ob });
  assert.strictEqual(store.bookings.find((b) => b.id === "B1").status, "completed");
  assert.strictEqual(store.bookings.find((b) => b.id === "B2").status, "no_show");
  assert.ok(graph.sent.some((x) => x.to === "919000000003" && x.text && /1 done, 1 no-show/.test(x.text.body)), "owner gets a summary");
  assert.ok(!graph.sent.some((x) => x.to === "919000000003" && x.interactive), "owner's reply is not treated as a customer chat");
  assert.ok(!store.sessions.find((x) => x.contact === "919000000003").state.dayclose, "list closed after the reply");
  await require("./reminders.js").handler();
  assert.ok(graph.sent.some((x) => x.to === "919833333331" && x.template && x.template.name === "bb_salon_review"), "review ask to the one who came");
  assert.ok(!graph.sent.some((x) => x.to === "919833333332" && x.template && x.template.name === "bb_salon_review"), "no review ask to the no-show");
  console.log("  ✓ M10: 9 PM list to owner, 'all done except 2' marks completed/no-show, review ask only to the completed visit");
  // 5. A101: real-estate owner gets today's numbers at 9 PM and a 7 AM list of site visits
  const istAt = (iso, hms) => new Date(Date.parse(`${iso}T${hms}+05:30`)).toISOString();
  const rd = "2026-12-04", SKY = "Skyline Meadows, Kollur";
  store.leads.push(
    { id: "R1", client_id: "re1", contact: "919844444401", name: "Kiran", status: "booked", score: "hot", details: { service: SKY }, created_at: istAt(rd, "10:00:00"), updated_at: istAt(rd, "10:01:00") },
    { id: "R2", client_id: "re1", contact: "919844444402", name: "Meena", status: "new", score: "hot", details: { area: "Kompally" }, created_at: istAt(rd, "12:00:00"), updated_at: istAt(rd, "12:00:00") },
    { id: "R3", client_id: "sa1", contact: "919844444403", name: "Other shop", status: "new", score: "hot", details: { service: SKY }, created_at: istAt(rd, "12:00:00"), updated_at: istAt(rd, "12:00:00") });
  store.messages.push(
    { client_id: "re1", contact: "919844444401", direction: "in", created_at: istAt(rd, "10:00:00") }, { client_id: "re1", contact: "919844444401", direction: "out", created_at: istAt(rd, "10:00:05") },
    { client_id: "re1", contact: "919844444402", direction: "in", created_at: istAt(rd, "12:00:00") });
  store.bookings.push({ id: "RB1", client_id: "re1", contact: "919844444401", name: "Kiran", service: "2 BHK", date_iso: "2026-12-05", slot: "10:00 AM", status: "confirmed", created_at: istAt(rd, "10:01:00") });
  const before = graph.sent.length;
  const rdc = await require("./dayclose.js").handler({ queryStringParameters: { date: rd } });
  assert.strictEqual(rdc.body, "lists sent 1", "no visits to mark today, but the numbers still go out");
  const nums = graph.sent.slice(before).filter((x) => x.to === "919000000001" && x.text).pop();
  assert.ok(nums && /🏠 Today's numbers/.test(nums.text.body), JSON.stringify(graph.sent.slice(before)));
  assert.ok(nums.text.body.includes("👥 New buyers today: 2 (7 days: 2)") && nums.text.body.includes(`• ${SKY}: 1 today`), nums.text.body);
  assert.ok(nums.text.body.includes("⚡ First reply: middle 5 sec · 1 of 1 within 60 sec") && nums.text.body.includes("⏳ 1 buyer still waiting"), nums.text.body);
  assert.ok(nums.text.body.includes("📅 Site visits booked today: 1 (0 for today)"), nums.text.body);
  assert.ok(!store.sessions.some((x) => x.contact === "919000000001" && x.state.dayclose && x.state.dayclose.date_iso === rd), "numbers only: no list to reply to");
  const mo = await require("./morning.js").handler({ queryStringParameters: { date: "2026-12-05" } });
  assert.strictEqual(mo.body, "morning lists sent 1", "only the real-estate client gets a morning list");
  const ml = graph.sent.filter((x) => x.to === "919000000001" && x.text && /Good morning/.test(x.text.body)).pop();
  assert.ok(ml && ml.text.body.includes(`1. 10:00 AM · Kiran · ${SKY} · ⏳ not confirmed yet`) && ml.text.body.includes("📞 Hot buyers with no visit booked: Meena"), ml && ml.text.body);
  assert.ok(!/Other shop/.test(ml.text.body), "another client's lead never shows");
  const quiet = await require("./morning.js").handler({ queryStringParameters: { date: "2027-03-01" } });
  assert.strictEqual(quiet.body, "morning lists sent 0", "empty day sends nothing");
  console.log("  ✓ A101: 9 PM real-estate numbers (buyers per listing, reply speed, visits) + 7 AM site-visit list");
  // A287: Monday report carries the WhatsApp cost; the 1st brings last month's ROI (fixed dates, IST)
  store.wa_charges.push(
    ...Array.from({ length: 10 }, (_, i) => ({ wamid: "w.m" + i, client_id: "sa1", category: "marketing", billable: true, at: "2026-11-20T06:00:00.000Z" })),
    ...Array.from({ length: 4 }, (_, i) => ({ wamid: "w.u" + i, client_id: "sa1", category: "utility", billable: true, at: "2026-12-03T06:00:00.000Z" })),
    { wamid: "w.s0", client_id: "sa1", category: "service", billable: false, at: "2026-12-03T06:00:00.000Z" },
    { wamid: "w.x0", client_id: "gy1", category: "marketing", billable: true, at: "2026-11-20T06:00:00.000Z" });
  store.bookings.push({ id: "bk1", client_id: "sa1", service: "Haircut (men)", status: "completed", date_iso: "2026-11-12", slot: "11:00 AM" },
    { id: "bk2", client_id: "sa1", service: "Haircut (men)", status: "cancelled", date_iso: "2026-11-13", slot: "11:00 AM" },
    { id: "bk3", client_id: "sa1", service: "Haircut (men)", status: "completed", date_iso: "2026-12-01", slot: "11:00 AM" });
  const { _ownerReports } = require("./adsbot.js");
  const toSalon = () => graph.sent.filter((m) => m.to === "919000000003" && m.text).map((m) => m.text.body);
  let b287 = toSalon().length;
  await _ownerReports(Date.parse("2026-12-04T03:30:00Z")); // Friday 4 Dec: nothing
  assert.strictEqual(toSalon().length, b287);
  await _ownerReports(Date.parse("2026-12-01T03:30:00Z")); // Tuesday 1 Dec 09:00 IST: November ROI only
  const roi = toSalon().slice(b287); b287 = toSalon().length;
  assert.strictEqual(roi.length, 1, JSON.stringify(roi));
  // hand count: 1 counted booking × ₹250; cost 10 × 0.8631 = ₹8.63 (gym's row and December rows excluded); ROI ≈ 29
  assert.match(roi[0], /Glow Studio — November 2026/); assert.match(roi[0], /Bookings: 1\n/); assert.match(roi[0], /Revenue estimate: ₹250 /);
  assert.match(roi[0], /WhatsApp cost: ₹8\.63 before GST/); assert.match(roi[0], /about ₹29 of bookings/);
  await _ownerReports(Date.parse("2026-12-07T03:30:00Z")); // Monday 7 Dec: weekly summary + cost of 30 Nov–7 Dec
  const wk = toSalon().slice(b287);
  assert.strictEqual(wk.length, 1); assert.match(wk[0], /last 7 days/); assert.match(wk[0], /💬 WhatsApp cost, last 7 days: ₹0\.46 before GST \(paid: utility 4; 1 free\)/);
  console.log("  ✓ A287: Monday report shows WhatsApp cost, 1st of month sends ROI (bookings, revenue, cost)");
  store.clients.push({ id: "tg1", name: "Telegram Salon", niche: "salon", owner_whatsapp: "919000000077", active: true, config: {} }); // Telegram pilot: no WhatsApp number
  const calls0 = graph.calls.length;
  await _ownerReports(Date.parse("2026-12-14T03:30:00Z"));
  assert.ok(!graph.calls.slice(calls0).some((c) => /^undefined\//.test(c.path) || (c.body && c.body.to === "919000000077")), "no send from a missing WhatsApp number");
  store.clients.pop();
  console.log("  ✓ owner reports skip a salon with no WhatsApp number");
  console.log("\nagent tests passed");
})().catch((e) => { console.error(e); process.exit(1); });
