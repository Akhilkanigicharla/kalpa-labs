/* Kalpa pay sheet, part 1 of 3: the payment this browser has started. An order and its signed claim are kept here before any
   money moves, so a closed page or a lost connection is finished by itself on the next visit: no payment ID, nothing to type.
   Used by the sheet's frame (frame.js) and by the app's page (sheet.js). Talks only to this site. */
(function () {
  "use strict";
  var KEY = "kalpa-open-orders", MONTH = 30 * 86400000, REUSE = 20 * 60000, memo = {};
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return memo[k] || null; } }
  function write(k, v) { memo[k] = v; try { localStorage.setItem(k, v); } catch (e) { /* private window: this tab still knows */ } }
  function list() {
    var all;
    try { all = JSON.parse(read(KEY) || "[]"); } catch (e) { all = []; }
    return (Array.isArray(all) ? all : []).filter(function (o) { return o && o.order_id && o.claim && Date.now() - o.at < MONTH; });
  }
  function save(o) { write(KEY, JSON.stringify([o].concat(list().filter(function (x) { return x.order_id !== o.order_id; })).slice(0, 8))); }
  function drop(id) { write(KEY, JSON.stringify(list().filter(function (x) { return x.order_id !== id; }))); }

  // The answer is always {status, body}; status 0 = no connection or no answer in time.
  function post(url, body, ms) {
    return fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout ? AbortSignal.timeout(ms || 20000) : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, body: j }; }); })
      .catch(function () { return { status: 0, body: {} }; });
  }
  function keep(unlock) { write("kalpa-unlock:" + unlock.item, JSON.stringify(unlock)); }
  function unlockOf(name) { try { return JSON.parse(read("kalpa-unlock:" + name) || "null"); } catch (e) { return null; } }

  // What the buyer was doing when they left for a full payment page (no order of ours to ask about there).
  function saveWant(unlocks, want) { write("kalpa-pay-want", JSON.stringify({ at: Date.now(), unlocks: unlocks, want: want || null })); }
  function takeWant(unlocks) {
    var w; try { w = JSON.parse(read("kalpa-pay-want") || "null"); } catch (e) { w = null; }
    if (!w || Date.now() - w.at > 7200000 || unlocks.indexOf(w.unlocks) < 0) return null;
    var u = unlockOf(w.unlocks);
    if (!u) return null;
    write("kalpa-pay-want", "null");
    return { state: "paid", order: { want: w.want }, unlock: u };
  }

  // Asks where one order stands. "paid" keeps the unlock and forgets the order; "over" (refunded, not ours) only forgets it.
  function check(o) {
    return post("/apps/api/resume", { provider: o.provider, order_id: o.order_id, claim: o.claim }).then(function (r) {
      if (r.body.paid && r.body.unlock) { keep(r.body.unlock); drop(o.order_id); return { state: "paid", order: o, unlock: r.body.unlock, payment_id: r.body.payment_id }; }
      if (r.status === 202) return { state: "pending", order: o };
      if (r.status === 200) return { state: "open", order: o };
      if (r.status >= 400 && r.status < 500 && r.status !== 429) { drop(o.order_id); return { state: "over", order: o, error: r.body.error }; }
      return { state: "unknown", order: o };
    });
  }
  // Every order for these unlocks, newest first: the first paid one wins; else a pending one; else the newest answer.
  function resume(unlocks) {
    var mine = list().filter(function (o) { return !unlocks || unlocks.indexOf(o.unlocks) >= 0; });
    return Promise.all(mine.map(check)).then(function (all) {
      var by = function (s) { return all.filter(function (x) { return x.state === s; })[0]; };
      return by("paid") || (unlocks && takeWant(unlocks)) || by("pending") || by("unknown") || all[0] || null;
    });
  }
  // An order for the same offer that is still fresh is used again: one order can be paid only once, so a second press never pays twice.
  function fresh(item) { return list().filter(function (o) { return o.item === item && Date.now() - o.at < REUSE; })[0] || null; }

  window.KalpaOrders = { list: list, save: save, drop: drop, post: post, keep: keep, unlockOf: unlockOf, check: check, resume: resume, fresh: fresh, saveWant: saveWant };
})();
