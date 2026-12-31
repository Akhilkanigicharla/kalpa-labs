/* "Use it on another phone or computer", for a browser that has the app paid for: a code to scan (works once, 15 minutes), the same
   link to copy, and a mail to the address on the receipt. KalpaMove.fill(box, unlock) draws it; nothing is asked until pressed.
   Needs /pay/orders.js; loads /pay/qr.min.js when the code is wanted. */
(function () {
  "use strict";
  var post = function (u, b) { return window.KalpaOrders.post(u, b); };
  function el(tag, cls, words) { var e = document.createElement(tag); if (cls) e.className = cls; if (words) e.textContent = words; return e; }
  function button(words) { var b = el("button", "btn", words); b.type = "button"; return b; }
  function script(src) {
    return new Promise(function (ok, no) { var s = el("script"); s.src = src; s.onload = ok; s.onerror = no; document.head.append(s); });
  }
  function qr() { return window.kalpaQr ? Promise.resolve() : script("/pay/qr.min.js"); }

  function fill(box, unlock) {
    if (box.dataset.pid === unlock.pid) return;
    box.dataset.pid = unlock.pid;
    var make = button("Open Pro on another device"), mail = button("Mail me a link"), code = el("div", "kp-code"), msg = el("p", "small muted"), timer = 0;
    msg.setAttribute("role", "status"); msg.setAttribute("aria-live", "polite");
    var row = el("div", "row"); row.append(make, mail);
    box.replaceChildren(row, code, msg);
    function say(words) { msg.textContent = words; }
    make.addEventListener("click", function () {
      make.disabled = true; say("Making a private code…");
      Promise.all([post("/apps/api/move-link", { unlock: unlock }), qr().catch(function () { return null; })]).then(function (r) {
        make.disabled = false;
        if (!r[0].body.url) { say(r[0].status === 0 ? "No connection. Please try again." : r[0].body.error || "That did not work. Please try again."); return; }
        draw(r[0].body.url);
      });
    });
    function draw(url) {
      clearTimeout(timer);
      var copy = button("Copy the link");
      copy.addEventListener("click", function () {
        navigator.clipboard.writeText(url).then(function () { copy.textContent = "Copied"; }, function () { say("Copying is blocked here. Scan the code instead."); });
      });
      code.replaceChildren();
      if (window.kalpaQr) { var p = window.kalpaQr(url); p.setAttribute("aria-label", "Code that opens Pro on another device"); code.append(p); }
      code.append(copy);
      code.scrollIntoView({ block: "nearest" });
      make.textContent = "Make a new code";
      say("Point the other phone's camera at the code and press the button it opens. It works once, for 15 minutes.");
      timer = setTimeout(function () { code.replaceChildren(); say("The code has ended. Make a new one when you need it."); }, 15 * 60000);
    }
    var WHY = { off: "Mail is not on yet. Use the code instead.", no_email: "There is no email on your receipt. Use the code instead.", enough: "We have mailed this link 3 times already. Use the code instead.", failed: "The mail did not go. Use the code, or try again later." };
    mail.addEventListener("click", function () {
      mail.disabled = true; say("Sending…");
      post("/apps/api/move-mail", { unlock: unlock }).then(function (r) {
        if (r.body.sent) { say("Sent to the email on your receipt. The link works on 3 devices for 30 days."); return; }
        mail.disabled = r.body.reason === "off" || r.body.reason === "no_email" || r.body.reason === "enough";
        say(WHY[r.body.reason] || r.body.error || "No connection. Please try again.");
      });
    });
  }
  window.KalpaMove = { fill: fill };
})();
