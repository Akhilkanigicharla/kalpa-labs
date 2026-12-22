const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const C = require("../src/core.js");

test("randBelow is in range and rejects bad input", () => {
  for (let i = 0; i < 2000; i++) { const v = C.randBelow(10); assert.ok(v >= 0 && v < 10 && Number.isInteger(v)); }
  assert.throws(() => C.randBelow(0), RangeError);
  assert.throws(() => C.randBelow(2.5), RangeError);
});

test("layouts are permutations of 0-9 and every digit lands in every slot about equally (chi-square)", () => {
  const N = 20000, counts = Array.from({ length: 10 }, () => new Array(10).fill(0));
  for (let i = 0; i < N; i++) {
    const l = C.newLayout();
    assert.deepStrictEqual([...l].sort(), C.DIGITS);
    l.forEach((d, slot) => counts[slot][+d]++);
  }
  const e = N / 10; let chi = 0;
  counts.forEach((row) => row.forEach((o) => { chi += (o - e) ** 2 / e; }));
  // 81 degrees of freedom; p = 0.001 critical value is about 126.4
  assert.ok(chi < 126.4, "layout bias, chi-square " + chi.toFixed(1));
});

test("the pad always moves: a new layout never repeats the previous one", () => {
  let prev = C.newLayout();
  for (let i = 0; i < 3000; i++) { const n = C.newLayout(prev); assert.notStrictEqual(n.join(""), prev.join("")); prev = n; }
});

test("shuffle mode: taps decode to the PIN even though the pad reshuffles after every tap", () => {
  for (let r = 0; r < 200; r++) {
    const pin = String(C.randBelow(1e6)).padStart(6, "0");
    const s = new C.Session({ length: 6 });
    const seen = new Set();
    for (const d of pin) { seen.add(s.layout.join("")); s.press(s.layout.indexOf(d)); }
    assert.strictEqual(s.value(), pin);
    assert.ok(s.done());
    assert.ok(seen.size >= 2, "layout changed between taps");
  }
});

test("earphone shift: user taps (digit + k) mod 10 and the PIN still decodes; tapped labels alone do not equal the PIN", () => {
  let differs = 0;
  for (let r = 0; r < 300; r++) {
    const pin = String(C.randBelow(1e4)).padStart(4, "0");
    const s = new C.Session({ length: 4, shift: true });
    let labels = "";
    for (const d of pin) {
      const k = s.shift; assert.ok(k >= 0 && k <= 9);
      const tap = String((+d + k) % 10); labels += tap;
      s.press(s.layout.indexOf(tap));
    }
    assert.strictEqual(s.value(), pin);
    if (labels !== pin) differs++;
  }
  assert.ok(differs > 250, "the screen shows something other than the PIN almost always");
});

test("shift values are fresh per tap and roughly uniform", () => {
  const counts = new Array(10).fill(0), s = new C.Session({ length: 8, shift: true });
  for (let i = 0; i < 10000; i++) { counts[s.shift]++; s.clear(); }
  counts.forEach((c) => assert.ok(c > 850 && c < 1150, "shift skew " + counts));
});

test("back and clear: back removes the last tap, clear empties, both reshuffle", () => {
  const s = new C.Session({ length: 4 });
  s.press(0); s.press(1); const before = s.layout.join("");
  s.back(); assert.strictEqual(s.count(), 1); assert.notStrictEqual(s.layout.join(""), before);
  s.clear(); assert.strictEqual(s.count(), 0);
  s.back(); assert.strictEqual(s.count(), 0, "back on empty is safe");
});

test("session guards: length 4-8 only, slot 0-9 only, extra taps after done are ignored", () => {
  assert.throws(() => new C.Session({ length: 3 }), RangeError);
  assert.throws(() => new C.Session({ length: 9 }), RangeError);
  const s = new C.Session({ length: 4 });
  assert.throws(() => s.press(10), RangeError);
  assert.throws(() => s.press(-1), RangeError);
  assert.throws(() => s.press(1.5), RangeError);
  for (let i = 0; i < 4; i++) s.press(i);
  assert.strictEqual(s.press(5), null);
  assert.strictEqual(s.count(), 4);
});

test("candidates: honest table of what each watcher is left with", () => {
  assert.strictEqual(C.candidates("fixed", "hand", 4), 1);
  assert.strictEqual(C.candidates("fixed", "screen", 4), 1);
  assert.strictEqual(C.candidates("fixed", "smudge", 4), 24);
  assert.strictEqual(C.candidates("shuffle", "hand", 4), 10000);
  assert.strictEqual(C.candidates("shuffle", "logger", 6), 1000000);
  assert.strictEqual(C.candidates("shuffle", "screen", 4), 1, "a plain shuffle does not stop a camera that sees the screen");
  assert.strictEqual(C.candidates("shift", "screen", 4), 10000);
  assert.strictEqual(C.candidates("veil", "screen", 4), 10000);
  assert.throws(() => C.candidates("magic", "hand", 4), RangeError);
});

test("lockout: 5 free tries, then 30 s doubling, capped at 1 hour", () => {
  assert.strictEqual(C.lockoutMs(4), 0);
  assert.strictEqual(C.lockoutMs(5), 30000);
  assert.strictEqual(C.lockoutMs(6), 60000);
  assert.strictEqual(C.lockoutMs(40), 3600000);
});

test("PIN hashing: PBKDF2-SHA256 600k, salted, verify works, wrong PIN fails, bad input rejected", async () => {
  const rec = await C.hashPin("2580");
  assert.strictEqual(rec.iterations, 600000);
  assert.match(rec.salt, /^[0-9a-f]{32}$/);
  assert.match(rec.hash, /^[0-9a-f]{64}$/);
  const again = await C.hashPin("2580");
  assert.notStrictEqual(again.hash, rec.hash, "different salt, different hash");
  assert.strictEqual(await C.verifyPin("2580", rec), true);
  assert.strictEqual(await C.verifyPin("2581", rec), false);
  assert.strictEqual(await C.verifyPin("25a0", rec), false);
  assert.strictEqual(await C.verifyPin("2580", null), false);
  await assert.rejects(C.hashPin("12"), TypeError);
  await assert.rejects(C.hashPin("１２３４"), TypeError, "full-width digits are not ASCII digits");
});

test("constant-time compare is correct on edge cases", () => {
  assert.ok(C.constEq("ab", "ab"));
  assert.ok(!C.constEq("ab", "abc"));
  assert.ok(!C.constEq("ab", null));
  assert.ok(C.constEq("", ""));
});

test("no Math.random anywhere; only relay.js talks to a server, and only to the relative api/relay path", () => {
  for (const f of fs.readdirSync(path.join(__dirname, "../src"))) {
    const code = fs.readFileSync(path.join(__dirname, "../src", f), "utf8");
    assert.doesNotMatch(code, /Math\.random/, f);
    assert.doesNotMatch(code, /XMLHttpRequest|sendBeacon|WebSocket\(/, f);
    if (f !== "relay.js") assert.doesNotMatch(code, /fetch\(/, f);
  }
  const relay = fs.readFileSync(path.join(__dirname, "../src/relay.js"), "utf8");
  assert.match(relay, /var ENDPOINT = "api\/relay"/);
  assert.doesNotMatch(relay, /https?:\/\//, "no absolute URLs: the relay is always our own site");
});
