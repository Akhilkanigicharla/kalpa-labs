/* Kalpa pay sheet, part 1 of 3: the payments this browser has started. An order and its signed claim are kept here before any
   money moves, so a closed page or a lost connection is finished by itself on the next visit: no payment ID, nothing to type.
   Where an order stands comes only from our server's own word (body.status). Anything else means "unknown", and unknown is never
   shown as "not paid" and never forgotten. Used by the sheet's frame (frame.js) and the app's page (sheet.js). */
(function () {
  "use strict";
  var KEY = "kalpa-open-orders", MONTH = 30 * 86400000, REUSE = 20 * 60000, memo = {}, lost = {};
  // lost[k]: this browser refused to store k (private window, storage full), so this tab's memory is the only true copy.
  function read(k) { if (lost[k]) return memo[k]; try { return localStorage.getItem(k); } catch (e) { return memo[k] || null; } }
  function write(k, v) { memo[k] = v; try { localStorage.setItem(k, v); lost[k] = false; } catch (e) { lost[k] = true; } }
  function json(k) { try { return JSON.parse(read(k) || "null"); } catch (e) { return null; } }

  function list() {
    var all = json(KEY);
    return (Array.isArray(all) ? all : []).filter(function (o) { return o && o.order_id && o.claim && Date.now() - o.at < MONTH; });
  }
  function keepAll(all) { write(KEY, JSON.stringify(all.slice(0, 8))); }
  function save(o) { keepAll([o].concat(list().filter(function (x) { return x.order_id !== o.order_id; }))); }
  function drop(id) { keepAll(list().filter(function (x) { return x.order_id !== id; })); }
  function mark(id, more) { var o = list().filter(function (x) { return x.order_id === id; })[0]; if (o) save(Object.assign(o, more)); }

  // The answer is always {status, body}; status 0 = no connection or no answer in time.
  function post(url, body, ms) {
    return fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout ? AbortSignal.timeout(ms || 20000) : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, body: j }; }); })
      .catch(function () { return { status: 0, body: {} }; });
  }
  function keep(unlock) { write("kalpa-unlock:" + unlock.item, JSON.stringify(unlock)); }
  function unlockOf(name) { return json("kalpa-unlock:" + name); }

  // The buyer paid on this order: it is done, and no other approved PayPal order for these apps may be charged by itself any more.
  function settled(id) {
    drop(id);
    keepAll(list().map(function (o) { return Object.assign(o, { take: false }); }));
  }
  // Asks where one order stands: paid, open, pending, refused, over (refunded or ended), lost (its claim no longer fits), unknown.
  function check(o) {
    return post("/apps/api/resume", { provider: o.provider, order_id: o.order_id, claim: o.claim, take: o.take !== false }).then(function (r) {
      var b = r.body, out = function (state) { return { state: state, order: o, error: b.error }; };
      if (b.paid && b.unlock) { keep(b.unlock); settled(o.order_id); return { state: "paid", order: o, unlock: b.unlock, payment_id: b.payment_id }; }
      if (b.status === "refunded" || b.status === "expired") { drop(o.order_id); return out("over"); }
      if (b.status === "refused") { mark(o.order_id, { take: false, refused: true }); return out("refused"); }
      if (b.status === "open" || b.status === "pending") return out(b.status);
      return out(b.status === "not_ours" ? "lost" : "unknown");
    });
  }
  // Every order the buyer really tried to pay, newest first and one at a time, so only one can ever be finished. Stops at the
  // first paid one; else tells of one on its way, else of one we could not check, else of the newest.
  function resume(unlocks) {
    var mine = list().filter(function (o) { return o.opened && (!unlocks || unlocks.indexOf(o.unlocks) >= 0); }), seen = [];
    function next() {
      if (!mine.length) return Promise.resolve(null);
      return check(mine.shift()).then(function (r) { seen.push(r); return r.state === "paid" ? r : next(); });
    }
    return next().then(function (paid) { return paid || takeWant(unlocks || []); }).then(function (r) {
      var by = function (s) { return seen.filter(function (x) { return x.state === s; })[0]; };
      return r || by("pending") || by("unknown") || seen[0] || null;
    });
  }
  // An order for the same offer that is still fresh is used again: one order can be paid only once, so a second press never pays
  // twice. A refused one is not: the next try needs its own.
  function fresh(item) { return list().filter(function (o) { return o.item === item && !o.refused && Date.now() - o.at < REUSE; })[0] || null; }

  // The buyer left for the full payment page: what they were doing, and which payment (if any) this browser already had.
  function saveWant(unlocks, want) { var u = unlockOf(unlocks); write("kalpa-pay-want", JSON.stringify({ at: Date.now(), unlocks: unlocks, want: want || null, had: u ? u.pid : "" })); }
  function takeWant(unlocks) {
    var w = json("kalpa-pay-want"), u = w && unlocks.indexOf(w.unlocks) >= 0 && Date.now() - w.at < 7200000 ? unlockOf(w.unlocks) : null;
    if (!u || u.pid === w.had) return Promise.resolve(null);
    return post("/apps/api/unlock", { unlock: u }, 6000).then(function (r) {
      if (!r.body.ok) return null;
      write("kalpa-pay-want", "null");
      return { state: "paid", order: { want: w.want }, unlock: u, payment_id: u.pid };
    });
  }
  // This browser's own random name, so pressing "Open it here" again after a lost answer is not a second use (open.js).
  function device() {
    var d = json("kalpa-device");
    if (!d) { d = Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(16)), function (n) { return (n + 256).toString(16).slice(1); }).join(""); write("kalpa-device", JSON.stringify(d)); }
    return d;
  }

  window.KalpaOrders = { list: list, save: save, mark: mark, post: post, keep: keep, unlockOf: unlockOf, check: check, resume: resume, fresh: fresh, settled: settled, saveWant: saveWant, device: device };
})();
