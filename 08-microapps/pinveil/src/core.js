/* PinVeil core: the maths behind a PIN pad that cameras can't read. Pure functions, no DOM, no network.
   - Layouts come from the browser's crypto random source (never the weak built-in random), unbiased by rejection sampling.
   - A Session reshuffles the pad after every tap and remembers which layout each tap saw, so taps can be decoded.
   - Earphone Shift: before each tap a secret number k (0-9) is spoken into the user's earphones; the user taps
     (digit + k) mod 10. k is fresh for every tap, so the tapped label is a one-time pad: a camera that sees the
     screen and the hand learns nothing (idea from VibraPass, De Luca et al. CHI 2009, which hid "lie" taps by vibration).
   - candidates() says how many PINs are still possible for each kind of watcher, so the page can show the
     difference honestly (a plain shuffle does NOT stop a camera that sees the screen; Phone Veil does).
   - hashPin/verifyPin: salted PBKDF2-SHA256 (600,000 rounds, OWASP 2023) and a constant-time compare.
   Works in browsers (window.PinVeilCore) and Node 20+ (require). */
(function (root) {
  "use strict";
  var DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];
  var ITERATIONS = 600000;
  var MAX_FREE_TRIES = 5;

  function cryptoObj() {
    var c = (typeof globalThis !== "undefined" && globalThis.crypto) || (root && root.crypto);
    if (!c || !c.getRandomValues) throw new Error("PinVeil needs a secure random source (crypto.getRandomValues)");
    return c;
  }

  // Uniform integer in [0, n) with no modulo bias.
  function randBelow(n) {
    if (!(n > 0 && n <= 0x100000000 && Math.floor(n) === n)) throw new RangeError("bad range");
    var limit = 0x100000000 - (0x100000000 % n), buf = new Uint32Array(1);
    do { cryptoObj().getRandomValues(buf); } while (buf[0] >= limit);
    return buf[0] % n;
  }

  // Fisher-Yates on a copy.
  function shuffle(list) {
    var a = list.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = randBelow(i + 1), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }

  // A new pad: layout[slot] = digit shown in that slot. Never the same as the last layout,
  // so a watcher can never assume "nothing moved".
  function newLayout(previous) {
    var next;
    do { next = shuffle(DIGITS); } while (previous && next.join("") === previous.join(""));
    return next;
  }

  function Session(opts) {
    opts = opts || {};
    var len = opts.length || 4;
    if (!(len >= 4 && len <= 8)) throw new RangeError("PIN length must be 4 to 8");
    this.length = len;
    this.perTap = opts.perTap !== false;
    this.layout = newLayout();
    this.shiftMode = !!opts.shift;
    this.history = [];   // [{slot, layout, shift}] one per tap; layouts kept so the tap can be decoded
    this.shift = this.shiftMode ? randBelow(10) : 0;
  }
  Session.prototype.press = function (slot) {
    if (this.done()) return null;
    if (!(slot >= 0 && slot < 10 && Math.floor(slot) === slot)) throw new RangeError("slot 0-9");
    this.history.push({ slot: slot, layout: this.layout, shift: this.shift });
    if (this.perTap) this.layout = newLayout(this.layout);
    if (this.shiftMode) this.shift = randBelow(10);
    return this.history.length;
  };
  Session.prototype.back = function () {
    if (this.history.length) this.history.pop();
    this.layout = newLayout(this.layout);
    if (this.shiftMode) this.shift = randBelow(10);
  };
  Session.prototype.clear = function () {
    this.history = []; this.layout = newLayout(this.layout);
    if (this.shiftMode) this.shift = randBelow(10);
  };
  Session.prototype.count = function () { return this.history.length; };
  Session.prototype.done = function () { return this.history.length >= this.length; };
  Session.prototype.value = function () { return decode(this.history); };
  Session.prototype.positions = function () { return this.history.map(function (h) { return h.slot; }); };

  function decode(history) {
    return history.map(function (h) { return String((+h.layout[h.slot] - (h.shift || 0) + 10) % 10); }).join("");
  }

  /* How many PINs a watcher is left with after one entry.
     mode: "fixed" (a normal pad), "shuffle" (PinVeil), "shift" (PinVeil Earphone Shift), "veil" (Phone Veil: labels only on the user's phone)
     watcher: "hand"   camera that sees the hand/finger but not the screen labels (e.g. ATM roof camera, AI on a CCTV clip)
              "screen" camera that sees the screen AND the finger (shoulder surfer, phone video behind you)
              "logger" touch-position logger / session-replay script on the page
              "smudge" finger marks left on the glass
     A normal pad's position is a digit, so hand/logger/screen = 1. Smudges show which digits, not the order. */
  function candidates(mode, watcher, length) {
    var n = length || 4, all = Math.pow(10, n);
    if (mode === "fixed") {
      if (watcher === "smudge") return factorial(n);  // distinct digits seen, order unknown (best case for the user)
      return 1;
    }
    if (mode === "shuffle") return watcher === "screen" ? 1 : all;
    if (mode === "shift") return all;                  // each tapped label is masked by a fresh secret 0-9
    if (mode === "veil") return all;                   // the shared screen never shows which digit sits where
    throw new RangeError("unknown mode");
  }
  function factorial(n) { var f = 1; for (var i = 2; i <= n; i++) f *= i; return f; }

  // Wrong-PIN guard: 5 free tries, then 30 s doubling to a 1 h cap.
  function lockoutMs(fails) {
    if (fails < MAX_FREE_TRIES) return 0;
    return Math.min(30000 * Math.pow(2, fails - MAX_FREE_TRIES), 3600000);
  }

  function toHex(buf) {
    return Array.prototype.map.call(new Uint8Array(buf), function (b) { return (b < 16 ? "0" : "") + b.toString(16); }).join("");
  }
  function fromHex(h) {
    var out = new Uint8Array(h.length / 2);
    for (var i = 0; i < out.length; i++) out[i] = parseInt(h.substr(i * 2, 2), 16);
    return out;
  }
  function validPin(pin, length) {
    return typeof pin === "string" && /^[0-9]+$/.test(pin) && (!length || pin.length === length) && pin.length >= 4 && pin.length <= 8;
  }

  function hashPin(pin, saltHex, iterations) {
    if (!validPin(pin)) return Promise.reject(new TypeError("PIN must be 4-8 digits"));
    var c = cryptoObj(), it = iterations || ITERATIONS;
    var salt = saltHex ? fromHex(saltHex) : c.getRandomValues(new Uint8Array(16));
    return c.subtle.importKey("raw", new TextEncoder().encode(pin), "PBKDF2", false, ["deriveBits"])
      .then(function (key) { return c.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: salt, iterations: it }, key, 256); })
      .then(function (bits) { return { salt: toHex(salt), iterations: it, hash: toHex(bits) }; });
  }

  function constEq(a, b) {
    if (typeof a !== "string" || typeof b !== "string") return false;
    var diff = a.length ^ b.length;
    for (var i = 0; i < Math.max(a.length, b.length); i++) diff |= (a.charCodeAt(i) | 0) ^ (b.charCodeAt(i) | 0);
    return diff === 0;
  }

  function verifyPin(pin, record) {
    if (!record || !validPin(pin)) return Promise.resolve(false);
    return hashPin(pin, record.salt, record.iterations).then(function (r) { return constEq(r.hash, record.hash); });
  }

  var api = {
    DIGITS: DIGITS, ITERATIONS: ITERATIONS, randBelow: randBelow, shuffle: shuffle, newLayout: newLayout,
    Session: Session, decode: decode, candidates: candidates, lockoutMs: lockoutMs,
    hashPin: hashPin, verifyPin: verifyPin, constEq: constEq, validPin: validPin
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.PinVeilCore = api;
})(this);
