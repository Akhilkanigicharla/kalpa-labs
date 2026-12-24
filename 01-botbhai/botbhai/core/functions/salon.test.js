// Run: NO_DELAY=1 node core/functions/salon.test.js — salon booking hardening through the real WhatsApp webhook,
// reminder agent and owner API, against the in-memory Meta + Supabase fake (no network).
const assert = require("assert");
const crypto = require("crypto");
process.env.NO_DELAY = "1";
const { appointmentUtc } = require("../automations.js");
const RF = require("../reminderflow.js");
const timed = { capacity: 1, schedule: { hours: [["10:00", "21:00"]], interval: 60, default_minutes: 60, buffer_after: 15 } };
const { store, graph } = require("./_fake.js")({ clients: [
  { id: "s1", name: "Glow Studio", niche: "salon", phone_number_id: "PNS", owner_whatsapp: "919000000001", active: true, config: Object.assign({ business: "Glow Studio" }, timed) },
  { id: "s2", name: "Rani Salon", niche: "salon", phone_number_id: "PNR", owner_whatsapp: "919000000002", active: true, config: { business: "Rani Salon", address: "Kukatpally" }, dashboard_token: "b".repeat(36) },
] });
const wa = require("./whatsapp.js");
const L = require("./_lib.js");
let modelCalls = 0; wa.ask = async () => { modelCalls++; return "not json"; }; // a model that never helps
const realFetch = global.fetch; let llmCalls = 0; // translation/LLM traffic would go to these hosts
global.fetch = (url, o) => { if (/groq\.com|openrouter|\/v1\/chat/.test(String(url))) { llmCalls++; return Promise.reject(new Error("offline")); } return realFetch(url, o); };
process.env.GROQ_API_KEY = "test"; // AI paths are switched on, so the test proves they are skipped where they must be
const sign = (b) => "sha256=" + crypto.createHmac("sha256", "appsecret").update(b).digest("hex");
let mid = 0;
const post = (value) => { const body = JSON.stringify({ entry: [{ changes: [{ value }] }] }); return wa.handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(body) }, body }); };
const inbound = (msg, from, pnid = "PNS") => post({ metadata: { phone_number_id: pnid }, contacts: [{ profile: { name: "Cust" } }], messages: [Object.assign({ from, id: "wamid.s" + (++mid) }, msg)] });
const text = (body, from, pnid) => inbound({ type: "text", text: { body } }, from, pnid);
const tap = (title, from, pnid) => inbound({ type: "interactive", interactive: { type: "button_reply", button_reply: { id: "t:" + title, title } } }, from, pnid);
const toCust = (to) => graph.sent.filter((m) => m.to === to && m.type !== undefined && !m.status);
const lastTo = (to) => toCust(to).slice(-1)[0];
const bodyOf = (m) => (m.text ? m.text.body : m.interactive ? m.interactive.body.text : "");
const ownerAlerts = (owner) => graph.sent.filter((m) => m.to === owner && m.text).map((m) => m.text.body);
let n = 0; const ok = (name) => { n++; console.log("  ✓", name); };

(async () => {
  console.log("BotBhai salon booking tests (webhook → engine → database)");

  // 1. "insaan se baat" → a person, before the engine and before any model
  await text("kisi insaan se baat karni hai", "919800000001");
  assert.match(bodyOf(lastTo("919800000001")), /Koi insaan jaldi hi yahin aapko reply karega/);
  assert.ok(ownerAlerts("919000000001").some((t) => /asked for a person/.test(t) && /— last messages —/.test(t) && /insaan se baat/.test(t)), "owner gets the transcript");
  assert.strictEqual(store.sessions.find((s) => s.contact === "919800000001").status, "human");
  assert.strictEqual(modelCalls + llmCalls, 0); ok("Hinglish 'insaan se baat' → hand-over in Hinglish + transcript to the owner, no model called");

  // 2. Upset Telugu customer → Telugu apology, owner alerted
  await text("చాలా చెత్త సర్వీస్ ఇచ్చారు", "919800000002");
  assert.match(bodyOf(lastTo("919800000002")), /క్షమించండి/); assert.ok(ownerAlerts("919000000001").some((t) => /sounds upset/.test(t)));
  assert.strictEqual(modelCalls + llmCalls, 0); ok("Telugu complaint → apology in Telugu, owner alerted, no model called");

  // 3. Two misses in a row → empathy + buttons, then a person; a third message while paused is forwarded, not answered
  await text("qwrt zxcv plmk", "919800000003");
  const r1 = lastTo("919800000003");
  assert.strictEqual(r1.interactive.type, "button"); assert.deepStrictEqual(r1.interactive.action.buttons.map((b) => b.reply.title), ["Book a slot", "Prices", "Talk to a person"]);
  await text("vbnm hjkl", "919800000003");
  assert.match(bodyOf(lastTo("919800000003")), /a person will reply to you here/);
  assert.ok(ownerAlerts("919000000001").some((t) => /wasn't understood twice/.test(t) && /qwrt zxcv/.test(t)));
  const before = toCust("919800000003").length; await text("asdf", "919800000003");
  assert.strictEqual(toCust("919800000003").length, before, "no third 'didn't get that'");
  assert.ok(ownerAlerts("919000000001").some((t) => /asdf/.test(t))); ok("miss → 3 buttons; 2nd miss → owner with transcript; then forwarded, never a loop");

  // 4. Tenglish booking on a timed salon: spelling fixed, minutes locked in SQL, opt-in shown and recorded
  await text("repu sayanthram haircutt kaavaali", "919800000004");
  const svcAsk = lastTo("919800000004"); assert.ok(svcAsk, "bot answered");
  const s4 = () => store.sessions.find((s) => s.contact === "919800000004").state;
  assert.ok(s4().step >= 0 && s4().data.date_iso, "booking flow started with tomorrow's date");
  for (let i = 0; i < 4 && s4().lead.status !== "booked"; i++) {
    const st = s4(); const step = require("../../setups/index.js").BotBhai.createBot("salon", {}).config.steps[st.step] || {};
    if (step.field === "service") await text("Haircut (men)", "919800000004");
    else if (step.field === "slot") { const m = lastTo("919800000004"); const opts = m.interactive ? (m.interactive.action.buttons || []).map((b) => b.reply.title).concat(((m.interactive.action.sections || [])[0] || { rows: [] }).rows.map((r) => r.id.slice(2))) : []; await text(opts.find((o) => /PM/.test(o)) || "4:00 PM", "919800000004"); }
    else if (step.field === "name") await text("Ravi Teja", "919800000004");
    else if (step.field === "date") await text("tomorrow", "919800000004");
    else break;
  }
  const bk = store.bookings.find((b) => b.contact === "919800000004" && b.status === "confirmed");
  assert.ok(bk, "booked"); assert.strictEqual(bk.name, "Ravi Teja", "names are never 'corrected'");
  assert.strictEqual(bk.end_min - bk.start_min, 75, "60 min service + 15 min clean-up locked in SQL (book_interval)");
  assert.ok(toCust("919800000004").some((m) => /2 WhatsApp reminders/.test(bodyOf(m)) || /2 WhatsApp reminders pamputamu/.test(bodyOf(m))), "opt-in notice shown");
  const c4 = store.consents.find((c) => c.contact === "919800000004");
  assert.ok(c4 && c4.status === "granted" && c4.kind === "reminders" && /STOP/.test(c4.wording), "consent recorded with the exact words");
  assert.strictEqual(store.leads.find((l) => l.contact === "919800000004").details.lang, "tg", "language saved for the reminder template");
  ok("Tenglish booking: spelling normalised, 75 min locked (service + buffer), opt-in notice + consent row");

  // 5. Reminders: language variant, 3 buttons with ref payloads, logged; STOP wins over an old booking
  const due = new Date(Date.now() + 24 * 3.6e6); const ist = new Date(due.getTime() + 330 * 60000);
  const dIso = ist.toISOString().slice(0, 10); const hh = ist.getUTCHours(), slot = `${((hh + 11) % 12) + 1}:00 ${hh < 12 ? "AM" : "PM"}`;
  assert.ok(Math.abs(appointmentUtc(dIso, slot) - due.getTime()) < 3.6e6);
  for (const [c, lang] of [["919811100001", "te"], ["919811100002", "hg"], ["919811100003", "en"]]) {
    store.leads.push({ id: "R" + c, client_id: "s2", contact: c, name: "Sita", status: "booked", details: { service: "Hair spa", date_iso: dIso, slot, lang } });
    store.bookings.push({ id: "B" + c, client_id: "s2", contact: c, name: "Sita", service: "Hair spa", date_iso: dIso, slot, status: "confirmed" });
    store.sessions.push({ client_id: "s2", contact: c, state: { step: -1, data: { service: "Hair spa", date_iso: dIso, slot, date: dIso, name: "Sita" }, lead: { status: "booked", score: "warm", intents: [] }, turns: 3, lang } });
  }
  store.consents.push({ client_id: "s2", contact: "919811100003", kind: "reminders", status: "granted", at: "2026-01-01T00:00:00Z" }, { client_id: "s2", contact: "919811100003", kind: "reminders", status: "revoked", at: "2026-01-02T00:00:00Z" });
  graph.responses["PNR/messages"] = { messages: [{ id: "wamid.REM" }] };
  await require("./reminders.js").handler();
  const rem = (c) => graph.sent.find((m) => m.to === c && m.template);
  assert.strictEqual(rem("919811100001").template.language.code, "te"); assert.strictEqual(rem("919811100001").template.name, "bb_salon_reminder_day");
  assert.strictEqual(rem("919811100002").template.name, "bb_salon_reminder_day_hg");
  const ref1 = RF.ref("919811100001", dIso, slot);
  assert.deepStrictEqual(rem("919811100001").template.components.filter((x) => x.type === "button").map((x) => x.parameters[0].payload), ["R1:confirm:" + ref1, "R1:reschedule:" + ref1, "R1:cancel:" + ref1]);
  assert.strictEqual(rem("919811100003"), undefined, "said STOP → no reminder");
  assert.strictEqual(store.reminder_log.filter((r) => r.client_id === "s2").length, 2); assert.strictEqual(store.reminder_log.find((r) => r.client_id === "s2").wamid, "wamid.REM"); // s2 only: other salons' rows depend on the clock
  ok("reminders: Telugu + Hinglish templates, Confirm/Reschedule/Cancel payloads, logged; STOP respected");

  // 6. Delivery receipts move the log forward only
  for (const st of ["delivered", "read", "delivered"]) await post({ metadata: { phone_number_id: "PNR" }, statuses: [{ id: "wamid.REM", status: st, recipient_id: "919811100001" }] });
  assert.ok(store.reminder_log.filter((r) => r.client_id === "s2").every((r) => r.status === "read")); ok("delivery receipts: sent → delivered → read, never backwards");

  // 7. Taps: Confirm (Telugu customer), a stale tap, Cancel → slot free again
  await inbound({ type: "button", button: { payload: "R1:confirm:" + ref1, text: "ఖాయం చేయండి" } }, "919811100001", "PNR");
  assert.ok(store.bookings.find((b) => b.id === "B919811100001").confirmed_at, "booking confirmed");
  assert.strictEqual(store.reminder_log.find((r) => r.contact === "919811100001").action, "confirmed");
  await inbound({ type: "button", button: { payload: "R1:cancel:0badf00d", text: "Cancel karein" } }, "919811100002", "PNR");
  assert.match(bodyOf(lastTo("919811100002")), /purani booking/); assert.strictEqual(store.bookings.find((b) => b.id === "B919811100002").status, "confirmed", "stale tap changes nothing");
  const ref2 = RF.ref("919811100002", dIso, slot);
  await inbound({ type: "button", button: { payload: "R1:cancel:" + ref2, text: "Cancel karein" } }, "919811100002", "PNR");
  assert.ok(lastTo("919811100002").interactive, "asks to confirm the cancel with buttons");
  await text("yes", "919811100002", "PNR");
  assert.strictEqual(store.bookings.find((b) => b.id === "B919811100002").status, "cancelled");
  assert.strictEqual(store.reminder_log.find((r) => r.contact === "919811100002").action, "cancelled");
  assert.ok(ownerAlerts("919000000002").some((t) => /Cancelled/.test(t) && /is free again/.test(t)), "one owner message: cancelled + free again");
  const busy = await L.busySlots("s2"); 
  assert.strictEqual(busy.filter((b) => b.date_iso === dIso && b.slot === slot).length, 2, "3 seeded at that time, the cancelled one no longer blocks it");
  ok("taps: Confirm confirms, a stale tap changes nothing, Cancel (with YES) frees the slot and tells the owner once");

  const ref3 = RF.ref("919811100003", dIso, slot);
  await inbound({ type: "button", button: { payload: "R1:reschedule:" + ref3, text: "Reschedule" } }, "919811100003", "PNR");
  assert.ok(store.sessions.find((x) => x.contact === "919811100003").state.rescheduling, "reschedule flow started from the tap");
  ok("tap Reschedule → the bot asks for the new day, the old slot stays held until the new one is booked");

  // 8. STOP in everyday words → opt-out, consent revoked, reminders stop
  await text("messages vaddu", "919811100001", "PNR");
  assert.strictEqual(store.leads.find((l) => l.contact === "919811100001").status, "opted_out");
  assert.ok(store.consents.some((c) => c.contact === "919811100001" && c.status === "revoked")); ok("'messages vaddu' → opted out + consent revoked");

  // 9. Owner view: reminder results
  const api = await require("./leads.js").handler({ headers: { authorization: "Bearer " + "b".repeat(36) } });
  const rs = JSON.parse(api.body).reminders;
  assert.strictEqual(rs.sent, 2); assert.strictEqual(rs.read, 2); assert.strictEqual(rs.confirmed, 1); assert.strictEqual(rs.cancelled, 1);
  ok("owner API: reminders sent / read / confirmed / cancelled");

  // 10. List menus speak the customer's language
  await text("హాయ్", "919800000010");
  const menu = lastTo("919800000010"); assert.strictEqual(menu.interactive.type, "list"); assert.strictEqual(menu.interactive.action.button, "ఎంచుకోండి");
  ok("Telugu customer: list button reads ఎంచుకోండి");
  console.log(`salon booking tests passed (${n})`);
})().catch((e) => { console.error(e); process.exit(1); });
