/* Phone Veil view. Two ways in:
   - #r=<room>&k=<key> from the QR code on another device: poll the encrypted relay (src/relay.js), decrypt here.
   - #<16 hex> from the "open in a new window" link: same-browser BroadcastChannel.
   The key is wiped from the address bar at once, so it isn't left in history or on a screenshot. */
(function () {
  "use strict";
  var hash = location.hash || "", host = document.getElementById("phone");
  if (hash) history.replaceState(null, "", location.pathname);
  if (/^#[0-9a-f]{16}$/.test(hash)) { window.PinVeilPhone(host, hash.slice(1)); return; }
  window.PinVeilRelay.parse(hash).then(function (pair) {
    if (!pair) { host.textContent = "Scan the code on the PinVeil keypad to open this view."; return; }
    var show = window.PinVeilView(host);
    var rx = new window.PinVeilRelay.Receiver(pair, function (m) { show(m); if (m.t === "done" || m.t === "expired") rx.stop(); });
    rx.onerror = function () { show({ t: "error" }); };
    window.addEventListener("pagehide", function () { rx.stop(); });
  }).catch(function () { host.textContent = "This pairing code isn't valid. Scan the code again."; });
})();
