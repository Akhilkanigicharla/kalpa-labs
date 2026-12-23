/* Phone Veil, the phone side (phone.html). The big screen's QR code opens https://…/pinveil/phone#s=<session>&p=<pair code>.
   1. Read s and p from the #fragment and wipe it from the address bar at once (not kept in history or screenshots).
   2. POST /pair (works once, within 60 s): shows the business name and a 4-digit match code.
   3. The person checks the big screen shows the same code and confirms there. Then this page polls GET /phone and draws
      where each digit is for the current step, large. It never takes taps: those happen on the big screen.
   Every API call goes through src/api.js. */
(function (g) {
  "use strict";
  var d = g.document, S = g.PVSite, A = g.PVApi, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  var view = $("view");
  if (!view) return;
  var CELLS = [0, 1, 2, 3, 4, 5, 6, 7, 8, null, 9, null];
  var m = /^#s=([A-Za-z0-9_-]{8,64})&p=([A-Za-z0-9_-]{8,64})$/.exec(g.location.hash || "");
  try { g.history.replaceState(null, "", g.location.pathname); } catch (e) { /* old browser */ }

  function state(text) { $("state").textContent = text; }
  function show(id) { ["vPair", "vMatch", "vKeys", "vEnd"].forEach(function (x) { $(x).classList.toggle("hidden", x !== id); }); }
  function end(title, text) { $("endTitle").textContent = title; $("endText").textContent = text; show("vEnd"); state(""); stop = true; }
  var stop = false, lastI = -1, fails = 0;

  if (!m) { $("scanArt").classList.remove("hidden"); end("Scan the code on the keypad", "This page opens from the code on a PinVeil keypad. Scan it with your phone's camera to start."); return; }
  var s = m[1], p = m[2], q = null, len = 4;

  show("vPair"); state("Connecting to the keypad…");
  A.pad.pair(s, p).then(function (r) {
    q = r.phone; len = r.length || 4;
    $("merchant").textContent = r.merchant || "this keypad";
    $("sas").textContent = r.sas;
    $("sas").setAttribute("aria-label", "Match code " + String(r.sas).split("").join(" "));
    show("vMatch"); state("Waiting for you to confirm the codes match on the big screen…");   // wording fits every pad's button labels (site: "Codes match", SDK: "They match")
    poll();
  }).catch(function (err) {
    if (err.code === "pair_reused") end("This code was already used", "For your safety the keypad stopped. Start again on the big screen for a new code.");
    else if (err.status === 404 || err.status === 410) end("This code has expired", "Pairing codes work once, for 60 seconds. Start again on the big screen.");
    else if (err.status === 503) end("PinVeil is resting", "The server isn't taking pairings right now. Use another way to pay or sign in, or try again later.");
    else end("Couldn't connect", err.message || "Check your connection and scan the code again.");
  });

  function dots(i) {
    var box = $("progress"); S.clear(box);
    for (var n = 0; n < len; n++) box.appendChild(h("span", { class: "dot" + (n < i ? " on" : "") }));
    box.setAttribute("aria-label", i + " of " + len + " digits entered");
  }
  function grid(layout) {
    var box = $("grid"); S.clear(box);
    CELLS.forEach(function (slot) {
      if (slot === null) { box.appendChild(h("span", { class: "bigcell fn", "aria-hidden": "true" })); return; }
      var row = slot === 9 ? 4 : Math.floor(slot / 3) + 1, col = slot === 9 ? 2 : slot % 3 + 1;
      box.appendChild(h("span", { class: "bigcell", role: "img", "aria-label": "Row " + row + ", column " + col + ": " + layout[slot] }, layout[slot]));
    });
  }
  function poll() {
    if (stop) return;
    A.pad.phone(s, q).then(function (r) {
      fails = 0;
      if (r.done) { dots(len); return end("All done", "You can put your phone away. The keypad tells the business whether the PIN was right; this phone never knows."); }
      if (r.confirmed && r.layout) {
        if (r.i !== lastI) { lastI = r.i; grid(r.layout); dots(r.i); if (g.navigator.vibrate) { try { g.navigator.vibrate(10); } catch (e) { /* ignore */ } } }
        show("vKeys"); state("Find your digit here, then tap the same spot on the big screen.");
      }
      setTimeout(poll, 900);
    }).catch(function (err) {
      if (err.status === 404 || err.status === 410) return end("This keypad has closed", "The PIN entry ended or timed out. Start again on the big screen if you need to.");
      if (err.status === 409) return end("Pairing was cancelled", "The big screen said the codes didn't match, so it stopped. Start again there.");
      fails += 1; state("Can't reach PinVeil. Trying again…");
      setTimeout(poll, Math.min(8000, 1000 * Math.pow(2, fails)));
    });
  }
  g.addEventListener("pagehide", function () { stop = true; S.clear($("grid")); });
})(window);
