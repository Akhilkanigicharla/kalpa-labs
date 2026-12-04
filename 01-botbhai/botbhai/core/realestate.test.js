// A101: real-estate numbers in the 9 PM message + the 7 AM morning list. Sample data, hand-counted answers.
const assert = require("assert");
const R = require("./realestate.js");
const DAY = "2026-12-04"; // IST day under test
const at = (iso, hhmmss) => new Date(Date.parse(`${iso}T${hhmmss}+05:30`)).toISOString(); // IST clock → UTC ISO
const SKY = "Skyline Meadows, Kollur", CREST = "Skyline Crest, Tellapur";

const leads = [
  { contact: "91a", name: "Priya", source: "whatsapp", status: "booked", score: "hot", details: { service: SKY, bhk: "2 BHK", budget: "₹50L – ₹1Cr" }, created_at: at(DAY, "09:00:00") },
  { contact: "91b", name: "Ravi", source: "meta_ads", status: "new", score: "hot", details: { service: SKY }, created_at: at(DAY, "11:00:00") },
  { contact: "91c", name: "Anil", source: "whatsapp", status: "new", score: "warm", details: { area: "Kompally" }, created_at: at(DAY, "13:00:00") },
  { contact: "91d", name: "Sita", source: "whatsapp", status: "new", score: "cold", details: {}, created_at: at(DAY, "20:00:00") },
  { contact: "91e", name: "Old", source: "whatsapp", status: "booked", score: "warm", details: { service: CREST }, created_at: at("2026-12-01", "10:00:00") },
  { contact: "91f", name: "Way old", source: "whatsapp", status: "new", score: "hot", details: { service: CREST }, created_at: at("2026-11-20", "10:00:00") },
  { contact: "91g", name: "Hot unbooked", source: "whatsapp", status: "callback", score: "hot", details: { service: CREST }, created_at: at("2026-12-03", "18:00:00") },
];
const messages = [
  { contact: "91a", direction: "in", created_at: at(DAY, "09:00:00") }, { contact: "91a", direction: "out", created_at: at(DAY, "09:00:04") },
  { contact: "91b", direction: "out", created_at: at(DAY, "11:00:30") }, // Meta lead: we wrote first, 30 s after the lead
  { contact: "91c", direction: "in", created_at: at(DAY, "13:00:00") }, { contact: "91c", direction: "out", created_at: at(DAY, "13:05:00") }, // human took 5 min
  { contact: "91d", direction: "in", created_at: at(DAY, "20:00:00") }, // nobody answered yet
  { contact: "91a", direction: "in", created_at: at(DAY, "09:10:00") }, { contact: "91a", direction: "out", created_at: at(DAY, "09:10:01") }, // later turns do not count
];
const bookings = [
  { contact: "91a", name: "Priya", service: "2 BHK", date_iso: "2026-12-06", slot: "10:00 AM", status: "confirmed", created_at: at(DAY, "09:01:00") },
  { contact: "91e", name: "Old", service: CREST, date_iso: DAY, slot: "3:00 PM", status: "confirmed", created_at: at(DAY, "10:00:00") }, // booked today for today
  { contact: "91e", name: "Old", service: CREST, date_iso: "2026-12-02", slot: "12:00 PM", status: "completed", created_at: at("2026-12-01", "10:00:00") },
  { contact: "91x", name: "Gone", service: null, date_iso: "2026-12-01", slot: "5:00 PM", status: "no_show", created_at: at("2026-11-30", "10:00:00") },
  { contact: "91y", name: "Came", service: null, date_iso: "2026-11-29", slot: "5:00 PM", status: "completed", created_at: at("2026-11-28", "10:00:00") },
  { contact: "91z", name: "Too old", service: null, date_iso: "2026-11-20", slot: "5:00 PM", status: "no_show", created_at: at("2026-11-19", "10:00:00") },
  { contact: "91w", name: "Cancelled", service: null, date_iso: "2026-12-03", slot: "5:00 PM", status: "cancelled", created_at: at("2026-12-02", "10:00:00") },
];

// 1. the numbers
const s = R.dayStats({ leads, messages, bookings }, DAY);
assert.strictEqual(s.newToday, 4); assert.strictEqual(s.newWeek, 6); // 91f is older than 7 days; 91g came yesterday
const sky = s.listings.find((l) => l.name === SKY);
assert.deepStrictEqual([sky.today, sky.week], [2, 2]);
assert.deepStrictEqual(s.listings.find((l) => l.name === CREST), { name: CREST, today: 0, week: 2 });
assert.deepStrictEqual(s.listings.find((l) => l.name === "Area: Kompally"), { name: "Area: Kompally", today: 1, week: 1 });
assert.deepStrictEqual(s.listings.find((l) => l.name === "Not said"), { name: "Not said", today: 1, week: 1 });
assert.strictEqual(s.listings[0].name, SKY, "busiest listing first");
assert.deepStrictEqual(s.reply, { answered: 3, within60: 2, waiting: 1, medianSec: 30, slowestSec: 300 });
assert.deepStrictEqual(s.booked, { total: 2, forToday: 1 });
assert.deepStrictEqual(s.visits7, { came: 2, noShow: 1 }); // 2 Dec + 29 Nov came, 1 Dec no-show; 20 Nov too old; cancelled ignored
console.log("  ✓ dayStats: buyers per listing, first-reply speed, visits booked, show-ups");

// 2. the 9 PM block
const block = R.dayBlock(s);
assert.ok(/🏠 Today's numbers/.test(block), block);
assert.ok(block.includes("👥 New buyers today: 4 (7 days: 6)"), block);
assert.ok(block.includes(`• ${SKY}: 2 today · 2 in 7 days`), block);
assert.ok(block.includes("⚡ First reply: middle 30 sec · 2 of 3 within 60 sec · slowest 5 min"), block);
assert.ok(block.includes("⏳ 1 buyer still waiting for a first reply"), block);
assert.ok(block.includes("📅 Site visits booked today: 2 (1 for today)"), block);
assert.ok(block.includes("🚶 Last 7 days: 2 came, 1 no-show (show-up 67%, target 45%+)"), block);
console.log("  ✓ dayBlock: the 9 PM numbers read right");

// 3. quiet day: nothing to say → empty; top-5 cut with "others"
assert.strictEqual(R.dayBlock(R.dayStats({ leads: [], messages: [], bookings: [] }, DAY)), "");
const many = Array.from({ length: 8 }, (_, i) => ({ contact: "9" + i, details: { service: "Project " + i }, created_at: at(DAY, "10:00:00") }));
const b8 = R.dayBlock(R.dayStats({ leads: many, messages: [], bookings: [] }, DAY));
assert.strictEqual((b8.match(/^ {2}• Project/gm) || []).length, 5); assert.ok(b8.includes("• 3 other listings: 3 today"), b8);
console.log("  ✓ dayBlock: quiet day sends nothing; long listing list is cut to 5 + others");

// 4. worst-case data: junk rows, missing fields, emoji names, bad dates never throw
const junk = { leads: [null, {}, { created_at: "not a date" }, { contact: "x", details: { service: "🏡".repeat(200) }, created_at: at(DAY, "10:00:00") }],
  messages: [null, { contact: "x" }, { contact: "x", direction: "out", created_at: "bad" }], bookings: [null, { status: "no_show" }, { date_iso: "2026-13-45", status: "completed" }] };
const sj = R.dayStats(junk, DAY); assert.strictEqual(sj.newToday, 1);
assert.ok(R.dayBlock(sj).split("\n").every((l) => l.length <= 120), "long names are cut");
assert.throws(() => R.dayStats({}, "04-12-2026"), /day/);
console.log("  ✓ worst case: junk rows skipped, long names cut, bad day refused");

// 5. the 7 AM list
const morning = R.morningList({ leads, bookings: bookings.concat([
  { contact: "91b", name: "Ravi", service: null, date_iso: DAY, slot: "10:00 AM", status: "confirmed", confirmed_at: at(DAY, "06:00:00") },
  { contact: "91q", name: "", service: "Plot", date_iso: DAY, slot: "12:00 PM", status: "rescheduled" }, // moved away: not today
]) }, DAY);
assert.ok(morning.startsWith("☀️ Good morning! Site visits today (Fri, 4 Dec): 2"), morning);
assert.ok(morning.includes(`1. 10:00 AM · Ravi · ${SKY} · ✅ confirmed`), morning);
assert.ok(morning.includes(`2. 3:00 PM · Old · ${CREST} · ⏳ not confirmed yet`), morning);
assert.ok(morning.includes("📞 Hot buyers with no visit booked: Hot unbooked"), morning); // Ravi has a visit today; 91f is older than 3 days
assert.ok(!/Way old/.test(morning));
assert.strictEqual(R.morningList({ leads: [], bookings: [] }, DAY), "", "nothing today → no message");
const hotOnly = R.morningList({ leads, bookings: [] }, DAY);
assert.ok(hotOnly.startsWith("☀️ Good morning! No site visits today (Fri, 4 Dec).") && hotOnly.includes("Ravi, Hot unbooked"), hotOnly);
console.log("  ✓ morningList: today's visits by time with confirm state, hot buyers to call");
console.log("realestate tests passed");
