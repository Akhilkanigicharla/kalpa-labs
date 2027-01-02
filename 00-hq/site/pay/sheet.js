/* Kalpa pay sheet, part 2 of 3: the app's side. Any Kalpa page can sell without leaving the page:
     KalpaPay.open({ group: "mapstory-pro", unlocks: ["mapstory-pro", ...], offer: 0, want: {...}, onPaid(r), onClose() })
   shows /apps/sheet/<group>/ in a see-through frame over the page. r = {unlock, payment_id, want}. "want" is what the buyer was
   doing; it is kept with the order, so a comeback after a closed page gets it back too:
     KalpaPay.resume(["mapstory-pro", ...]) -> {state, unlock, order} or null
   Needs /pay/orders.js, /pay/sheet.css, and frame-src 'self' in the page's own policy. If the frame does not answer in 12 seconds
   the buyer is offered the full checkout page instead, so there is always a way to pay. */
(function () {
  "use strict";
  if (window.KalpaPay) return;
  var box = null, frame = null, now = null, timer = 0;

  function build() {
    box = document.createElement("dialog");
    box.className = "kp-box"; box.setAttribute("aria-label", "Pay");
    var load = document.createElement("div"); load.className = "kp-load";
    var spin = document.createElement("span"); spin.className = "kp-spin"; spin.setAttribute("aria-hidden", "true");
    var words = document.createElement("p"); words.setAttribute("role", "status");
    var full = document.createElement("a"); full.className = "kp-full"; full.textContent = "Open the payment page"; full.hidden = true;
    var x = document.createElement("button"); x.type = "button"; x.className = "kp-x"; x.textContent = "Not now";
    x.addEventListener("click", function () { close(false); });
    full.addEventListener("click", function () { window.KalpaOrders.saveWant(now.unlocks[0], now.want); });
    load.append(spin, words, full, x); box.append(load);
    box.addEventListener("cancel", function (e) { e.preventDefault(); if (frame && box.dataset.on) frame.contentWindow.postMessage({ kalpaPay: "ask-close" }, location.origin); else close(false); });
    document.body.append(box);
  }
  function part(sel) { return box.querySelector(sel); }
  function open(opts) {
    if (now) return;
    now = opts;
    if (!box) build();
    delete box.dataset.on;
    part("p").textContent = "Getting the payment ready…"; part(".kp-spin").hidden = false; part(".kp-full").hidden = true;
    part(".kp-full").href = opts.page || "/apps/pay/" + opts.group + "-intl/";
    frame = document.createElement("iframe");
    frame.className = "kp-frame"; frame.title = "Pay"; frame.allow = "payment *; clipboard-write *";
    frame.src = "/apps/sheet/" + encodeURIComponent(opts.group) + "/" + (opts.side ? "?from=" + opts.side : "");
    box.append(frame);
    box.showModal();
    timer = setTimeout(late, 12000);
  }
  function late() {
    part(".kp-spin").hidden = true; part(".kp-full").hidden = false;
    part("p").textContent = "The payment window is not opening here. Your work is saved; you can pay on the full page and come back.";
  }
  function close(paid) {
    clearTimeout(timer);
    if (frame) frame.remove();
    frame = null;
    var was = now; now = null;
    if (box && box.open) box.close();
    if (!paid && was && was.onClose) was.onClose();
    return was;
  }
  // The buyer closed the sheet with a payment window opened or a payment on its way: keep asking for about four minutes. With storage
  // blocked, the frame's orders come along with its "close", since this page's memory is then the only place left for them.
  function follow(was, n) {
    if (n > 11) return;
    setTimeout(function () {
      if (now) return; // the sheet is open again and looks for itself
      window.KalpaOrders.resume(was.unlocks).then(function (r) {
        if (r && r.state === "paid") { if (was.onPaid) was.onPaid({ unlock: r.unlock, payment_id: r.payment_id, want: r.order.want }); }
        else if (r && (r.state === "pending" || r.state === "unknown" || r.state === "open")) follow(was, n + 1);
      });
    }, 5000 + n * 3000);
  }
  addEventListener("message", function (e) {
    if (!frame || e.source !== frame.contentWindow || e.origin !== location.origin || !e.data || typeof e.data !== "object") return;
    var d = e.data;
    if (d.kalpaPay === "ready") {
      clearTimeout(timer); box.dataset.on = "1";
      frame.contentWindow.postMessage({ kalpaPay: "start", offer: now.offer || 0, want: now.want || null }, location.origin);
      frame.focus();
    } else if (d.kalpaPay === "side") { var o = now; close(true); o.side = d.side; open(o); }
    else if (d.kalpaPay === "close") { (d.orders || []).forEach(window.KalpaOrders.save); var left = close(false); if (d.pending) follow(left, 0); }
    else if (d.kalpaPay === "paid" && d.unlock) { var was = close(true); if (was.onPaid) was.onPaid({ unlock: d.unlock, payment_id: d.payment_id, want: d.want || was.want || null }); }
  });

  window.KalpaPay = { open: open, resume: function (unlocks) { return window.KalpaOrders.resume(unlocks); }, isOpen: function () { return !!now; } };
})();
