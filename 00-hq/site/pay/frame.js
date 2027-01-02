/* Kalpa pay sheet, part 3 of 3: inside the frame (/apps/sheet/<group>/). One price, one tick, one button. India: Razorpay's own
   window. Other countries: PayPal's own buttons. The server decides every price and says when a payment is in; this script only
   shows it. After "paid" the frame tells the page around it and is taken away; the buyer copies nothing. */
(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("data").textContent), O = window.KalpaOrders;
  var offer = D.offers[0], want = null, busy = false, pending = false, inWindow = false, making = null, drawn = "", finished = false;
  var $ = function (id) { return document.getElementById(id); };
  var tell = function (m) { if (parent !== window) parent.postMessage(m, location.origin); };
  var VIA = { razorpay: "Razorpay", paypal: "PayPal", dodo: "Dodo Payments" };
  var SAFE = { razorpay: "Paid through Razorpay. We never see your card or UPI PIN.", paypal: "Paid through PayPal, with an account or a card. We never see your card.",
    dodo: "Sold by Dodo Payments for us. Its page shows the final price, with any tax, before you pay." };

  function show(name) { ["buy", "wait", "done"].forEach(function (n) { $(n).hidden = n !== name; }); }
  function say(words, bad) { $("msg").textContent = words || ""; $("msg").className = bad ? "bad" : ""; }
  function waitFor(head, words, again) {
    var first = $("wait").hidden; // the focus moves here once, then stays where the buyer puts it
    show("wait"); $("waitH").textContent = head; $("waitP").textContent = words || ""; $("again").hidden = !again; $("spin").hidden = !!again;
    if (first) $("waitH").focus();
  }
  function ready(on) { busy = !on; $("pay").disabled = !on; }

  function draw() {
    $("price").textContent = offer.price; $("label").textContent = offer.label; $("note").textContent = offer.note;
    $("trust").textContent = SAFE[offer.via];
    var i = D.offers.indexOf(offer), next = D.offers[(i + 1) % D.offers.length];
    $("other").hidden = next === offer; $("other").textContent = "Or " + next.label.toLowerCase() + " for " + next.price;
    var pay = offer.live && offer.via === "razorpay", full = offer.live && offer.via === "dodo", pp = offer.live && offer.via === "paypal" && D.paypal;
    $("pay").hidden = !pay; $("pay").textContent = "Pay " + offer.price;
    $("full").hidden = !full; $("full").textContent = "Pay " + offer.price; $("full").href = offer.page;
    $("paypal").hidden = !pp;
    document.querySelector(".tick").hidden = !(pay || pp);
    say(offer.live ? "" : offer.off);
    if (pp) paypalButtons();
  }

  // The order is made as soon as the box is ticked, so the payment window opens at once. A fresh one is used again: an order can be
  // paid only once, so pressing twice, or trying again, never takes money twice.
  function order() {
    var had = O.fresh(offer.id);
    if (had) { had.want = want; O.save(had); return Promise.resolve(had); }
    if (making && making.item === offer.id) return making;
    var o = offer, pp = o.via === "paypal";
    making = O.post(pp ? "/apps/api/paypal-order" : "/apps/api/order", { item: o.id, age: "yes", sheet: true }).then(function (r) {
      making = null;
      if (!r.body.order_id) throw new Error(r.status === 0 ? "No connection. Nothing was charged. Please try again." : r.body.error || "The payment could not start. Nothing was charged. Please try again.");
      var made = { provider: o.via, item: o.id, unlocks: o.unlocks, order_id: r.body.order_id, claim: r.body.claim, at: Date.now(), want: want, open: r.body };
      O.save(made);
      return made;
    }, function (e) { making = null; throw e; });
    making.item = o.id;
    return making;
  }
  function agreed() {
    var ok = $("ok").checked;
    $("ok").closest(".tick").classList.toggle("miss", !ok);
    if (!ok) { say("Please tick the box first.", true); $("ok").focus(); }
    return ok;
  }

  function paid(unlock, pid, already) {
    if (finished) return;
    finished = true;
    O.keep(unlock);
    $("doneH").textContent = already ? "Pro is already on." : "Paid. Pro is on."; $("doneP").hidden = !!already;
    $("from").textContent = VIA[offer.via];
    show("done"); $("doneH").focus();
    setTimeout(function () { tell({ kalpaPay: "paid", unlock: unlock, payment_id: pid || unlock.pid, want: want }); }, 1300);
  }
  // The payment is on its way, or we can't see it right now: ask again by itself, more slowly each time. Closing loses nothing.
  function follow(o, n, blind) {
    pending = true;
    var lost = blind && n > 3, slow = n >= 5;
    waitFor(lost ? "We can't check your payment right now" : "Confirming your payment…",
      lost ? "Please don't pay again. If your payment went through, Pro turns on by itself as soon as we can see it, even if you close this."
        : slow ? "Your bank is taking its time. You can close this: Pro turns on by itself when the payment is in." : "This takes a few seconds.", lost || slow);
    var next = function () { clearTimeout(t); $("again").onclick = null; O.check(o).then(function (r) { settle(r, o, n + 1); }); };
    var t = setTimeout(next, Math.min(20000, 1200 * Math.pow(1.6, n)));
    $("again").onclick = next;
  }
  // "Nothing was charged" is said only when the payment company refused it, or for a window the buyer closed.
  function settle(r, o, n) {
    if (finished) return;
    if (r.state === "paid") { want = r.order.want || want; paid(r.unlock, r.payment_id); return; }
    if (r.state === "pending" || r.state === "unknown") { follow(o, n, r.state === "unknown"); return; }
    show("buy"); ready(true);
    if (r.state === "open") { say("No payment has reached us. If you closed the window, nothing was charged. If you approved it, Pro turns on by itself."); watch(o, 0); return; }
    say({ over: r.error, refused: "PayPal could not take this payment, so nothing was charged. Please choose another way to pay.",
      lost: "We can't find your last payment from here. If you paid, don't pay again: write to " + D.support + "." }[r.state], true);
  }
  // A UPI approval can arrive after the window is gone: look a few more times without disturbing the buyer.
  function watch(o, n) {
    if (n > 4) return;
    setTimeout(function () { if (!finished) O.check(o).then(function (r) { if (r.state === "paid") settle(r, o, 0); else if (r.state === "open" || r.state === "unknown") watch(o, n + 1); else if (r.state === "pending" && !inWindow) follow(o, 0); }); }, 4000 * (n + 1));
  }
  function confirm(answer, o) { // answer = the server's reply right after the buyer paid
    if (answer.body.paid && answer.body.unlock) { O.settled(o.order_id); paid(answer.body.unlock, answer.body.payment_id); return; }
    follow(o, 0);
  }
  // From here on money can move: keep that with the order, and let the page follow it even if this sheet goes away.
  function opened(o) { o.opened = true; O.save(o); pending = true; }

  // ---------- Razorpay ----------
  function loaded(test, ms) { // resolves when test() is true, or fails after ms
    return new Promise(function (ok, no) { var t0 = Date.now(); (function look() { if (test()) ok(); else if (Date.now() - t0 > ms) no(new Error("late")); else setTimeout(look, 120); })(); });
  }
  function payNow() {
    if (busy || !agreed()) return;
    ready(false); say("Opening the payment window…");
    loaded(function () { return typeof window.Razorpay === "function"; }, 9000).then(order).then(function (o) {
      var a = o.open, sent = false;
      var rz = new window.Razorpay({ key: a.key, amount: a.amount, currency: a.currency, name: a.name, description: a.description, order_id: o.order_id, notes: { item: o.item }, theme: { color: "#2f6a3a" },
        handler: function (r) { sent = true; inWindow = false; waitFor("Confirming your payment…", "This takes a few seconds."); O.post("/apps/api/verify", r).then(function (v) { confirm(v, o); }); },
        modal: { ondismiss: function () { if (!sent) closed(o); } } });
      opened(o); inWindow = true; rz.open(); say("");
    }).catch(function (e) {
      ready(true);
      if (e.message !== "late") { say(e.message, true); return; }
      say("The payment window did not load. Use the full payment page instead:", true); $("full").hidden = false; $("full").textContent = "Open the payment page"; $("full").href = offer.page;
    });
  }
  // The window was closed without an answer. A UPI payment can still be on its way, so look before saying anything about money.
  function closed(o) {
    inWindow = false; say("Checking…");
    O.check(o).then(function (r) { settle(r, o, 0); });
  }

  // ---------- PayPal ----------
  function paypalButtons() {
    if (drawn === offer.id) return;
    drawn = offer.id;
    $("paypal").replaceChildren();
    if (!document.getElementById("ppsdk")) {
      var s = document.createElement("script");
      s.id = "ppsdk"; s.nonce = D.nonce; s.setAttribute("data-csp-nonce", D.nonce);
      s.src = "https://www.paypal.com/sdk/js?client-id=" + encodeURIComponent(D.paypal.id) + "&currency=" + D.paypal.currency + "&intent=capture&components=buttons&disable-funding=credit,paylater";
      document.head.append(s);
    }
    var mine = offer.id, last = null;
    loaded(function () { return window.paypal && window.paypal.Buttons; }, 12000).then(function () {
      if (drawn !== mine) return;
      return window.paypal.Buttons({
        style: { shape: "pill", height: 50, label: "pay" },
        onInit: function (d, a) { var set = function () { if ($("ok").checked) a.enable(); else a.disable(); $("paypal").classList.toggle("shut", !$("ok").checked); }; set(); $("ok").addEventListener("change", set); },
        onClick: function () { agreed(); },
        createOrder: function () { say(""); return order().then(function (o) { last = o; opened(o); inWindow = true; return o.order_id; }); },
        onApprove: function (d) {
          inWindow = false;
          waitFor("Confirming your payment…", "This takes a few seconds.");
          return O.post("/apps/api/paypal-capture", { order_id: d.orderID }).then(function (v) {
            if (v.status !== 409) { confirm(v, last); return; }
            O.mark(last.order_id, { take: false, refused: true }); // this order is spent; the next press makes a new one
            settle({ state: "refused" }, last, 0);
          });
        },
        onCancel: function () { inWindow = false; O.mark(last.order_id, { take: false }); closed(last); },
        onError: function (e) {
          inWindow = false;
          if (last) { closed(last); return; }
          show("buy"); say((e && /charged/.test(e.message) && e.message) || "PayPal could not start. Nothing was charged. Please try again.", true);
        }
      }).render("#paypal");
    }).catch(function () {
      if (drawn !== mine) return;
      drawn = ""; $("paypal").hidden = true; $("full").hidden = false; $("full").textContent = "Pay with PayPal"; $("full").href = offer.page;
    });
  }

  // ---------- start ----------
  function names() { return D.offers.map(function (o) { return o.unlocks; }); }
  // Is there anything to pay at all? Offers go from the most to the least, so owning this one or a better one ends it here; owning a
  // lesser one (30 days) does not stop the buyer from getting more (lifetime). An order that was tried is looked at first.
  function before() {
    var best = names().slice(0, D.offers.indexOf(offer) + 1), had = best.map(O.unlockOf).filter(Boolean)[0];
    var tried = O.list().some(function (o) { return o.opened && names().indexOf(o.unlocks) >= 0; });
    if (!had && !tried) return Promise.resolve(null);
    waitFor("Checking your last payment…");
    return (had ? O.post("/apps/api/unlock", { unlock: had }, 8000) : Promise.resolve({ status: 200, body: {} })).then(function (r) {
      if (r.body.ok) return { state: "own", unlock: had };
      if (r.status !== 200) return { state: "blind" };
      return tried ? O.resume(names()) : null;
    });
  }
  function begin() {
    before().then(function (r) {
      if (r && r.state === "own") paid(r.unlock, r.unlock.pid, true);
      else if (r && r.state === "blind") {
        waitFor("We can't check your Pro right now", "You paid before, so please don't pay again. Try once more in a minute.", true);
        $("again").onclick = begin;
      } else if (r && ["paid", "pending", "unknown", "lost"].indexOf(r.state) >= 0) settle(r, r.order, 0);
      else { show("buy"); $("h").focus(); }
    });
  }
  function start(m) { want = m.want; offer = D.offers[m.offer] || D.offers[0]; draw(); begin(); }
  function leave() { if (!finished) tell({ kalpaPay: "close", pending: pending, orders: O.list() }); }
  $("pay").addEventListener("click", payNow);
  $("ok").addEventListener("change", function () { $("ok").closest(".tick").classList.remove("miss"); say(""); if ($("ok").checked && offer.live && offer.via !== "dodo") order().catch(function () { /* the button says it when pressed */ }); });
  $("other").addEventListener("click", function () { if (busy) return; offer = D.offers[(D.offers.indexOf(offer) + 1) % D.offers.length]; draw(); });
  $("side").addEventListener("click", function () { tell({ kalpaPay: "side", side: $("side").dataset.side }); });
  $("full").addEventListener("click", function () { O.saveWant(offer.unlocks, want); });
  $("x").addEventListener("click", leave);
  addEventListener("keydown", function (e) { if (e.key === "Escape") leave(); });
  document.body.addEventListener("click", function (e) { if (e.target === document.body && !busy && !inWindow) leave(); });
  addEventListener("message", function (e) {
    if (e.source !== parent || e.origin !== location.origin || !e.data) return;
    if (e.data.kalpaPay === "start") start(e.data); else if (e.data.kalpaPay === "ask-close") leave();
  });
  tell({ kalpaPay: "ready" });
})();
