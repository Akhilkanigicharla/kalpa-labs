// Run: node core/spelling.test.js   (Romanised Telugu/Hindi spelling + safety net on realistic salon messages; no network)
const assert = require("assert");
const Spell = require("./spelling.js");
const Guard = require("./guard.js");
const { BotBhai } = require("../setups/index.js");
const { cases } = require("./fixtures/salon/messages.json");
let n = 0; const ok = (name, fn) => { fn(); n++; console.log("  ✓", name); };
console.log("BotBhai spelling + intent fixtures");

const NOW = new Date("2026-12-23T05:30:00Z"); // Wed 23 Dec 2026, 11:00 AM IST
const plus = (k) => new Date(Date.UTC(2026, 11, 23 + k)).toISOString().slice(0, 10);
const bot = BotBhai.createBot("salon", {});
const booked = () => { // a customer who already holds Fri 25 Dec, 4:00 PM
  const s = BotBhai.newState(); s.lead.status = "booked";
  s.data = { service: "Haircut (men)", date: "Fri, 25 Dec", date_iso: "2026-12-25", slot: "4:00 PM", name: "Ravi" }; return s;
};
// What the bot did with one message: the same order as the WhatsApp webhook (safety net, then spelling, then engine)
function intent(c, normalise) {
  const g = Guard.pre(c.text); if (g) return { kind: g };
  const text = normalise ? Spell.normalize(c.text) : c.text;
  const out = bot.handle(c.state === "booked" ? booked() : BotBhai.newState(), text, { now: NOW });
  const said = out.replies.map((r) => r.text).join("\n"); const ev = out.events.map((e) => e.type);
  let kind = "miss";
  if (ev.includes("confirmed")) kind = "confirm";
  else if (out.state.rescheduling) kind = "reschedule";
  else if (out.state.pending === "cancel") kind = "cancel";
  else if (ev.includes("handoff")) kind = "human";
  else if (out.state.step >= 0) kind = "book";
  else if (/₹/.test(said)) kind = "prices";
  else if (/10:00 AM|Jubilee Hills/.test(said)) kind = "hours";
  return { kind, date_iso: out.state.data.date_iso };
}

ok("normaliser: SMS short forms and slips become words the engine knows", () => {
  assert.strictEqual(Spell.normalize("repu sayanthram 5 ki haircutt kaavaali pls"), "repu sayantram 5 ki haircut kavali please");
  assert.strictEqual(Spell.normalize("apointment reshedule karna hai"), "appointment reschedule karna hai");
  assert.strictEqual(Spell.normalize("kal shaam ko facial chahie"), "kal shaam ko facial chahiye");
  assert.strictEqual(Spell.normalize("bukk cheyyandi tmrw evng"), "book cheyyandi tomorrow evening");
});
ok("normaliser leaves alone: names, scripts, codes, numbers, links, short words", () => {
  for (const t of ["Ravi Teja", "Sai Kiran Reddy", "హెయిర్ కటింగ్ ధర ఎంత", "फेशियल कितने का है", "REF-AB12", "5pm", "18/10",
    "see https://g.page/r/abc", "mail me at a.b@x.in", "Kal", "ok", "Shyam"]) assert.strictEqual(Spell.normalize(t), t, t);
});
ok("normaliser keeps case, spacing and punctuation of untouched words", () => {
  assert.strictEqual(Spell.normalize("Hi Priya!! tmrw?"), "Hi Priya!! tomorrow?");
});
ok("no two canonical words share a phonetic key (no silent swaps)", () => {
  const seen = new Map(); for (const w of Spell.CANON) { const k = Spell.key(w); assert.ok(!seen.has(k) || seen.get(k) === w, `${w} vs ${seen.get(k)}`); seen.set(k, w); }
});
ok("plain English words never turn into Telugu/Hindi words", () => {
  for (const w of "please would could where there their about after again before every great thanks sorry ready early later".split(" "))
    assert.strictEqual(Spell.fixWord(w), w, w);
});
ok("hostile or huge input is returned as is, quickly", () => {
  const big = "kaavaali ".repeat(400); const t0 = Date.now(); assert.strictEqual(Spell.normalize(big), big); assert.ok(Date.now() - t0 < 50);
  assert.strictEqual(Spell.normalize(null), ""); assert.strictEqual(Spell.normalize("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa!"), "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa!");
});

let rawRight = 0, normRight = 0;
for (const c of cases) {
  const r = intent(c, false), m = intent(c, true);
  if (r.kind === c.expect) rawRight++;
  if (m.kind === c.expect) normRight++;
  assert.strictEqual(m.kind, c.expect, `"${c.text}": got ${m.kind}, want ${c.expect}`);
  if (c.date) assert.strictEqual(m.date_iso, plus(+c.date), `"${c.text}": day ${m.date_iso}`);
}
n++; console.log(`  ✓ ${cases.length} realistic salon messages (Tenglish, Hinglish, Telugu, Hindi, English): ${normRight}/${cases.length} right with the normaliser, ${rawRight}/${cases.length} without`);
assert.ok(normRight > rawRight, "the normaliser must fix messages the engine missed");
console.log(`spelling tests passed (${n})`);
