// node web/figure/booking-model.test.js
const assert = require("assert");
const M = require("./booking-model.js");
let s = M.start();
assert.strictEqual(M.STEPS.length, 8);
for (const st of M.STEPS) { assert(st.en.split(" ").length <= 5, st.en); assert(/[ఀ-౿]/.test(st.te), "Telugu script: " + st.id); }
// tour: 8 ticks book exactly one slot (the first free one) and return to step 0
for (let i = 0; i < 8; i++) s = M.next(s);
assert.strictEqual(s.step, 0); assert.deepStrictEqual(s.booked, [true, false, false, false, false, false]);
// a second customer asking for the same slot is refused with the closest free one
let t = M.ask(s, 0);
assert.deepStrictEqual(t.booked, s.booked); assert.strictEqual(M.readout(t).en, "Already booked. Closest free: 11:00");
// a free slot locks
t = M.ask(t, 4); assert.strictEqual(t.booked[4], true); assert.strictEqual(t.step, 3);
// hostile input never books or throws
for (const bad of [-1, 6, 1.5, "0", null, undefined, NaN, 1e9]) { const u = M.ask(t, bad); assert.deepStrictEqual(u.booked, t.booked); assert.strictEqual(u.note, "bad"); }
// a full book says so, and the tour then starts over
let f = M.start(); for (let i = 0; i < 6; i++) f = M.ask(f, i);
assert.strictEqual(M.readout(M.ask(f, 2)).en, "Every slot is booked today");
f.step = 7; f = M.next(f); assert.deepStrictEqual(f.booked, M.start().booked);
// 6 full tours fill the book with no slot booked twice
let g = M.start(); for (let i = 0; i < 47; i++) g = M.next(g);
assert.strictEqual(g.booked.filter(Boolean).length, 6);
console.log("booking-model: 7 checks PASS");
