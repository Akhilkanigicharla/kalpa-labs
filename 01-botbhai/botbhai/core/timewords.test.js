// Time words: "5 ki", "4 baje", "shaam 4", "సాయంత్రం 7 గంటలకు" become "5 pm" style times the engine reads.
// Run: node core/timewords.test.js
const assert = require("assert");
const T = require("./timewords.js");
const B = require("./engine.js");
const { SETUPS } = require("../setups/index.js");
let n = 0;
const eq = (input, want, opts) => { assert.strictEqual(T.normalize(input, opts), want, `"${input}"`); n++; };

// hours with a time word or a day-part word become a clock time (shop open 10:00 to 21:00 by default)
eq("repu 5 ki gents cutting slot undha", "repu 5 pm gents cutting slot undha");
eq("kal shaam 4 baje haircut", "kal 4 pm haircut");
eq("shaam 4 baje", "4 pm");
eq("shaam ko 4 baje aaunga", "4 pm aaunga");
eq("4 baje shaam ko", "4 pm ko");
eq("sayantram 7 ki", "7 pm");
eq("సాయంత్రం 7", "7 pm");
eq("సాయంత్రం 4 గంటలకు రావచ్చా", "4 pm రావచ్చా");
eq("शाम 6 बजे", "6 pm");
eq("udayam 11 ki vastanu", "11 am vastanu");
eq("morning 10", "10 am");
eq("11 baje", "11 am");
eq("7 o'clock tomorrow", "7 pm tomorrow");
eq("6:30 baje", "6:30 pm");
eq("18 baje", "6 pm");
eq("afternoon 2", "2 pm");
eq("dopahar 12 baje", "12 pm");
eq("9 baje", "9 pm");                                   // 9 AM is before a 10:00 opening, 9 PM is the closing time
eq("9 baje", "9 am", { open: 480, close: 1080 });       // a shop open 8:00 to 18:00
eq("8 ki", "8 am", { open: 420, close: 780 });          // a morning-only shop

// left exactly as typed
for (const s of ["4", "2", "book for 22 jan", "18/10", "saturday 18/10 ki", "₹250 ki haircut", "2 members ki", "haircut 250",
  "tomorrow 5pm", "5 pm repu", "6:30 PM", "hi", "", "cancel", "1 hour padutunda", "2 gantalu paduthunda", "25 ki", "room 12b ki"]) eq(s, s);
assert.strictEqual(T.normalize("x".repeat(2100) + " 5 ki"), "x".repeat(2100) + " 5 ki"); n++;
assert.strictEqual(T.normalize(null), ""); n++;

// opening hours from the setup text
assert.deepStrictEqual(T.hoursOf({ hours: "Every day 10:00 AM – 9:00 PM" }), { open: 600, close: 1260 }); n++;
assert.deepStrictEqual(T.hoursOf({ hours: "Mon to Sat 9 AM to 6:30 PM" }), { open: 540, close: 1110 }); n++;
assert.deepStrictEqual(T.hoursOf({}), { open: 600, close: 1260 }); n++;

// end to end with the engine: the hour that was typed is the hour that is booked, or the customer is told it is not free
B.register(SETUPS.salon);
const bot = B.createBot("salon");
const now = new Date(Date.UTC(2027, 0, 5, 5, 30)); // Tue 5 Jan 2027, 11:00 in the salon
const say = (s, text) => bot.handle(s, T.normalize(text, T.hoursOf(bot.config)), { now, busy: [] });
let o = say(B.newState(), "kal shaam 4 baje ladies haircut book karna hai");
assert.strictEqual(o.state.data.slot, "4:00 PM", "the 4 that was typed is booked, not the first evening slot"); n++;
o = say(B.newState(), "kal haircut book karna hai"); o = say(o.state, "ladies haircut"); o = say(o.state, "shaam 4 baje");
assert.strictEqual(o.state.data.slot, "4:00 PM", "at the time question too"); n++;
o = say(B.newState(), "repu 5 ki gents cutting slot undha");
assert.ok(/5 PM/.test(o.replies.map((r) => r.text).join(" ")) && !o.state.data.slot, "no 5 PM slot: the reply says so and books nothing"); n++;
o = say(B.newState(), "repu sayantram 7 ki gents cutting kavali");
assert.strictEqual(o.state.data.slot, "7:00 PM"); n++;

console.log(`timewords: ${n} checks passed`);
