/* <pin-veil> web component: the PinVeil keypad. Needs src/core.js loaded first (window.PinVeilCore).
   Usage: <pin-veil length="4" mode="shuffle|shift|veil" channel="abc123"></pin-veil>
   Events: "pinveil-change" {count, length}, "pinveil-done" {pin}, "pinveil-shift" {shift} (shift mode, for the speaker).
   Every mode reshuffles the pad after every tap (Akhil, 19 Dec 2026: "Shuffle them too"). On top of that:
   - shift: a secret 0-9 is spoken into earphones before each tap; the user taps digit + secret (see core.js)
   - veil:  this screen shows blank keys; the labels go only to the user's own phone view over a private channel
   No light DOM is read from outside, no network: Phone Veil uses BroadcastChannel (same browser) in v0.1. */
(function () {
  "use strict";
  var C = window.PinVeilCore;
  var MODES = ["shuffle", "shift", "veil"];
  // 3 x 4 grid: 9 digit slots, then [clear] [slot 9] [back]
  var GRID = [0, 1, 2, 3, 4, 5, 6, 7, 8, "clear", 9, "back"];

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  class PinVeil extends HTMLElement {
    static get observedAttributes() { return ["mode", "length", "channel"]; }

    connectedCallback() {
      if (this._built) return;
      this._built = true;
      this.classList.add("pv");
      this._dots = el("div", "pv-dots");
      this._dots.setAttribute("aria-hidden", "true");
      this._live = el("p", "pv-sr");
      this._live.setAttribute("aria-live", "polite");
      this._pad = el("div", "pv-pad");
      this._pad.setAttribute("role", "group");
      this._pad.setAttribute("aria-label", this.getAttribute("label") || "PIN keypad");
      this._keys = [];
      var self = this;
      GRID.forEach(function (g) {
        var b = el("button", "pv-key");
        b.type = "button";
        if (g === "clear" || g === "back") {
          b.classList.add("pv-fn");
          b.dataset.fn = g;
          b.textContent = g === "clear" ? "Clear" : "⌫";
          b.setAttribute("aria-label", g === "clear" ? "Clear all" : "Delete last");
        } else {
          b.dataset.slot = String(g);
          self._keys[g] = b;
        }
        self._pad.appendChild(b);
      });
      this.append(this._dots, this._pad, this._live);
      this._onDown = function (e) { if (e.target.closest(".pv-key[data-slot]")) self._pad.classList.add("pv-pressing"); };
      this._onUp = function () { self._pad.classList.remove("pv-pressing"); };
      this._onClick = function (e) { self._click(e); };
      this._onKey = function (e) { self._keyboard(e); };
      this._pad.addEventListener("pointerdown", this._onDown);
      this._pad.addEventListener("pointerup", this._onUp);
      this._pad.addEventListener("pointercancel", this._onUp);
      this._pad.addEventListener("click", this._onClick);
      this.addEventListener("keydown", this._onKey);
      this._hide = function () { if (document.hidden) self.reset(); }; // leaving the tab wipes what was typed
      document.addEventListener("visibilitychange", this._hide);
      this.reset();
    }

    disconnectedCallback() {
      document.removeEventListener("visibilitychange", this._hide);
      if (this._chan) { this._chan.close(); this._chan = null; }
    }

    attributeChangedCallback() { if (this._built) this.reset(); }

    get mode() { var m = this.getAttribute("mode"); return MODES.indexOf(m) >= 0 ? m : "shuffle"; }
    get length() { var n = parseInt(this.getAttribute("length"), 10); return n >= 4 && n <= 8 ? n : 4; }
    get count() { return this._s ? this._s.count() : 0; }
    get shift() { return this._s && this.mode === "shift" ? this._s.shift : null; }
    // What a camera filming this screen could have seen: the tapped positions, and the labels on them (none in Phone Veil).
    get positions() { return this._s ? this._s.positions() : []; }
    get seenLabels() {
      if (!this._s || this.mode === "veil") return null;
      return this._s.history.map(function (h) { return h.layout[h.slot]; });
    }

    reset() {
      this._s = new C.Session({ length: this.length, shift: this.mode === "shift" });
      this._locked = false;
      this.classList.toggle("pv-veiled", this.mode === "veil");
      this._openChannel();
      this._render();
      this._emitShift();
    }

    announce() { this._post(); }  // send the current layout again (a new phone just paired)

    lock(on) { this._locked = !!on; this._pad.classList.toggle("pv-locked", this._locked); this._render(); }

    _openChannel() {
      var id = this.getAttribute("channel");
      if (this._chan) { this._chan.close(); this._chan = null; }
      if (this.mode !== "veil" || !id || typeof BroadcastChannel === "undefined") return;
      this._chan = new BroadcastChannel("pinveil:" + id);
      var self = this;
      this._chan.onmessage = function (e) { if (e.data && e.data.t === "hello") self._post(); }; // a phone view joined late
    }

    _post() {
      if (this.mode !== "veil") return;
      var m = { t: "layout", layout: this._s.layout.slice(), count: this._s.count(), length: this._s.length };
      if (this._chan) this._chan.postMessage(m);
      // for a cross-device pairing (src/relay.js): the page encrypts this and sends it to the user's phone
      this.dispatchEvent(new CustomEvent("pinveil-layout", { detail: m }));
    }

    _emitShift() {
      if (this.mode === "shift" && !this._s.done())
        this.dispatchEvent(new CustomEvent("pinveil-shift", { detail: { shift: this._s.shift } }));
    }

    _render() {
      var s = this._s, veil = this.mode === "veil";
      for (var i = 0; i < 10; i++) {
        var k = this._keys[i], r = Math.floor(GRID.indexOf(i) / 3) + 1, c = (GRID.indexOf(i) % 3) + 1;
        k.textContent = veil ? "" : s.layout[i];
        k.setAttribute("aria-label", veil ? "Key at row " + r + ", column " + c : s.layout[i]);
        k.disabled = this._locked || s.done();
      }
      this._dots.textContent = "";
      for (var d = 0; d < s.length; d++) this._dots.appendChild(el("span", "pv-dot" + (d < s.count() ? " on" : "")));
      this._live.textContent = s.count() + " of " + s.length + " entered";
      this._post();
    }

    _pulse() {
      var p = this._pad;
      p.classList.remove("pv-pulse");
      void p.offsetWidth; // restart the same animation for every key, so feedback never says which key
      p.classList.add("pv-pulse");
    }

    _tap(slot) {
      if (this._locked || this._s.done()) return;
      this._s.press(slot);
      this._pulse();
      this._after();
    }

    _after() {
      this._render();
      this.dispatchEvent(new CustomEvent("pinveil-change", { detail: { count: this._s.count(), length: this._s.length } }));
      if (this._s.done()) {
        var pin = this._s.value();
        if (this._chan) this._chan.postMessage({ t: "done" });
        if (this.mode === "veil") this.dispatchEvent(new CustomEvent("pinveil-layout", { detail: { t: "done" } }));
        this.dispatchEvent(new CustomEvent("pinveil-done", { detail: { pin: pin } }));
      } else this._emitShift();
    }

    _click(e) {
      var b = e.target.closest(".pv-key");
      if (!b || b.disabled) return;
      if (b.dataset.fn === "clear") { this._s.clear(); this._after(); return; }
      if (b.dataset.fn === "back") { this._s.back(); this._after(); return; }
      this._tap(+b.dataset.slot);
    }

    // Physical keys: a digit means "the key that shows this label" (shift mode: the user types digit + secret).
    // Phone Veil ignores digit keys, because this screen shows no labels to match.
    _keyboard(e) {
      if (/^[0-9]$/.test(e.key) && this.mode !== "veil") { e.preventDefault(); this._tap(this._s.layout.indexOf(e.key)); }
      else if (e.key === "Backspace") { e.preventDefault(); this._s.back(); this._after(); }
      else if (e.key === "Escape") { this._s.clear(); this._after(); }
    }
  }

  if (!customElements.get("pin-veil")) customElements.define("pin-veil", PinVeil);

  /* Phone view: draws the labels the shared screen sends. view(host) returns show(message). */
  function view(host) {
    var grid = el("div", "pv-phone-grid"), info = el("p", "pv-phone-info", "Waiting for the keypad…");
    grid.setAttribute("aria-hidden", "true");
    host.textContent = "";
    host.append(info, grid);
    return function (m) {
      m = m || {};
      if (m.t === "done") { grid.textContent = ""; info.textContent = "Done. Nothing to show."; return; }
      if (m.t === "expired") { grid.textContent = ""; info.textContent = "This pairing has ended. Scan the new code on the big screen."; return; }
      if (m.t === "error") { info.textContent = "Can't reach the keypad right now. Trying again…"; return; }
      if (m.t !== "layout" || !Array.isArray(m.layout) || m.layout.length !== 10) return;
      grid.textContent = "";
      GRID.forEach(function (g) {
        grid.appendChild(el("span", "pv-phone-cell" + (typeof g === "number" ? "" : " fn"),
          typeof g === "number" ? String(m.layout[g]).replace(/[^0-9]/g, "").slice(0, 1) : (g === "clear" ? "Clear" : "⌫")));
      });
      var n = Math.max(0, Math.min(8, m.count | 0)), len = Math.max(4, Math.min(8, m.length | 0));
      info.textContent = "Tap the same spot on the big screen. " + n + " of " + len + " entered.";
    };
  }
  window.PinVeilView = view;

  /* Phone Veil in the same browser (a second window): BroadcastChannel. Returns a stop() function. */
  window.PinVeilPhone = function (host, id) {
    if (typeof BroadcastChannel === "undefined") { host.textContent = "This browser can't pair. Use Earphones instead."; return function () {}; }
    var chan = new BroadcastChannel("pinveil:" + id), show = view(host);
    chan.onmessage = function (e) { show(e.data); };
    chan.postMessage({ t: "hello" });
    var stop = function () { chan.close(); window.removeEventListener("pagehide", stop); };
    window.addEventListener("pagehide", stop);  // leaving the page ends the pairing
    return stop;
  };
})();
