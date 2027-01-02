// BotBhai sample salon: 13 customer conversations, and proof that the page's turn equals the server's turn.
// Run: node web/demo-salon/demo.test.js   (no network, no keys; the clock is fixed at Tue 5 Jan 2027, 11:00 AM IST)
process.env.NO_DELAY = "1";
const assert = require("assert");
const B = require("../../core/engine.js"); const { SETUPS } = require("../../setups/index.js");
const Sample = require("./sample.js"); const Turn = require("./turn.js"); const ST = require("../../core/functions/salonturn.js");
B.register(Sample.config(SETUPS.salon)); const bot = B.createBot("samplesalon");
const at = (h, m) => new Date(Date.UTC(2027, 0, 5, h, m) - 330 * 60000);
const TOM = "2027-01-06", DAY2 = "2027-01-07";
const seed = () => Sample.seed(TOM, "Wed, 6 Jan").map((b) => ({ date_iso: b.date_iso, slot: b.slot }));

function server(s, text, now, busy) { // the WhatsApp webhook's own order, from core/functions/salonturn.js
  const meta = { now, busy, channel: "web" };
  const p = ST.prepare(bot, s, {}, text, { nowMs: now.getTime(), contact: "demo" });
  if (p.final) return p.final;
  if (p.guard) return ST.handOver(bot, s, p.kind, meta, {}, ST.langFor(text, null, s), ST.WHY[p.kind]);
  return ST.afterEngine(bot, bot.handle(s, p.text, meta), meta, {}, ST.langFor(text, null, s));
}
function talk(msgs, now = at(11, 0)) {
  let s = B.newState(), s2 = B.newState(); const busy = seed(); const events = []; const replies = [];
  for (const m of msgs) {
    const out = Turn.turn(bot, s, m, { now, busy, channel: "web" }); const srv = server(s2, m, now, busy);
    const shape = (o) => JSON.stringify(o.replies.map((r) => [r.text, r.options || null]));
    assert.strictEqual(shape(out), shape(srv), `page and server differ on "${m.slice(0, 40)}"`);
    s = out.state; s2 = srv.state;
    for (const e of out.events || []) { events.push(e); if (e.type === "booking") busy.push({ date_iso: e.booking.date_iso, slot: e.booking.slot }); }
    replies.push(out.replies);
  }
  const all = replies.flat().map((r) => r.text).join("\n");
  return { state: s, events, replies, all, last: replies[replies.length - 1], bookings: events.filter((e) => e.type === "booking").map((e) => e.booking), types: events.map((e) => e.type) };
}
let n = 0; const t = (name, fn) => { fn(); n++; };

t("the sample shop is plainly a sample", () => {
  const c = bot.config;
  assert.strictEqual(c.business, "Sample Salon"); assert.ok(/made-up/.test(c.address));
  assert.ok(!/\d{5,}/.test(c.phone + c.address), "no phone-like number anywhere in the sample shop");
  assert.deepStrictEqual(SETUPS.salon.services, c.services, "services and prices are the product's own");
  for (const b of Sample.seed(TOM, "Wed, 6 Jan")) assert.ok(b.sample && /^Sample customer/.test(b.name));
});
t("1 English: one line books it", () => {
  const r = talk(["hi", "book a haircut for men tomorrow 4pm", "Ravi"]);
  const b = r.bookings[0]; assert.deepStrictEqual([b.service, b.date_iso, b.slot, b.name], ["Haircut (men)", TOM, "4:00 PM", "Ravi"]);
  assert.ok(/Booking confirmed/.test(r.all) && r.types.includes("notify_owner"));
  assert.strictEqual(r.replies[0][0].options.length, 5, "greeting comes with tap choices");
});
t("2 Tenglish, time typed as '5 ki', and that hour is full", () => {
  const r = talk(["repu 5 ki gents cutting kavali", "1", "Suresh"]);
  assert.ok(/5 PM already book ayyindi/.test(r.replies[0][0].text), "says the asked hour is taken, in the customer's language");
  assert.ok(!r.replies[0][1].options.includes("5:00 PM"), "a full hour is not offered");
  assert.strictEqual(r.bookings[0].slot, "10:00 AM"); assert.strictEqual(r.state.lang, "tg");
});
t("3 Telugu script, 'సాయంత్రం 7 గంటలకు'", () => {
  const r = talk(["రేపు సాయంత్రం 7 గంటలకు జుట్టు కటింగ్ బుక్ చేయండి", "లక్ష్మి"]);
  assert.strictEqual(r.bookings[0].slot, "7:00 PM"); assert.strictEqual(r.bookings[0].date_iso, TOM);
  assert.ok(/బుకింగ్ కన్ఫర్మ్ అయింది/.test(r.all));
});
t("4 Hinglish, 'shaam 4 baje' means 4 PM (this booked 7 PM before 31 Dec 2026)", () => {
  const r = talk(["kal shaam 4 baje ladies haircut book karna hai", "Aman"]);
  assert.strictEqual(r.bookings[0].slot, "4:00 PM"); assert.strictEqual(r.bookings[0].service, "Haircut & styling (women)");
  assert.ok(/Booking pakki/.test(r.all));
});
t("5 move a booking", () => {
  const r = talk(["book hair spa tomorrow 4pm", "Divya", "time marchali", "ellundi", "7pm"]);
  assert.strictEqual(r.bookings.length, 2); assert.deepStrictEqual([r.bookings[1].date_iso, r.bookings[1].slot], [DAY2, "7:00 PM"]);
  const move = r.events.filter((e) => e.type === "booking")[1];
  assert.deepStrictEqual([move.replaces.date_iso, move.replaces.slot], [TOM, "4:00 PM"], "the owner is told which slot is freed");
});
t("6 cancel a booking, with a yes first", () => {
  const r = talk(["facial book cheyyi repu 4pm", "Anu", "cancel my booking", "1"]);
  assert.deepStrictEqual(r.replies[2][0].options.length, 2, "asks before cancelling");
  const c = r.events.find((e) => e.type === "cancel_booking"); assert.deepStrictEqual([c.booking.date_iso, c.booking.slot], [TOM, "4:00 PM"]);
  assert.strictEqual(r.state.lead.status, "cancelled");
});
t("7 an upset customer goes to a person at once, with no menu", () => {
  const r = talk(["worst service, nobody picked my call, cheated me"]);
  assert.ok(/really sorry/.test(r.all) && !r.last[0].options); const h = r.events.find((e) => e.type === "handoff");
  assert.ok(/sounds upset/.test(h.text)); assert.ok(r.state.humanUntil);
  const again = Turn.turn(bot, r.state, "hello?", { now: at(11, 5), busy: [], channel: "web" });
  assert.strictEqual(again.replies.length, 0, "the bot stays quiet while a person has the chat");
  const back = Turn.turn(bot, again.state, "menu", { now: at(11, 6), busy: [], channel: "web" });
  assert.ok(back.replies.length > 0, "'menu' brings the bot back");
});
t("8 unclear twice: three buttons first, then a person", () => {
  const r = talk(["asdf qwer", "hmm blah"]);
  assert.strictEqual(r.replies[0][0].options.length, 3);
  assert.ok(r.types.includes("handoff") && /couldn't help/.test(r.all));
});
t("9 after closing time (11:30 PM): hours are given and nothing is booked for a past hour", () => {
  const r = talk(["ippudu vachesta haircut ki, open aa?", "haircut ippude kavali"], at(23, 30));
  assert.ok(/10:00 AM – 9:00 PM/.test(r.replies[0][0].text)); assert.strictEqual(r.bookings.length, 0);
});
t("10 price, a haggle, then a person", () => {
  const r = talk(["hair spa entha?", "too costly, discount?", "owner tho matladali"]);
  assert.ok(/₹1,200/.test(r.replies[0][0].text)); assert.ok(/fixed/.test(r.replies[1][0].text), "no invented discount");
  assert.ok(/asked for a person/.test(r.events.find((e) => e.type === "handoff").text));
});
t("11 reminder buttons: confirm, then reschedule", () => {
  const r = talk(["book beard trim tomorrow 1pm", "Kiran", "confirm", "reschedule"]);
  assert.ok(r.types.includes("confirmed")); assert.ok(/Which day/.test(r.all));
});
t("12 junk, emoji and a script tag are handled as plain words", () => {
  const r = talk(["😀😀😀 " + "a".repeat(600), "<script>alert(1)</script> book"]);
  assert.strictEqual(r.replies[0][0].options.length, 3); assert.ok(/Which service/.test(r.all)); assert.strictEqual(r.bookings.length, 0);
});
t("13 STOP unsubscribes and the bot goes quiet until START", () => {
  const r = talk(["hi", "STOP"]); assert.ok(r.types.includes("opt_out"));
  const again = Turn.turn(bot, r.state, "hello", { now: at(11, 1), busy: [], channel: "web" }); assert.strictEqual(again.replies.length, 0);
  const back = Turn.turn(bot, again.state, "START", { now: at(11, 2), busy: [], channel: "web" }); assert.ok(back.replies.length > 0);
});
t("no reply ever carries a phone-like number or a web link except the map link the page removes", () => {
  const r = talk(["timings", "price list", "offers"]);
  for (const line of r.all.split("\n")) if (!/^🗺️/.test(line)) assert.ok(!/https?:|\d{6,}/.test(line), line);
});
t("every button, tapped by its own words (as WhatsApp sends a tap), is understood: 4 greetings, 4 taps deep", () => {
  const miss = /ardham kaaledu|didn.t follow|couldn.t read|options lo okati|choose one of|అర్థం కాలేదు|samajh nahi/i; let taps = 0;
  const walk = (said, depth, s) => {
    const o = Turn.turn(bot, s, said, { now: at(11, 0), busy: seed(), channel: "web" }); taps++;
    assert.ok(o.replies.length && !miss.test(o.replies.map((x) => x.text).join(" ")), `"${said}" was not understood`);
    const last = o.replies[o.replies.length - 1]; if (depth < 4 && last.options) for (const lab of last.options) walk(lab, depth + 1, o.state);
    else if (depth < 4 && o.state.step >= 0 && said !== "tomorrow") walk("tomorrow", depth + 1, o.state); // a day question has no buttons: answer it and keep tapping
  };
  for (const hello of ["hi", "హాయ్", "namaste ji kaise ho", "hi andi, ela unnaru"]) walk(hello, 0, B.newState());
  assert.ok(taps > 100, `only ${taps} taps walked`);
});
console.log(`sample salon: ${n} conversation checks passed (page turn equals server turn on every message)`);
