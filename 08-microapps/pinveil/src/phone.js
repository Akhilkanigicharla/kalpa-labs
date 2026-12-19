/* Phone Veil view: joins the keypad's private channel named in the address (#<id>). */
(function () {
  "use strict";
  var id = (location.hash || "").slice(1);
  var host = document.getElementById("phone");
  if (!/^[0-9a-f]{16}$/.test(id)) { host.textContent = "Open this from the keypad's \"phone view\" link."; return; }
  window.PinVeilPhone(host, id);
})();
