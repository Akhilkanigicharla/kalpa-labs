/* /apps/open/#<ticket> : turns a paid app on in this browser. The ticket is only used up when the buyer presses the button, so a
   chat app that previews the link costs nothing. After it works the ticket is taken out of the address and the app opens. */
(function () {
  "use strict";
  var ticket = location.hash.slice(1), go = document.getElementById("go"), msg = document.getElementById("msg");
  function say(words, bad) { msg.textContent = words; msg.className = bad ? "bad" : ""; }
  if (!ticket) { go.hidden = true; say("This link is not complete. Open it again from the message, or make a new code on the device where you paid.", true); return; }
  go.addEventListener("click", function () {
    if (go.disabled) return;
    go.disabled = true; say("Opening…");
    window.KalpaOrders.post("/apps/api/move-open", { ticket: ticket, device: window.KalpaOrders.device() }).then(function (r) {
      if (r.body.paid && r.body.unlock) {
        window.KalpaOrders.keep(r.body.unlock);
        history.replaceState(null, "", location.pathname);
        say("Done. Opening " + r.body.app_name + "…");
        location.replace(/^\/[a-z0-9]/i.test(r.body.back || "") ? r.body.back : "/");
        return;
      }
      say(r.status === 0 ? "No connection. Check your internet and press the button again." : r.body.error || "That did not work. Please try again in a minute.", true);
      if (r.status === 0 || r.status === 429 || r.status >= 500) go.disabled = false;
    });
  });
})();
