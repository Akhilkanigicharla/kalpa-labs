/* Dashboard "Plan and billing" card (dashboard/index.html #billing). Paying uses the Kalpa app checkout that every Kalpa app
   shares (/apps/pay/<offer>/: Razorpay in India, PayPal elsewhere); this file never touches money or card details.
   After paying, the checkout keeps a server-signed unlock in this browser ("kalpa-unlock:pinveil-starter" or "-pro") and sends
   the buyer back to /pinveil/dashboard/#billing. On load (and when the tab comes back into view) we post any unlock we haven't
   applied yet to POST /dash/billing/redeem; the server checks it with the checkout's own signature and refund checks, and the
   plan starts at once, without a reload. "Already paid?" runs the same check by hand.
   dash.js calls PVDashBilling.attach(bridge); the bridge brings plan(), setPlan(p), guard(e), setBusy(). */
(function (g) {
  "use strict";
  var d = g.document, S = g.PVSite, A = g.PVApi, D = A.dash, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  // display prices only: the amount charged comes from the checkout's catalog on the server
  var PRICE = { starter: { in: "₹999", intl: "$19", year: "$190" }, pro: { in: "₹2,999", intl: "$49", year: "$490" } };
  var NAME = { free: "Free", starter: "Starter", pro: "Pro" };
  var RANK = { free: 0, starter: 1, pro: 2 };
  var UNLOCKS = ["pinveil-starter", "pinveil-pro"];
  var DONE_KEY = "pinveil-redeemed";

  function store(k, v) { try { if (v === undefined) return g.localStorage.getItem(k); g.localStorage.setItem(k, v); } catch (e) { return null; } return null; }
  function readUnlock(item) { try { var u = JSON.parse(store("kalpa-unlock:" + item) || "null"); return u && typeof u === "object" && u.item === item ? u : null; } catch (e) { return null; } }
  function done() { try { return JSON.parse(store(DONE_KEY) || "[]"); } catch (e) { return []; } }
  function markDone(pid) { var l = done(); if (l.indexOf(pid) < 0) { l.push(pid); store(DONE_KEY, JSON.stringify(l.slice(-20))); } }
  function day(iso) { return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" }); }
  function tzRegion() { try { var tz = Intl.DateTimeFormat().resolvedOptions().timeZone; return tz === "Asia/Kolkata" || tz === "Asia/Calcutta" ? "in" : "intl"; } catch (e) { return "intl"; } }

  function attach(B) {
    if (!$("billing")) return null;
    var st = { region: store("kl-region") === "in" || store("kl-region") === "intl" ? store("kl-region") : tzRegion(), period: "month", busy: false };

    function msg(text, kind) { var m = $("billMsg"); m.textContent = text || ""; m.className = "msg" + (kind ? " " + kind : ""); }
    function offerId(plan) {
      var o = (B.plan() && B.plan().offers) || {}, p = o[plan] && o[plan][st.region];
      return p ? (st.period === "year" && p.year ? p.year : p.month) : null;
    }
    function draw() {
      var p = B.plan(); if (!p) return;
      var cur = p.plan || "free";
      $("billState").textContent = cur === "free" ? "You're on the Free plan." :
        "You're on " + NAME[cur] + (p.plan_until ? " until " + day(p.plan_until) + ". Pay again before then to keep it going; the new period adds on." : ".");
      $("billPeriodWrap").classList.toggle("hidden", st.region === "in");
      if (st.region === "in") st.period = "month";
      d.querySelectorAll("#billPeriod button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.period === st.period)); });
      var box = $("billOffers"); S.clear(box);
      ["starter", "pro"].forEach(function (plan) {
        if (RANK[plan] < RANK[cur]) return;
        var id = offerId(plan), price = st.region === "in" ? PRICE[plan].in : st.period === "year" ? PRICE[plan].year : PRICE[plan].intl;
        var per = st.period === "year" ? " a year" : " a month";
        var label = (plan === cur ? "Renew " : "Upgrade to ") + NAME[plan] + " · " + price + per;
        box.appendChild(id ? h("a", { class: "btn" + (plan === "pro" ? "" : " quiet"), href: "/apps/pay/" + id + "/", "data-offer": id }, label)
          : h("span", { class: "muted" }, NAME[plan] + " isn't offered here yet."));
      });
      $("billWhere").textContent = st.region === "in" ? "Prices in rupees, paid with UPI or card through Razorpay." :
        "Prices in US dollars, paid through PayPal (card or PayPal balance). In the EU, EEA or UK the checkout may ask you to wait while local VAT is set up.";
      $("billSwitch").textContent = st.region === "in" ? "Not in India? Show US dollars" : "In India? Show rupees";
    }
    // Apply any unlock from the checkout that this browser hasn't applied yet. quiet: no "nothing found" message.
    function redeemAll(quiet) {
      if (st.busy) return Promise.resolve();
      var seen = done(), todo = UNLOCKS.map(readUnlock).filter(function (u) { return u && u.pid && seen.indexOf(u.pid) < 0; });
      if (!todo.length) { if (!quiet) msg("No payment found in this browser. If you paid on another device, open the dashboard there once, or write to hustlerlobo29@gmail.com with your payment ID.", "warn"); return Promise.resolve(); }
      st.busy = true; B.setBusy($("billActivate"), true, "Checking your payment…"); msg("Checking your payment…");
      var chain = Promise.resolve();
      todo.forEach(function (u) {
        chain = chain.then(function () {
          return D.redeem(u).then(function (r) {
            markDone(u.pid);
            if (r.changed) { msg(NAME[r.plan] + " is on" + (r.plan_until ? " until " + day(r.plan_until) : "") + ". Thank you!", "ok"); S.toast(NAME[r.plan] + " is on. Live webhooks and Phone Veil are ready."); }
            else msg("That payment is already applied to this account.", "ok");
            return D.plan().then(function (p) { B.setPlan(p); draw(); });
          }).catch(function (e) {
            if (B.guard(e)) return;
            if (e.status === 409 || e.status === 410) markDone(u.pid);   // used elsewhere, refunded or ended: don't try again on every load
            if (e.status === 503) { msg("Online payments aren't switched on yet. Nothing was charged.", "warn"); return; }
            msg(e.status === 429 && e.retryAfter ? "Too many checks. Try again in " + e.retryAfter + " seconds." : e.message, "bad");
          });
        });
      });
      return chain.then(function () { st.busy = false; B.setBusy($("billActivate"), false); });
    }
    d.querySelectorAll("#billPeriod button").forEach(function (b) {
      b.addEventListener("click", function () { st.period = b.dataset.period; draw(); });
    });
    $("billSwitch").addEventListener("click", function () { st.region = st.region === "in" ? "intl" : "in"; store("kl-region", st.region); draw(); });
    $("billActivate").addEventListener("click", function () { redeemAll(false); });
    d.addEventListener("visibilitychange", function () { if (!d.hidden && B.plan()) redeemAll(true); });
    // the server knows the visitor's country better than the time zone does (same rule as /region.js)
    A.region().then(function (r) { if (r && (r.region === "in" || r.region === "intl") && !store("kl-region")) { st.region = r.region; draw(); } });
    return {
      draw: draw,
      redeem: function () { return redeemAll(true); },
      focus: function () { var c = $("billing"); if (c.scrollIntoView) c.scrollIntoView({ block: "start" }); $("billH").focus(); }
    };
  }
  g.PVDashBilling = { attach: attach };
})(window);
