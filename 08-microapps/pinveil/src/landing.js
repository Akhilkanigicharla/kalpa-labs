/* The landing page's live sandbox, the "what a camera sees" panel and the pricing switch.
   Sandbox: POST /demo/enrol makes a throwaway one-hour project with one user, "demo", whose PIN is the test PIN typed
   here (the server keeps only a salted, peppered hash). Each "Open keypad" starts a session in the chosen mode, mounts
   the server-drawn pad (PVApi.mount), and when the pad says done the page asks POST /verify, exactly as a business
   server would, and shows that answer. The demo key is a test key for that one throwaway project and lives only in
   this tab's memory. All API calls go through src/api.js. */
(function (g) {
  "use strict";
  var d = g.document, A = g.PVApi, S = g.PVSite, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  if (!$("sandbox")) return;

  var MODE_TEXT = {
    shuffle: "Every key gets a new digit after every tap. The digits are a picture from the server, so the page itself never knows them.",
    shift: "Before each tap you hear a number in your earphones. Add it to your digit and tap the last digit of the answer: 7 + 5 = 12, so tap 2.",
    veil: "The keys here stay blank. Scan the code with your phone: only your phone shows where the digits are."
  };
  var st = { key: null, keyExp: 0, length: 4, mode: "shuffle", pad: null, busy: false, taps: [] };

  // ---------- step 1: the test PIN ----------
  function pinProblem(v) {
    if (!v) return "Type a test PIN first.";
    if (!/^\d+$/.test(v)) return "Use digits only.";
    if (v.length < 4 || v.length > 8) return "Use 4 to 8 digits.";
    var n = v.split("").map(Number);
    var run = function (step) { return n.every(function (x, i) { return i === 0 || x === (n[i - 1] + step + 10) % 10; }); };
    if (run(0) || run(1) || run(-1)) return "That's one of the first PINs a thief tries. Pick a less obvious one.";
    for (var k = 1; k <= v.length / 2; k++) if (v.length % k === 0 && v === v.slice(0, k).repeat(v.length / k)) return "Repeating patterns are easy to guess. Pick another.";
    return "";
  }
  var pin = $("sbPin"), pinErr = $("sbPinErr"), msg = $("sbMsg");
  var debounce = null;
  function showPinErr(force) {
    var p = pinProblem(pin.value.trim());
    if (!force && !pin.value) p = "";
    pinErr.textContent = p;
    pin.setAttribute("aria-invalid", p ? "true" : "false");
    return !p;
  }
  pin.addEventListener("input", function () {
    pin.value = pin.value.replace(/\D/g, "").slice(0, 8);
    clearTimeout(debounce);
    debounce = setTimeout(function () { if (pin.getAttribute("aria-invalid") === "true" || pin.value.length >= 4) showPinErr(false); }, 300);
  });
  pin.addEventListener("blur", function () { if (pin.value) showPinErr(true); });

  function say(text, kind) { msg.textContent = text; msg.className = "msg" + (kind ? " " + kind : ""); }
  function stepTo(n) {
    d.querySelectorAll("#sbStepper li").forEach(function (li) {
      var k = Number(li.dataset.step);
      if (k === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
      li.classList.toggle("done", k < n);
    });
  }

  // ---------- mode switch ----------
  function setMode(m) {
    st.mode = m;
    d.querySelectorAll("#sbModes button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.mode === m)); });
    $("sbModeNote").textContent = MODE_TEXT[m];
    $("sbEars").classList.toggle("hidden", m !== "shift");
    cam.reset();
  }
  d.querySelectorAll("#sbModes button").forEach(function (b) {
    b.addEventListener("click", function () { setMode(b.dataset.mode); if (st.pad && !st.busy) openPad(); });
  });

  // ---------- resting / errors ----------
  function resting(on, why) {
    $("sbResting").classList.toggle("hidden", !on);
    $("sbForm").classList.toggle("hidden", on);
    if (on && why) $("sbRestWhy").textContent = why;
  }
  function apiTrouble(err) {
    if (err && err.status === 503) { resting(true, "Server checking is switched off right now, so the sandbox can't run. Nothing you typed was kept."); return; }
    if (err && err.status === 429) { say("Too many sandboxes from this connection in the last hour. Try again later; the rest of the page works.", "warn"); return; }
    if (err && err.code === "weak_pin") { pinErr.textContent = err.message; pin.setAttribute("aria-invalid", "true"); pin.focus(); return; }
    if (err && err.status === 401) { st.key = null; stepTo(1); say("The sandbox expired after an hour. Pick a test PIN again.", "warn"); return; }
    say((err && err.message) || "Something went wrong. Nothing was lost; try again.", "bad");
  }

  $("sbForm").addEventListener("submit", function (e) {
    e.preventDefault();
    if (st.busy || !showPinErr(true)) { if (!st.busy) pin.focus(); return; }
    var v = pin.value.trim(), btn = $("sbSet");
    st.busy = true; btn.disabled = true; btn.textContent = "Setting…";
    say("Making a throwaway sandbox…");
    A.demo.enrol(v).then(function (r) {
      st.key = r.secret_key; st.keyExp = Date.parse(r.expires_at) || Date.now() + 3600e3; st.length = v.length;
      pin.value = ""; pin.setAttribute("aria-invalid", "false");
      say("Test PIN set. The sandbox lasts an hour.", "ok");
      $("sbStart").disabled = false;
      stepTo(2);
      return openPad();
    }).catch(apiTrouble).then(function () { st.busy = false; btn.disabled = false; btn.textContent = "Set test PIN"; });
  });
  $("sbRetryRest").addEventListener("click", function () { resting(false); say(""); });

  // ---------- live session timeline + Phone Veil pairing badge ----------
  // Every step the pad and "your server" take, as it happens. Only positions and states: never a digit or the layout.
  var tl = (function () {
    var list = $("sbTimeline"), badge = $("sbPair"), t0 = 0;
    var PAIR = { waiting: "Phone: waiting for a scan", claimed: "Phone: scanned, compare the code", confirmed: "Phone: paired", expired: "Phone: code expired", rejected: "Phone: pairing refused" };
    function add(text, tone) {
      var e = $("sbTlEmpty"); if (e) e.remove();
      var secs = t0 ? ((Date.now() - t0) / 1000).toFixed(1) : "0.0";
      var li = h("li", { class: "fresh" + (tone ? " " + tone : "") }, h("time", null, "+" + secs + " s"), h("span", null, text));
      list.appendChild(li);
      if (list.children.length > 40) list.removeChild(list.firstChild);
      list.scrollTop = list.scrollHeight;
    }
    return {
      start: function (ses, mode) {
        S.clear(list); t0 = Date.now();
        add("Your server made session …" + String(ses.session).slice(-6) + " (POST /sessions, " + { shuffle: "Shuffle", shift: "Earphones", veil: "Phone Veil" }[mode] + "). It closes in 3 minutes.");
        badge.classList.toggle("hidden", mode !== "veil");
        if (mode === "veil") this.pair("waiting");
      },
      pair: function (p) { if (!p || !PAIR[p]) return; badge.dataset.pairing = p; $("sbPairText").textContent = PAIR[p]; },
      add: add
    };
  })();
  function onPadState(x) {
    if (x.mode === "veil" && x.pairing) tl.pair(x.pairing);
    var n = (x.count || 0) + 1;
    if (x.phase === "pairing" && x.pairing === "waiting") tl.add("Pairing code shown. Waiting for a phone to scan it (60 seconds, one use).");
    else if (x.phase === "pairing" && x.pairing === "claimed") tl.add("A phone scanned the code. Both screens show a 4-digit match code to compare.");
    else if (x.phase === "ready" && x.mode === "veil" && x.count === 0) tl.add("Codes match. Only the phone shows the layout; this screen's keys are blank.", "ok");
    else if (x.phase === "ready" && x.mode !== "veil") tl.add("New layout drawn by the server for digit " + n + " of " + x.length + (x.mode === "shift" ? ", with a fresh spoken number." : "."));
    else if (x.phase === "finished") tl.add("All " + x.length + " taps sent as key positions. The pad never knew the digits.");
    else if (x.phase === "expired") { tl.add("The session closed before the PIN was finished.", "bad"); }
    else if (x.phase === "rejected") tl.add("Pairing refused: the codes didn't match, so the session ended.", "bad");
    else if (x.phase === "error") tl.add("Stopped: " + (x.code === "locked" ? "the PIN is locked." : x.code === "network" ? "couldn't reach the server." : "something went wrong."), "bad");
  }

  // ---------- step 2-3: a keypad session ----------
  function speak(n) {
    if (!g.speechSynthesis || !g.SpeechSynthesisUtterance) return;
    try { g.speechSynthesis.cancel(); var u = new g.SpeechSynthesisUtterance(String(n)); u.rate = 0.9; g.speechSynthesis.speak(u); } catch (e) { /* no voice */ }
  }
  function openPad() {
    if (!st.key) { stepTo(1); pin.focus(); return Promise.resolve(); }
    if (Date.now() > st.keyExp) { st.key = null; stepTo(1); say("The sandbox expired after an hour. Pick a test PIN again.", "warn"); return Promise.resolve(); }
    if (st.mode === "shift" && !$("sbEarsOk").checked) { say("Tick “My earphones are in” first: the numbers are spoken out loud.", "warn"); $("sbEarsOk").focus(); return Promise.resolve(); }
    if (st.pad) { st.pad.destroy(); st.pad = null; }
    $("sbAnswer").classList.add("hidden");
    cam.reset();
    var device = $("device"), btn = $("sbStart");
    btn.disabled = true;
    device.setAttribute("aria-busy", "true");
    return A.demo.session(st.key, st.mode).then(function (ses) {
      stepTo(3);
      st.length = ses.length || st.length;
      tl.start(ses, st.mode);
      var left = Math.max(30, Math.round((Date.parse(ses.expires_at) - Date.now()) / 1000)) || 180;
      st.pad = A.mount(device, {
        session: ses.session, token: ses.token, mode: ses.mode, length: ses.length, pairUrl: ses.pair_url, expiresIn: left,
        onTap: function (slot, i) { cam.tap(slot, i); tl.add("Tap " + i + ": key position " + cam.where(slot) + " sent. No digit leaves the page."); },
        onSpeak: speak,
        onState: function (x) { if (x.phase === "ready" && st.mode === "shift" && typeof x.k === "number") speak(x.k); onPadState(x); },
        onRestart: function () { openPad(); },
        onDone: function (r) { verify(r.session); },
        onError: function (e) { if (e.code === "expired" || e.code === "network") say(e.message, "warn"); }
      });
      say(st.mode === "veil" ? "Scan the code with your phone to start." : "Type your test PIN on the keypad.", "");
    }).catch(apiTrouble).then(function () { btn.disabled = false; btn.textContent = "New keypad"; device.removeAttribute("aria-busy"); });
  }
  $("sbStart").addEventListener("click", function () { openPad(); });
  $("sbEarsOk").addEventListener("change", function () { if (this.checked && st.key && st.mode === "shift") openPad(); });
  $("sbChange").addEventListener("click", function () {
    if (st.pad) { st.pad.destroy(); st.pad = null; }
    st.key = null; $("sbStart").disabled = true; $("sbAnswer").classList.add("hidden"); stepTo(1); say(""); pin.focus();
  });

  var RESULT = {
    match: ["Unlocked", "ok", "Your server got “match”. That's the only place the result exists."],
    no_match: ["Wrong PIN", "bad", "Your server got “no_match”."],
    locked: ["Locked", "bad", "Too many wrong tries. Your server got “locked”."]
  };
  function verify(sid) {
    A.demo.verify(st.key, sid).then(function (r) {
      var R = RESULT[r.result] || ["Done", "", ""];
      var extra = r.result === "no_match" ? " " + r.attempts_left + (r.attempts_left === 1 ? " try" : " tries") + " left before the PIN locks." : "";
      if (r.retry_after_s) extra += " Wait " + r.retry_after_s + " seconds before the next try.";
      $("sbVerdict").textContent = R[0];
      $("sbVerdict").className = "verdict " + R[1];
      $("sbVerdictNote").textContent = R[2] + extra;
      $("sbJson").textContent = JSON.stringify(r, null, 2);
      $("sbAnswer").classList.remove("hidden");
      tl.add("Your server asked POST /verify: " + r.result + (r.result === "no_match" ? ", " + r.attempts_left + " tries left." : "."), R[1]);
      say(R[0] + ".", R[1]);
    }).catch(apiTrouble);
  }

  // ---------- what a camera sees ----------
  var cam = (function () {
    var cells = Array.prototype.slice.call(d.querySelectorAll("#camGrid .camcell"));
    // grid cells: slots 0-8, then [fn] [slot 9] [fn]
    var cellOf = function (slot) { return slot === 9 ? 10 : slot; };
    var where = function (slot) { var c = cellOf(slot); return "row " + (Math.floor(c / 3) + 1) + ", col " + (c % 3 + 1); };
    var taps = [];
    function render() {
      cells.forEach(function (c, n) {
        var hits = taps.map(function (t, i) { return cellOf(t) === n ? i + 1 : 0; }).filter(Boolean);
        c.textContent = hits.join(" ");
        c.classList.toggle("hit", hits.length > 0);
      });
      var total = Math.pow(10, st.length).toLocaleString("en-US");
      $("camPos").textContent = taps.length ? taps.map(where).join(" · ") : "nothing yet";
      $("camHand").textContent = total;
      if (st.mode === "shuffle") {
        $("camDigits").textContent = "the digit under each tap";
        $("camScreen").textContent = "1";
        $("camNote").textContent = "Shuffle alone does not stop a camera that sees your hand and the screen together. That's what the other two modes are for.";
      } else if (st.mode === "shift") {
        $("camDigits").textContent = "digits that are each off by a number only you heard";
        // the spoken number is 0-9, uniform and fresh per tap (pen test F3), so a tapped digit says nothing about the real one
        $("camScreen").textContent = total;
        $("camNote").textContent = "Each spoken number is 0 to 9, drawn fresh for every tap, so the key a camera sees tells it nothing about your digit: every PIN is still possible. Holds only while nobody hears the numbers.";
      } else {
        $("camDigits").textContent = "none: the keys are blank";
        $("camScreen").textContent = total;
        $("camNote").textContent = "Holds only while no camera also sees your phone's screen.";
      }
    }
    return {
      tap: function (slot) { taps.push(slot); render(); },
      where: where,
      reset: function () { taps = []; render(); }
    };
  })();

  setMode("shuffle");

  // ---------- pricing: monthly or yearly ----------
  d.querySelectorAll("#billing button").forEach(function (b) {
    b.addEventListener("click", function () {
      var yearly = b.dataset.period === "year";
      d.querySelectorAll("#billing button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      d.querySelectorAll("[data-month]").forEach(function (el) { el.textContent = yearly ? el.dataset.year : el.dataset.month; });
      d.querySelectorAll("[data-per]").forEach(function (el) { el.textContent = yearly ? el.dataset.perYear : el.dataset.per; });
    });
  });
})(window);
