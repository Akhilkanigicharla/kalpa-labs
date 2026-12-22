/* PinVeil demo page: set a test PIN, then unlock with Shuffle, Earphones (Earphone Shift) or Phone Veil.
   The test PIN lives only in this tab's memory as a salted hash; nothing is stored or sent anywhere. */
(function () {
  "use strict";
  var C = window.PinVeilCore, $ = function (id) { return document.getElementById(id); };
  var pad = $("pad"), msg = $("msg"), note = $("modeNote"), ears = $("ears"), earsBox = $("earsBox");
  var phoneBox = $("phoneBox"), phoneLink = $("phoneLink"), again = $("again"), restart = $("restart");
  var stepSet = $("stepSet"), stepUnlock = $("stepUnlock"), title = $("padTitle");
  var record = null, fails = 0, timer = null, stopPhone = null, mode = "shuffle", sender = null, pairGen = 0;
  var NOTES = {
    shuffle: "The numbers jump to new places after every tap. A camera that sees only your hand learns nothing.",
    shift: "Put your earphones in. Before each tap you hear a number. Add it to your digit and tap the last digit of the answer (7 + 5 = 12, so tap 2).",
    veil: "This screen shows blank keys. Your own phone shows where the numbers are. Tap the same spot here."
  };

  // channel id for Phone Veil: random, from the crypto source
  var id = Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(8)), function (b) { return (b + 256).toString(16).slice(1); }).join("");
  pad.setAttribute("channel", id);
  phoneLink.href = "phone#" + id;

  function say(text, kind) { msg.textContent = text; msg.className = "msg" + (kind ? " " + kind : ""); }

  function speak(n) {
    if (!("speechSynthesis" in window)) { say("This browser can't speak. Try Phone Veil instead.", "bad"); return; }
    speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance("Add " + n);
    u.lang = "en-IN"; u.rate = 0.95;
    speechSynthesis.speak(u);
  }

  function setMode(m) {
    mode = m;
    document.querySelectorAll(".mode").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.mode === m)); });
    note.textContent = NOTES[m];
    if (record) pad.setAttribute("mode", m);
    earsBox.classList.toggle("hidden", m !== "shift" || !record);
    phoneBox.classList.toggle("hidden", m !== "veil" || !record);
    if (stopPhone) { stopPhone(); stopPhone = null; }
    if (m === "veil" && record) { stopPhone = window.PinVeilPhone($("phone"), id); pairPhone(); } else { sender = null; pairGen++; }
    if (m === "shift" && record) pad.lock(!ears.checked);
    camera();
  }

  // Cross-device Phone Veil: a fresh encrypted pairing every time Phone Veil is chosen (see src/relay.js).
  function pairPhone() {
    var gen = ++pairGen, box = $("pairQr"), pm = $("pairMsg");
    box.textContent = ""; pm.textContent = ""; pm.className = "msg"; sender = null;
    window.PinVeilRelay.create().then(function (pair) {
      if (gen !== pairGen) return;
      var link = pair.link(new URL("phone", location.href).href);
      var R = window.KalpaRender, doc = new DOMParser().parseFromString(R.svg(R.matrix(link, "M")), "image/svg+xml");
      box.appendChild(document.importNode(doc.documentElement, true));
      sender = new window.PinVeilRelay.Sender(pair);
      sender.onerror = function () {
        if (gen !== pairGen) return;
        pm.textContent = "Phone pairing isn't reachable from here. The view below still works on this device.";
        pm.className = "msg bad";
      };
      pad.announce();
    }).catch(function () { pm.textContent = "This browser can't make a secure pairing code."; pm.className = "msg bad"; });
  }

  function camera() {
    var pos = pad.positions, labels = pad.seenLabels, cells = $("camGrid").children, order = {};
    pos.forEach(function (p, i) { order[p] = (order[p] ? order[p] + "," : "") + (i + 1); });
    var slotOf = [0, 1, 2, 3, 4, 5, 6, 7, 8, -1, 9, -2];
    for (var i = 0; i < cells.length; i++) {
      var s = slotOf[i], hit = s >= 0 && order[s];
      cells[i].textContent = hit ? "#" + order[s] : "";
      cells[i].classList.toggle("hit", !!hit);
    }
    var m = record ? mode : "shuffle", len = pad.length;
    $("camLabels").textContent = labels === null ? "no numbers (the screen showed blank keys)" : (labels.length ? labels.join(" ") : "nothing yet");
    $("leftHand").textContent = C.candidates(m, "hand", len).toLocaleString("en-IN");
    $("leftScreen").textContent = C.candidates(m, "screen", len).toLocaleString("en-IN");
  }

  function lockFor(ms) {
    pad.lock(true);
    var end = Date.now() + ms;
    clearInterval(timer);
    timer = setInterval(function () {
      var left = Math.ceil((end - Date.now()) / 1000);
      if (left <= 0) { clearInterval(timer); pad.lock(false); say("You can try again."); return; }
      say("Too many wrong tries. Wait " + left + " s.", "bad");
    }, 250);
  }

  pad.addEventListener("pinveil-change", camera);
  pad.addEventListener("pinveil-layout", function (e) { if (sender && mode === "veil") sender.send(e.detail); });
  pad.addEventListener("pinveil-shift", function (e) { if (mode === "shift" && record && ears.checked) speak(e.detail.shift); });
  pad.addEventListener("pinveil-done", function (e) {
    var pin = e.detail.pin;
    pad.lock(true);
    if (!record) {
      say("Saving your test PIN…");
      C.hashPin(pin).then(function (r) {
        record = r;
        stepSet.removeAttribute("aria-current"); stepUnlock.setAttribute("aria-current", "step");
        title.textContent = "2. Unlock with your test PIN";
        say("Test PIN saved in this tab only. Now pick a way to hide it and unlock.", "ok");
        restart.classList.remove("hidden");
        pad.setAttribute("mode", mode); // resets the pad
        setMode(mode);
        pad.lock(mode === "shift" && !ears.checked);
      }).catch(function () { say("This browser can't do secure hashing. Please update it.", "bad"); });
      return;
    }
    say("Checking…");
    // Every answer takes at least 700 ms, right or wrong, so the time to reply says nothing (idea from MotionShield, MIT).
    var asked = Date.now();
    C.verifyPin(pin, record).then(function (ok) {
      return new Promise(function (res) { setTimeout(function () { res(ok); }, Math.max(0, 700 - (Date.now() - asked))); });
    }).then(function (ok) {
      camera();
      if (ok) { fails = 0; say("Unlocked. Now look at what the camera got.", "ok"); return; }
      fails++;
      var wait = C.lockoutMs(fails);
      if (wait) lockFor(wait); else say("Wrong PIN. " + (5 - fails) + " tries left before a short wait.", "bad");
      setTimeout(function () { if (!wait) { pad.reset(); camera(); } }, 900);
    });
  });

  document.querySelectorAll(".mode").forEach(function (b) { b.addEventListener("click", function () { setMode(b.dataset.mode); if (record) say(""); }); });
  ears.addEventListener("change", function () { pad.lock(!ears.checked); if (ears.checked && pad.shift !== null) speak(pad.shift); });
  again.addEventListener("click", function () { if (pad.shift !== null) speak(pad.shift); });
  $("tryAgain").addEventListener("click", function () { if (!record) return; pad.reset(); if (mode === "shift") pad.lock(!ears.checked); camera(); say(""); });
  restart.addEventListener("click", function () {
    record = null; fails = 0; clearInterval(timer);
    stepUnlock.removeAttribute("aria-current"); stepSet.setAttribute("aria-current", "step");
    title.textContent = "1. Pick a test PIN (4 digits)";
    restart.classList.add("hidden");
    pad.setAttribute("mode", "shuffle");
    setMode(mode); pad.lock(false); say("");
  });

  // theme: light, dark, or follow the phone
  $("theme").addEventListener("click", function () {
    var root = document.documentElement, dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem("pinveil-theme", root.dataset.theme); } catch (e) { /* private mode: fine */ }
  });
  try { var t = localStorage.getItem("pinveil-theme"); if (t === "light" || t === "dark") document.documentElement.dataset.theme = t; } catch (e) { /* ignore */ }

  setMode("shuffle");
})();
