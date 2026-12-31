// Run: node core/slots.tz.test.js   (salon booking hardening: time zones, DST, prep/clean-up buffers; no network)
const assert = require("assert");
const Tz = require("./tz.js");
const S = require("./slots.js");
const A = require("./automations.js");
const { BotBhai } = require("../setups/index.js");
let n = 0; const ok = (name, fn) => { fn(); n++; console.log("  ✓", name); };
const labels = (xs) => xs.map((x) => x.label);
console.log("BotBhai time zone + buffer tests");

ok("offsets: IST fixed, London and New York follow daylight saving", () => {
  assert.strictEqual(Tz.offsetMs("Asia/Kolkata", Date.UTC(2026, 6, 1)), 330 * 60000);
  assert.strictEqual(Tz.offsetMs("Europe/London", Date.UTC(2026, 0, 15)), 0);
  assert.strictEqual(Tz.offsetMs("Europe/London", Date.UTC(2026, 6, 15)), 3600000);
  assert.strictEqual(Tz.offsetMs("America/New_York", Date.UTC(2026, 0, 15)), -5 * 3600000);
  assert.strictEqual(Tz.offsetMs("Asia/Dubai", Date.UTC(2026, 0, 15)), 4 * 3600000);
});
ok("a bad or hostile zone name falls back to IST, never throws", () => {
  for (const z of ["Mars/Base", "../../etc/passwd", "Asia/Kolkata'; drop", "", null, 42, "x".repeat(100)]) {
    assert.strictEqual(Tz.zone(z), "Asia/Kolkata"); assert.strictEqual(Tz.offsetMs(z, 0), 330 * 60000);
  }
});
ok("wall clock: 8 PM UTC on 23 Dec is 1:30 AM on 24 Dec in India, 3 PM in New York", () => {
  const t = Date.UTC(2026, 11, 23, 20, 0);
  assert.deepStrictEqual(Tz.wall("Asia/Kolkata", t), { iso: "2026-12-24", min: 90 });
  assert.deepStrictEqual(Tz.wall("America/New_York", t), { iso: "2026-12-23", min: 900 });
});
ok("toUtc: DST gap moves forward, DST overlap takes the first, IST is plain", () => {
  assert.strictEqual(new Date(Tz.toUtc("2026-03-29", 90, "Europe/London")).toISOString(), "2026-03-29T01:30:00.000Z"); // 1:30 doesn't exist → 2:30 BST
  assert.strictEqual(new Date(Tz.toUtc("2026-10-25", 90, "Europe/London")).toISOString(), "2026-10-25T00:30:00.000Z"); // first 1:30 (BST)
  assert.strictEqual(new Date(Tz.toUtc("2026-12-23", 600, "Asia/Kolkata")).toISOString(), "2026-12-23T04:30:00.000Z");
  assert.strictEqual(Tz.toUtc("23/12/2026", 600, "Asia/Kolkata"), null);
});

const london = { time_zone: "Europe/London", capacity: 1, lead_minutes: 0,
  schedule: { hours: [["09:00", "18:00"]], interval: 60, default_minutes: 60 } };
ok("slots use the salon's own 'today': 23:30 in London is still today there (already 5 AM tomorrow in India)", () => {
  const now = Date.UTC(2026, 11, 23, 23, 30); // 23 Dec 23:30 London = 24 Dec 05:00 IST
  assert.deepStrictEqual(labels(S.free({ cfg: london, date_iso: "2026-12-23", now })), [], "London's day is over");
  assert.strictEqual(S.free({ cfg: london, date_iso: "2026-12-24", now }).length, 9, "24 Dec still fully open in London");
  const ny = Object.assign({}, london, { time_zone: "America/New_York" }); // 18:30 in New York: today's last slot gone
  assert.deepStrictEqual(labels(S.free({ cfg: ny, date_iso: "2026-12-23", now })), []);
  const ny10 = Date.UTC(2026, 11, 23, 15, 15); // 10:15 in New York
  assert.strictEqual(labels(S.free({ cfg: ny, date_iso: "2026-12-23", now: ny10 }))[0], "11:00 AM");
});
ok("no time_zone = IST exactly as before", () => {
  const cfg = Object.assign({}, london); delete cfg.time_zone;
  const now = Date.UTC(2026, 11, 23, 4, 45); // 10:15 IST
  assert.strictEqual(labels(S.free({ cfg, date_iso: "2026-12-23", now }))[0], "11:00 AM");
});
ok("buffers: a 60-min colour with 15 min clean-up blocks the next 30-min start, not the one after", () => {
  const cfg = { capacity: 1, schedule: { hours: [["10:00", "14:00"]], interval: 30, default_minutes: 30, durations: { Colour: 60 }, buffers: { Colour: [0, 15] } } };
  const busy = [{ date_iso: "2026-12-28", slot: "10:00 AM", service: "Colour" }];
  const free = labels(S.free({ cfg, date_iso: "2026-12-28", busy, service: "Haircut" }));
  assert.ok(!free.includes("10:30 AM") && !free.includes("11:00 AM"), "11:00 is inside the clean-up time");
  assert.strictEqual(free[0], "11:30 AM");
});
ok("buffers: a new booking's own prep time counts too (catalog buffer_before)", () => {
  const cfg = { capacity: 1, catalog: [{ name: "Bridal makeup", minutes: 60, buffer_before: 30 }], schedule: { hours: [["10:00", "14:00"]], interval: 30, default_minutes: 30 } };
  const busy = [{ date_iso: "2026-12-28", slot: "10:00 AM", service: "Haircut" }]; // 10:00-10:30
  const free = labels(S.free({ cfg, date_iso: "2026-12-28", busy, service: "Bridal makeup" }));
  assert.ok(!free.includes("10:30 AM"), "needs 30 min prep after the 10:30 end"); assert.strictEqual(free[0], "11:00 AM");
  assert.deepStrictEqual(S.bufferOf(S.schedule(cfg), "Bridal makeup"), [30, 0]);
});
ok("buffers are clamped: negative or absurd values can't break the day", () => {
  const sch = S.schedule({ schedule: { hours: [["10:00", "20:00"]], buffer_before: -20, buffer_after: 99999 } });
  assert.deepStrictEqual(S.bufferOf(sch, "x"), [0, 240]);
});
ok("buffers with stylists: Ravi's clean-up keeps Ravi busy; Sita is still free", () => {
  const cfg = { schedule: { hours: [["10:00", "14:00"]], interval: 30, default_minutes: 30, buffer_after: 15, staff: [{ name: "Ravi" }, { name: "Sita" }] } };
  const busy = [{ date_iso: "2026-12-28", slot: "10:00 AM", staff: "Ravi" }];
  const at1030 = S.free({ cfg, date_iso: "2026-12-28", busy }).find((x) => x.label === "10:30 AM");
  assert.deepStrictEqual(at1030.staff, ["Sita"]);
});
ok("reminders are timed in the salon's zone: a 4 PM London booking gets its 2 h reminder at 2 PM London", () => {
  const lead = { status: "booked", details: { date_iso: "2026-07-10", slot: "4:00 PM" } };
  const twoBefore = Date.UTC(2026, 6, 10, 13, 0); // 2 PM BST = 13:00 UTC
  assert.deepStrictEqual(A.dueReminders(lead, twoBefore, "unmarked", "Europe/London"), ["two_hours"]);
  assert.deepStrictEqual(A.dueReminders(lead, twoBefore, "unmarked"), [], "same instant in IST is hours after the slot");
  assert.strictEqual(A.appointmentUtc("2026-07-10", "4:00 PM", "Asia/Kolkata"), A.appointmentUtc("2026-07-10", "4:00 PM"));
});
ok("engine: 'tomorrow' means tomorrow in the salon's zone, and the engine clock goes back to IST afterwards", () => {
  const bot = BotBhai.createBot("salon", { time_zone: "America/New_York" });
  const now = new Date(Date.UTC(2026, 11, 24, 2, 0)); // 23 Dec 21:00 in New York, 24 Dec 07:30 in India
  const out = bot.handle(BotBhai.newState(), "book haircut tomorrow", { now });
  assert.strictEqual(out.state.data.date_iso, "2026-12-24", "tomorrow in New York is 24 Dec");
  const ist = BotBhai.createBot("salon", {}).handle(BotBhai.newState(), "book haircut tomorrow", { now });
  assert.strictEqual(ist.state.data.date_iso, "2026-12-25", "tomorrow in India is 25 Dec");
  assert.strictEqual(BotBhai.isoOf(BotBhai.istToday(now)), "2026-12-24", "exported helpers stay IST");
});
console.log(`time zone + buffer tests passed (${n})`);
