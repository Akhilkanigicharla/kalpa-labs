// A35 (b2.q09): the JobCard WhatsApp webhook, driven end to end against fakes. Run: npm test
import { mock, test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { installFake, sign } from "./fake.mjs";

const TECH = { id: "t1", name: "Ravi", phone: "9000022222", business_name: "Ravi Cooling Services", address: "SR Nagar, Hyderabad", gst_kind: "unregistered", state: "Telangana", language: "te", plan: "pro", upi_vpa: "ravi@okaxis" };
const fx = installFake({ technicians: [{ ...TECH }] });
const { handler, cardText, mergeCard, fetchRetry } = await import("../bot/functions/jobcard.js");
const notes = JSON.parse(fs.readFileSync(new URL("./fixtures/notes.json", import.meta.url)));
let mid = 0;
const inbound = (msg, from = "919000022222") => {
  const body = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "PNID" }, messages: [{ from, id: "wamid." + (++mid), ...msg }] } }] }] });
  return handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(body) }, body });
};
const text = (b) => ({ type: "text", text: { body: b } });
const okBtn = { type: "interactive", interactive: { type: "button_reply", button_reply: { id: "jc:ok", title: "✅" } } };
const last = () => fx.sent[fx.sent.length - 1];

test("Meta verification and forged signatures", async () => {
  assert.equal((await handler({ httpMethod: "GET", queryStringParameters: { "hub.mode": "subscribe", "hub.verify_token": "verify", "hub.challenge": "42" } })).body, "42");
  assert.equal((await handler({ httpMethod: "GET", queryStringParameters: { "hub.mode": "subscribe", "hub.verify_token": "nope" } })).statusCode, 403);
  assert.equal((await handler({ httpMethod: "POST", headers: { "x-hub-signature-256": "sha256=00" }, body: "{}" })).statusCode, 401);
  assert.equal((await handler({ httpMethod: "PUT" })).statusCode, 405);
});

test("checklist: verify fails closed, echoes only a plain challenge; outbound calls time out and only reads retry", async () => {
  const q = (extra) => ({ httpMethod: "GET", queryStringParameters: { "hub.mode": "subscribe", "hub.challenge": "1158201444", ...extra } });
  const good = await handler(q({ "hub.verify_token": "verify" }));
  assert.equal(good.body, "1158201444"); assert.match(good.headers["Content-Type"], /text\/plain/);
  assert.equal((await handler(q({ "hub.verify_token": "verify", "hub.challenge": "<img src=x onerror=alert(1)>" }))).statusCode, 403);
  const saved = process.env.WA_VERIFY_TOKEN; delete process.env.WA_VERIFY_TOKEN;
  try { assert.equal((await handler(q({}))).statusCode, 403); } finally { process.env.WA_VERIFY_TOKEN = saved; }
  const real = globalThis.fetch; const seen = []; process.env.NO_DELAY = "1";
  const script = (sts) => { let i = 0; globalThis.fetch = async (url, o) => { seen.push(o); const st = sts[Math.min(i++, sts.length - 1)];
    if (st === "net") throw new TypeError("fetch failed"); return { ok: st < 400, status: st }; }; };
  try {
    script([503, "net", 200]); assert.equal((await fetchRetry("https://x.supabase.co/rest/v1/a")).status, 200);
    assert.equal(seen.length, 3); assert.ok(seen.every((o) => o.signal instanceof AbortSignal), "no timeout");
    seen.length = 0; script([503]); assert.equal((await fetchRetry("https://x/rest/v1/invoices", { method: "POST" })).status, 503);
    assert.equal(seen.length, 1, "a write was retried");
  } finally { globalThis.fetch = real; }
});

test("voice note → card with ✅ / edit buttons; voice seconds metered", async () => {
  fx.nextVoice = { text: notes[0].note, seconds: 34 };
  await inbound({ type: "audio", audio: { id: "AUDIO1" } });
  const m = last(); assert.equal(m.type, "interactive"); assert.equal(m.to, "919000022222");
  assert.match(m.interactive.body.text, /Gas refill: ₹2,500/); assert.match(m.interactive.body.text, /Total: ₹2,950/);
  assert.deepEqual(m.interactive.action.buttons.map((b) => b.reply.id), ["jc:ok", "jc:edit"]);
  assert.match(m.interactive.action.buttons[0].reply.title, /సరైనది/); // Telugu technician
  assert.equal(fx.lastTranscribe.lang, "te-IN");
  assert.equal(fx.store.usage_minutes[0].seconds, 34);
  assert.equal(fx.store.invoices.length, 0, "nothing billed before ✅");
});

test("✅ saves customer, job card, FY invoice and sends the PDF to the technician only", async () => {
  await inbound(okBtn);
  assert.equal(fx.store.invoices.length, 1); const inv = fx.store.invoices[0];
  assert.match(inv.number, /^JC\/\d\d-\d\d\/0001$/); assert.equal(inv.payable_paise, 295000); assert.equal(inv.kind, "unregistered");
  assert.equal(fx.store.customers[0].phone, "9000033333"); assert.equal(fx.store.job_cards[0].customer_id, fx.store.customers[0].id);
  const doc = last(); assert.equal(doc.type, "document"); assert.equal(doc.to, "919000022222"); assert.match(doc.document.filename, /^JC-\d\d-\d\d-0001\.pdf$/);
  assert.ok(fx.sent.every((m) => m.to === "919000022222"), "never messages the customer");
  const pdf = fx.media[0]; assert.equal(pdf.type, "application/pdf");
  const f = path.join(os.tmpdir(), `jc-${process.pid}.pdf`); fs.writeFileSync(f, pdf.bytes);
  const txt = execFileSync("pdftotext", ["-layout", f, "-"]).toString(); fs.unlinkSync(f);
  assert.match(txt, /Bill of Supply/); assert.match(txt, /Sita/); assert.match(txt, /2,950\.00/); assert.match(txt, /Ravi Cooling Services/);
  assert.equal(fx.store.bot_sessions[0].pending, null, "card cleared after saving");
});

test("Meta retry of the same message is handled once", async () => {
  const body = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "PNID" }, messages: [{ from: "919000022222", id: "wamid.dup", ...text("gas refill 900") }] } }] }] });
  const ev = { httpMethod: "POST", headers: { "x-hub-signature-256": sign(body) }, body };
  const before = fx.sent.length; await handler(ev); await handler(ev);
  assert.equal(fx.sent.length, before + 1);
});

test("edit merges the correction; unpriced parts block the bill", async () => {
  fx.store.bot_sessions[0].pending = null;
  await inbound(text("split AC capacitor, gas refill 2500, customer Sita 9000033333"));
  assert.match(last().interactive.body.text, /Capacitor: \?/);
  await inbound(okBtn); assert.match(last().text.body, /Capacitor/); assert.equal(fx.store.invoices.length, 1, "not billed with a missing price");
  await inbound({ type: "interactive", interactive: { button_reply: { id: "jc:edit" } } }); assert.match(last().text.body, /capacitor 450/);
  await inbound(text("capacitor 450"));
  assert.match(last().interactive.body.text, /Capacitor: ₹450/); assert.match(last().interactive.body.text, /Total: ₹2,950/);
  await inbound(text("ok")); assert.equal(fx.store.invoices.length, 2); assert.match(fx.store.invoices[1].number, /0002$/);
  assert.equal(fx.store.customers.length, 1, "same phone → same customer");
});

test("20 test notes: 0 wrong totals (bill = sum of items, never the spoken total)", async () => {
  const start = fx.store.invoices.length;
  for (const n of notes) { await inbound(text(n.note)); await inbound(okBtn); }
  const made = fx.store.invoices.slice(start);
  assert.equal(made.length, 20);
  made.forEach((inv, i) => assert.equal(inv.payable_paise, notes[i].payable * 100, notes[i].note));
  assert.ok(fx.sent.some((m) => m.type === "interactive" && /You said ₹3,000; the items add up to ₹2,950/.test(m.interactive.body.text)), "spoken-total mismatch is flagged");
});

test("unknown number, no amounts, deaf STT, long note, Telugu name", async () => {
  await inbound(text("gas refill 2500"), "919999999999"); assert.match(last().text.body, /isn't registered/); assert.equal(last().to, "919999999999");
  await inbound(text("customer Naveen 9100011111 general service")); assert.match(last().text.body, /ధర|పని/);
  fx.transcribeDown = true; await inbound({ type: "audio", audio: { id: "A2" } }); assert.match(last().text.body, /వినిపించలేదు/); fx.transcribeDown = false;
  fx.nextVoice = { text: "gas refill 2500", seconds: 200 }; await inbound({ type: "audio", audio: { id: "A3" } }); assert.match(last().text.body, /2 నిమిషాల/);
  fx.store.bot_sessions[0].pending = null;
  await inbound(text("పేరు సీత, gas refill 2500")); const n = fx.store.invoices.length;
  fx.store.bot_sessions[0].pending.customer.name = "సీత"; // Telugu name → pdf-lib can't shape it
  await inbound(okBtn); assert.equal(fx.store.invoices.length, n + 1); assert.match(last().text.body, /యాప్/);
  await inbound(text("ok")); assert.match(last().text.body, /పెండింగ్/);
  await inbound({ type: "reaction", reaction: { emoji: "👍" } }); assert.match(last().text.body, /పెండింగ్/, "reactions ignored");
});

test("cardText and mergeCard are pure", () => {
  const a = { customer: { name: "Sita" }, appliance: "split_ac", parts: [{ desc: "Gas refill", qty: 1, rate: 2500 }], issues: [] };
  const b = mergeCard(a, { customer: { phone: "9000033333" }, parts: [{ desc: "Gas refill", qty: 1, rate: 2600 }], issues: ["gas_leak"] });
  assert.equal(a.parts[0].rate, 2500); assert.equal(b.parts[0].rate, 2600); assert.equal(b.customer.name, "Sita"); assert.equal(b.customer.phone, "9000033333");
  assert.match(cardText(b, "en"), /Split AC/);
});

test("quota: free plan stops at 20 voice minutes and 10 bills a month; Pro goes on", async () => {
  const { istMonth, voiceQuota, cardQuota } = await import("../lib/quota.mjs");
  assert.deepEqual(voiceQuota("free", 1199), { limitSeconds: 1200, usedSeconds: 1199, leftSeconds: 1, blocked: false, warn: true });
  assert.equal(voiceQuota("free", 1200).blocked, true); assert.equal(voiceQuota("pro", 1200).blocked, false); assert.equal(voiceQuota("pro", 9000).blocked, true);
  assert.equal(cardQuota("free", 9).blocked, false); assert.equal(cardQuota("free", 10).blocked, true); assert.equal(cardQuota("pro", 9999).blocked, false);
  assert.equal(istMonth(Date.parse("2026-10-31T19:00:00Z")), "2026-11-01"); // 00:30 IST on 1 Nov

  fx.store.technicians.push({ ...TECH, id: "t2", phone: "9000044444", plan: "free", language: "en" });
  const from = "919000044444";
  fx.store.usage_minutes.push({ technician_id: "t2", month: istMonth(), seconds: 1200 });
  fx.nextVoice = { text: "gas refill 2500", seconds: 30 }; const before = fx.store.usage_minutes.find((u) => u.technician_id === "t2").seconds;
  await inbound({ type: "audio", audio: { id: "Q1" } }, from);
  assert.match(last().text.body, /used this month's 20 voice minutes/);
  assert.equal(fx.store.usage_minutes.find((u) => u.technician_id === "t2").seconds, before, "no STT call, nothing metered");

  const now = new Date().toISOString();
  for (let i = 0; i < 10; i++) fx.store.job_cards.push({ id: "old" + i, technician_id: "t2", visited_at: now });
  const bills = fx.store.invoices.length;
  await inbound(text("gas refill 2500, customer Sita 9000033333"), from); await inbound(okBtn, from);
  assert.match(last().text.body, /free plan makes 10 bills a month/); assert.equal(fx.store.invoices.length, bills);
});

test("quota: the month turns at midnight in India, also from December to January", async () => {
  fx.store.technicians.push({ ...TECH, id: "t3", phone: "9000055555", plan: "free", language: "en" });
  const from = "919000055555", at = (iso) => mock.timers.setTime(Date.parse(iso));
  const cards = (n, iso) => { for (let i = 0; i < n; i++) fx.store.job_cards.push({ id: iso + i, technician_id: "t3", visited_at: iso }); };
  const bills = () => fx.store.invoices.filter((i) => i.technician_id === "t3");
  const seconds = (month) => (fx.store.usage_minutes.find((u) => u.technician_id === "t3" && u.month === month) || {}).seconds;
  const speak = () => { fx.nextVoice = { text: "gas refill 2500", seconds: 30 }; return inbound({ type: "audio", audio: { id: "Y1" } }, from); };
  const bill = async () => { await inbound(text("gas refill 2500, customer Sita 9000033333"), from); await inbound(okBtn, from); };
  mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-31T18:29:00Z") }); // 31 Dec, 11:59 PM in India
  try {
    cards(10, "2026-12-31T10:00:00.000Z"); fx.store.usage_minutes.push({ technician_id: "t3", month: "2026-12-01", seconds: 1200 });
    await speak(); assert.match(last().text.body, /used this month's 20 voice minutes/);
    await bill(); assert.match(last().text.body, /free plan makes 10 bills a month/); assert.equal(bills().length, 0);

    at("2026-12-31T18:31:00Z"); // 1 Jan, 12:01 AM in India, still 31 Dec in UTC: both limits start again
    await speak(); assert.equal(seconds("2027-01-01"), 30); assert.equal(seconds("2026-12-01"), 1200, "December's meter was touched");
    await bill(); assert.equal(bills().length, 1); assert.equal(bills()[0].issued_on, "2027-01-01"); assert.match(bills()[0].number, /^JC\/26-27\//);

    cards(9, "2026-12-31T19:00:00.000Z"); at("2026-12-31T19:15:00Z"); // 10 bills since midnight: stopped in the same night
    await bill(); assert.match(last().text.body, /free plan makes 10 bills a month/); assert.equal(bills().length, 1);
    at("2027-01-31T18:29:00Z"); await bill(); assert.equal(bills().length, 1, "January's bills were forgotten before its last minute");
    at("2027-01-31T18:31:00Z"); await bill(); assert.equal(bills().length, 2, "February did not start again");
  } finally { mock.timers.reset(); }
});

// Independent audit 17 Dec 2026 (Fixes 6, 7, 8): one atomic save, an answer on every failure, no dead "reply PRO".
test("a failed save tells the technician, keeps the card, and bills nothing; the retry bills once", async () => {
  fx.store.bot_sessions.forEach((s) => { s.pending = null; });
  await inbound(text("gas refill 2500, customer Hari 9100022222"));
  const bills = fx.store.invoices.length, jobs = fx.store.job_cards.length;
  fx.saveFails = true; await inbound(okBtn); fx.saveFails = false;
  assert.match(last().text.body, /తప్పు జరిగింది/, "technician told in his language");
  assert.equal(fx.store.invoices.length, bills); assert.equal(fx.store.job_cards.length, jobs, "no half-saved job card");
  await inbound(okBtn); assert.equal(fx.store.invoices.length, bills + 1, "the kept card bills on the next ✅");
  assert.equal(fx.store.job_cards.length, jobs + 1);
});

test("a database outage still gets a reply; an unknown number is answered once a day", async () => {
  const realFetch = globalThis.fetch;
  globalThis.fetch = async (url, o) => (String(url).includes("/rest/v1/technicians") ? { ok: false, status: 503, text: async () => "{}", json: async () => ({}) } : realFetch(url, o));
  process.env.NO_DELAY = "1";
  await inbound(text("gas refill 2500")); globalThis.fetch = realFetch;
  assert.match(last().text.body, /something went wrong/); assert.match(last().text.body, /తప్పు జరిగింది/);
  const n = fx.sent.length;
  await inbound(text("hi"), "919888888888"); await inbound(text("hi again"), "919888888888");
  assert.equal(fx.sent.length, n + 1, "second message from the same unknown number the same day gets no reply");
});

test("no message offers a Pro upgrade that doesn't exist (reply PRO)", () => {
  const src = fs.readFileSync(new URL("../bot/functions/jobcard.js", import.meta.url), "utf8");
  assert.doesNotMatch(src, /\bPRO\b/, "a 'reply PRO' line came back but nothing handles PRO");
});

test("daily cron drops webhook message ids older than 8 days (DPDP)", async () => {
  const { runReminders } = await import("../bot/functions/reminders.js");
  const old = new Date(Date.now() - 9 * 86400000).toISOString(), fresh = new Date().toISOString();
  fx.store.wa_processed.push({ id: "wamid.old", at: old }, { id: "wamid.fresh", at: fresh });
  await runReminders();
  assert.ok(!fx.store.wa_processed.some((r) => r.id === "wamid.old")); assert.ok(fx.store.wa_processed.some((r) => r.id === "wamid.fresh"));
});
