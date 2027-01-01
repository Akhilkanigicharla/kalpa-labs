/* The site's own server-verified PIN pad (used when the PinVeil JS SDK isn't on the page; see PVApi.mount).
   The page never knows which digit sits on which key: in Shuffle and Earphones modes the digits are a picture drawn by
   the server for this one step (GET /pad), and in Phone Veil the keys are blank and only the paired phone shows them.
   The page sends back only the key POSITION tapped (0-9); the server decodes it and your server asks for the result.
   Feedback is the same for every key (one pulse of the whole pad), so a camera can't tell keys apart by animation. */
(function (g) {
  "use strict";
  var S = g.PVSite, A = g.PVApi, h = S.h;
  var MODES = { shuffle: "Shuffle", shift: "Earphones", veil: "Phone Veil" };
  // grid cells left to right, top to bottom: slots 0-8, then [fn-left] [slot 9] [fn-right]
  var GRID = [0, 1, 2, 3, 4, 5, 6, 7, 8, "left", 9, "right"];

  function mmss(s) { s = Math.max(0, Math.ceil(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }

  function mount(el, o) {
    var s = o.session, t = o.token, mode = o.mode || "shuffle", length = o.length || 4;
    var i = 0, busy = false, locked = false, dead = false, k = null, pollTimer = null, clock = null;
    var endAt = Date.now() + (o.expiresIn || 180) * 1000;
    // onState gets the same shape as the SDK's (packages/js): {phase, mode, pairing, count, length} plus i and k (the spoken
    // number, Earphones only, so the page can say it). Never a digit, a layout or the result.
    var pairing = mode === "veil" ? "waiting" : null, last = "";
    var state = function (x) {
      var v = Object.assign({ mode: mode, i: i, count: i, length: length, pairing: pairing }, x), key = v.phase + "|" + v.pairing + "|" + v.count;
      if (key === last && v.phase !== "ready") return;
      last = key;
      if (o.onState) o.onState(v);
    };

    var led = h("span", { class: "led wait", "aria-hidden": "true" });
    var line = h("p", { class: "window-line", role: "status", "aria-live": "polite" });
    var dots = h("div", { class: "dots", "aria-hidden": "true" });
    var img = h("img", { class: "digits", alt: "", width: 300, height: 400, decoding: "async", draggable: "false" });
    var keysBox = h("div", { class: "keys", role: "group", "aria-label": "PIN keys. The numbers are shown as a picture, so a screen reader can't read them." });
    var face = h("div", { class: "face loading" + (mode === "veil" ? " veiled" : "") }, keysBox, mode === "veil" ? null : img);
    var body = h("div", { class: "device-body" });
    var left = h("span", { class: "mono" }, "Session …" + String(s).slice(-6));
    var right = h("span", { class: "mono", "aria-label": "Time left" }, mmss(o.expiresIn || 180));
    var device = h("div", { class: "device", "data-mode": mode },
      h("div", { class: "device-head" }, led, h("span", null, "PinVeil · " + MODES[mode])),
      h("div", { class: "window" }, dots, line),
      body,
      h("div", { class: "device-foot" }, left, right));
    S.clear(el).appendChild(device);

    var keys = GRID.map(function (gk, n) {
      var row = Math.floor(n / 3) + 1, col = (n % 3) + 1, b;
      if (typeof gk === "number") {
        b = h("button", { type: "button", class: "key", "data-slot": gk, "data-no-tap": true, "aria-label": "Key in row " + row + ", column " + col });
        b.addEventListener("click", function () { tap(gk); });
      } else if (gk === "left") {
        b = h("button", { type: "button", class: "key fn", "data-no-tap": true }, "Start again");
        b.addEventListener("click", function () { if (o.onRestart) o.onRestart(); });
      } else {
        b = h("button", { type: "button", class: "key fn", "data-no-tap": true }, "Hear again");
        b.addEventListener("click", function () { if (k !== null && o.onSpeak) o.onSpeak(k); });
        if (mode !== "shift") { b.className = "key plate"; b.textContent = ""; b.disabled = true; b.setAttribute("aria-hidden", "true"); b.tabIndex = -1; }
      }
      b.addEventListener("keydown", function (e) { move(e, n); });
      keysBox.appendChild(h("div", { class: "cell" }, b));
      return b;
    });

    // arrow keys move around the 3 x 4 grid (one tab stop for the whole pad)
    function move(e, n) {
      var dn = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 3, ArrowUp: -3 }[e.key];
      if (dn === undefined) return;
      e.preventDefault();
      for (var m = n + dn; m >= 0 && m < 12; m += dn) { if (!keys[m].disabled) { focusKey(m); return; } }
    }
    function focusKey(m) { keys.forEach(function (b, n) { b.tabIndex = n === m ? 0 : -1; }); keys[m].focus(); }
    keys.forEach(function (b, n) { b.tabIndex = n === 0 ? 0 : -1; });

    function drawDots() {
      S.clear(dots);
      for (var n = 0; n < length; n++) dots.appendChild(h("span", { class: "dot" + (n < i ? " on" : "") }));
    }
    function say(text, lamp) { line.textContent = text; led.className = "led " + (lamp || "wait"); }
    function enable(on) {
      keys.forEach(function (b, n) { if (typeof GRID[n] === "number") b.disabled = !on || locked || busy; });
    }

    function fail(code, text, err) {
      if (dead) return;
      say(text, "err"); enable(false);
      if (code === "pair_expired") pairing = "expired";
      state({ phase: code === "expired" || code === "pair_expired" ? "expired" : code === "pair_rejected" ? "rejected" : "error", code: code });
      if (o.onError) o.onError({ code: code, message: text, error: err || null });
    }
    function fromErr(err) {
      if (!err || !err.status) return fail("network", "Couldn't reach the server. Your PIN wasn't completed, so start again.", err);
      if (err.status === 404 || err.status === 410 || err.status === 401) return fail("expired", "This keypad has closed. Start again for a fresh one.", err);
      if (err.status === 423) return fail("locked", err.message, err);
      if (err.status === 429) return fail("rate_limited", "Too many tries from here. Wait a minute, then start again.", err);
      return fail(err.code || "error", err.message || "Something went wrong. Start again.", err);
    }

    function showKeys() {
      S.clear(body).appendChild(face);
      drawDots();
    }

    // ---- Shuffle and Earphones: one server picture per step ----
    function loadStep() {
      if (dead) return;
      face.classList.add("loading"); enable(false);
      state({ phase: "loading" });
      A.pad.step(s, t).then(function (st) {
        if (dead) return;
        i = st.i; length = st.length || length; k = typeof st.k === "number" ? st.k : null;
        drawDots();
        if (i >= length) return;
        img.onload = function () {
          if (dead) return;
          face.classList.remove("loading"); busy = false; enable(true);
          say(mode === "shift" ? (locked ? "Put your earphones in to hear the first number." : "Listen, add the number to your digit, tap the last digit.") : "Tap your digit " + (i + 1) + " of " + length + ".", "on");
          state({ phase: "ready", k: k });
        };
        img.onerror = function () { fail("pad_image", "The keys didn't load. Start again."); };
        img.src = A.pad.imageUrl(s, t, i);
      }).catch(fromErr);
    }

    // ---- Phone Veil: pair, compare the match code, then blank keys ----
    function showPairing() {
      var link = o.pairUrl;
      var qr = h("div", { class: "qr", role: "img", "aria-label": "Pairing code. Scan it with your phone's camera." });
      try {
        var R = g.KalpaRender, doc = new g.DOMParser().parseFromString(R.svg(R.matrix(link, "M")), "image/svg+xml");
        qr.appendChild(g.document.importNode(doc.documentElement, true));
      } catch (e) { qr = h("p", null, "This browser can't draw the pairing code."); }
      S.clear(body).appendChild(h("div", { class: "pairing" }, qr,
        h("p", null, "Scan with your own phone's camera. The code works once, for 60 seconds.")));
      say("Waiting for your phone…", "wait");
      state({ phase: "pairing" });
      poll();
    }
    function showMatch(sas) {
      var yes = h("button", { type: "button", class: "btn night small" }, "Codes match");
      var no = h("button", { type: "button", class: "btn night quiet small" }, "They don't");
      yes.addEventListener("click", function () { answer(true, yes, no); });
      no.addEventListener("click", function () { answer(false, yes, no); });
      S.clear(body).appendChild(h("div", { class: "pairing" },
        h("p", null, "Your phone shows a 4-digit match code. Is it this one?"),
        h("p", { class: "sas", "aria-label": "Match code " + String(sas).split("").join(" ") }, String(sas)),
        h("div", { class: "row" }, yes, no),
        h("p", null, "If they differ, someone else may have scanned the code. Tap They don't.")));
      say("Compare the match code.", "wait");
      yes.focus();
    }
    function answer(match, yes, no) {
      yes.disabled = no.disabled = true;
      A.pad.confirm(s, t, match).then(function (r) {
        if (match && r && r.ok) { pairing = "confirmed"; showKeys(); busy = false; enable(true); say("Look at your phone, then tap the same spot here.", "on"); state({ phase: "ready" }); poll(); }
        else fail("pair_rejected", "Pairing cancelled. Start again for a new code.");
      }).catch(fromErr);
    }
    var lastPair = "";
    function poll() {
      clearTimeout(pollTimer);
      if (dead) return;
      A.pad.step(s, t).then(function (st) {
        if (dead) return;
        if (st.pairing === "claimed" && lastPair !== "claimed") { lastPair = "claimed"; pairing = "claimed"; state({ phase: "pairing" }); showMatch(st.sas); }
        else if (st.pairing === "expired") return fail("pair_expired", "The pairing code expired. Start again for a new one.");
        if (st.pairing !== "confirmed") pollTimer = setTimeout(poll, 1500);
      }).catch(function (err) { if (err.status) fromErr(err); else pollTimer = setTimeout(poll, 3000); });
    }

    function tap(slot) {
      if (busy || locked || dead || i >= length) return;
      busy = true; enable(false);
      face.classList.remove("pulse"); void face.offsetWidth; face.classList.add("pulse");
      if (g.navigator.vibrate) { try { g.navigator.vibrate(12); } catch (e) { /* ignore */ } }
      A.pad.tap(s, t, slot, i).then(function (r) {
        if (dead) return;
        i = r.i; drawDots();
        if (o.onTap) o.onTap(slot, i);
        if (r.done) { say("Checking…", "wait"); state({ phase: "finished" }); stop(); if (o.onDone) o.onDone({ session: s }); return; }
        if (mode === "veil") { busy = false; enable(true); say("Digit " + (i + 1) + " of " + length + ". Check your phone.", "on"); state({ phase: "ready" }); }
        else loadStep();
      }).catch(function (err) {
        if (err.status === 409) { busy = false; return mode === "veil" ? enable(true) : loadStep(); }
        fromErr(err);
      });
    }

    clock = setInterval(function () {
      var left = (endAt - Date.now()) / 1000;
      right.textContent = mmss(left);
      if (left <= 0 && !dead && i < length) { fail("expired", "This keypad has closed after 3 minutes. Start again."); stop(); }
    }, 1000);

    function stop() { clearTimeout(pollTimer); clearInterval(clock); }
    function destroy() { dead = true; stop(); }
    g.addEventListener("pagehide", destroy);

    if (mode === "veil") showPairing(); else { showKeys(); loadStep(); }

    return {
      destroy: destroy,
      setLocked: function (v) { locked = !!v; enable(!busy); },
      get step() { return i; },
      get shift() { return k; }
    };
  }

  g.PVPad = { mount: mount };
})(window);
