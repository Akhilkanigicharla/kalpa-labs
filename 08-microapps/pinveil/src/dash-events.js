/* Dashboard Events view, live (dashboard/index.html #v-events): the event log and the webhook delivery log, each polled
   every 5 s while the view is open and the tab visible (PVApi.poller sends the last ETag, so a quiet project gets a bodiless
   304). New rows slide in highlighted and are announced politely; "Pause" stops the polling. Each delivery row shows the
   attempt, the HTTP answer, the time it took and the next retry, with "Send again" (20 a minute, server-side).
   dash.js calls PVDashEvents.attach(bridge) once; the bridge brings cur(), guard(), errorBox(), plural(), setBusy(). */
(function (g) {
  "use strict";
  var d = g.document, S = g.PVSite, A = g.PVApi, D = A.dash, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  var EVERY = g.PV_POLL_MS || 5000;   // tests shorten it
  var TYPE = { "pin.verified": "PIN right", "pin.failed": "PIN wrong", "pin.locked": "Locked", "pairing.rejected": "Pairing refused", "account.unlocked": "Unlocked by you", "webhook.test": "Test event" };
  var tone = function (t) { return t === "pin.verified" ? "ok" : /failed|locked|rejected/.test(t) ? "bad" : "unknown"; };

  function attach(B) {
    if (!$("evRows")) return null;
    var st = { tab: "events", mode: "live", type: "all", rows: [], dl: [], more: false, loading: false, paused: false, seen: null, dseen: null, poll: null, pid: null };

    // newest first; the polled first page wins over older copies of the same id
    function merge(fresh, old) {
      var by = {}, out = [];
      fresh.concat(old).forEach(function (r) { if (r && r.id && !by[r.id]) { by[r.id] = 1; out.push(r); } });
      return out.sort(function (a, b) { return a.id < b.id ? 1 : a.id > b.id ? -1 : 0; });
    }
    function stamp(text) { $("evUpdated").textContent = text; }
    function liveLabel() {
      var b = $("evPause");
      b.textContent = st.paused ? "Resume live updates" : "Pause live updates";
      b.setAttribute("aria-pressed", String(st.paused));
      $("evLive").classList.toggle("paused", st.paused);
      $("evLiveText").textContent = st.paused ? "Paused" : "Live";
    }
    function skeleton(tb, cols) {
      S.clear(tb);
      for (var i = 0; i < 4; i++) tb.appendChild(h("tr", { class: "skel-row", "aria-hidden": "true" }, h("td", { colspan: String(cols) }, h("span", { class: "skel" }))));
    }
    function stop() { if (st.poll) { st.poll.stop(); st.poll = null; } }
    function start() {
      stop();
      var p = B.cur(); if (!p || st.paused) return;
      var path = st.tab === "events" ? D.eventsPath(p.id, st.mode) : D.deliveriesPath(p.id, st.mode), tab = st.tab, pid = p.id;
      st.poll = A.poller(path, EVERY, function (r) {
        if (B.cur() !== p || tab !== st.tab || pid !== p.id) return;
        S.clear($("evErr"));
        if (tab === "events") { got(r, "rows", "seen", drawRows); if (st.rows.length <= 25) st.more = !!r.has_more; }
        else got(r, "dl", "dseen", drawDeliveries);
        $("evMore").classList.toggle("hidden", !(tab === "events" && st.more));
        stamp("Updated " + S.time(new Date().toISOString()));
      }, function (e) {
        if (B.guard(e)) { stop(); return; }
        if (e.status === 429) stamp("Slowing down: the server asked us to wait " + (e.retryAfter || 60) + " seconds.");
        else B.errorBox($("evErr"), e, function () { S.clear($("evErr")); start(); });
      });
    }
    function got(r, key, seenKey, draw) {
      var list = (r && r.data) || [], fresh = [];
      if (st[seenKey]) list.forEach(function (x) { if (!st[seenKey][x.id]) fresh.push(x.id); });
      st[key] = merge(list, st[key]);
      st[seenKey] = st[seenKey] || {};
      st[key].forEach(function (x) { st[seenKey][x.id] = 1; });
      draw(fresh);
      if (fresh.length) $("evNews").textContent = B.plural(fresh.length, key === "rows" ? "new event" : "new delivery attempt") + ".";
    }

    function drawRows(fresh) {
      var tb = $("evRows"); S.clear(tb);
      var rows = st.rows.filter(function (e) { return st.type === "all" || e.type === st.type; });
      $("evEmpty").classList.toggle("hidden", rows.length > 0);
      $("evEmptyText").textContent = st.rows.length ? "None of the loaded events are of that type." : "No " + st.mode + " events yet. They appear here within a few seconds of a PIN entry finishing, a PIN locking or you unlocking one.";
      $("evCount").textContent = st.rows.length ? "Showing " + rows.length + " of " + B.plural(st.rows.length, "loaded event") + (st.more ? " (more below)" : "") + "." : "";
      rows.forEach(function (e) {
        var x = e.data || {};
        tb.appendChild(h("tr", { class: fresh && fresh.indexOf(e.id) >= 0 ? "fresh" : null },
          h("td", { "data-th": "When" }, h("time", { datetime: e.created }, S.time(e.created))),
          h("td", { "data-th": "Event" }, h("span", { class: "pill " + tone(e.type) }, TYPE[e.type] || e.type)),
          h("td", { "data-th": "User", class: "mono" }, x.user || "-"),
          h("td", { "data-th": "Mode" }, x.mode || "-"),
          h("td", { "data-th": "Tries left", class: "mono" }, x.attempts_left == null ? "-" : String(x.attempts_left))));
      });
    }
    function result(r) {
      if (r.ok) return h("span", { class: "pill ok" }, "Delivered · HTTP " + r.status);
      return h("span", { class: "pill bad" }, r.status ? "Failed · HTTP " + r.status : "No answer");
    }
    function next(r) {
      if (r.ok) return "-";
      if (r.next_retry_at) return h("time", { datetime: r.next_retry_at }, "Retry " + S.time(r.next_retry_at));
      return r.gave_up ? (r.status === 410 ? "Stopped: endpoint said 410 Gone" : "Gave up after 6 tries") : "Not retried (sent by hand)";
    }
    function drawDeliveries(fresh) {
      var tb = $("dlvRows"), p = B.cur(), hook = p && p.webhooks && p.webhooks[st.mode]; S.clear(tb);
      $("dlvEmpty").classList.toggle("hidden", st.dl.length > 0);
      $("dlvEmptyText").textContent = hook ? "No " + st.mode + " webhook deliveries in the last 30 days. Press “Send test event” in Settings to try one." : "No " + st.mode + " webhook is set. Add one in Settings, then deliveries show up here live.";
      $("evCount").textContent = st.dl.length ? B.plural(st.dl.length, "delivery attempt") + ", newest first." : "";
      st.dl.forEach(function (r) {
        var again = null;
        if (hook && r.type !== "webhook.test") {
          again = h("button", { type: "button", class: "btn small quiet" }, "Send again");
          again.addEventListener("click", function () { resend(again, r.event); });
        }
        tb.appendChild(h("tr", { class: fresh && fresh.indexOf(r.id) >= 0 ? "fresh" : null },
          h("td", { "data-th": "When" }, h("time", { datetime: r.at }, S.time(r.at))),
          h("td", { "data-th": "Event" }, h("span", { class: "pill " + tone(r.type) }, TYPE[r.type] || r.type)),
          h("td", { "data-th": "Attempt", class: "mono" }, String(r.attempt) + (r.how === "auto" ? "" : " (" + (r.how === "test" ? "test" : "by hand") + ")")),
          h("td", { "data-th": "Result" }, result(r)),
          h("td", { "data-th": "Took", class: "mono" }, r.ms + " ms"),
          h("td", { "data-th": "Next" }, next(r)),
          h("td", { "data-th": "" }, again || "")));
      });
    }
    function resend(btn, evt) {
      var p = B.cur();
      B.setBusy(btn, true, "Sending…");
      D.resend(p.id, evt, st.mode).then(function (r) {
        S.toast(r.delivered ? "Sent again: your endpoint answered HTTP " + r.status + "." : "Sent again, but your endpoint answered " + (r.status ? "HTTP " + r.status : "nothing") + ".");
        if (st.poll) st.poll.now();
      }).catch(function (e) { if (!B.guard(e)) S.toast(e.message); }).then(function () { B.setBusy(btn, false); });
    }
    function loadMore() {
      var p = B.cur(), last = st.rows[st.rows.length - 1], btn = $("evMore");
      if (st.loading || !last) return;
      st.loading = true; B.setBusy(btn, true, "Loading…");
      D.events(p.id, { mode: st.mode, limit: 25, starting_after: last.id }).then(function (r) {
        st.rows = merge(st.rows, r.data || []); st.more = !!r.has_more; drawRows([]);
      }).catch(function (e) { if (!B.guard(e)) B.errorBox($("evErr"), e, loadMore); })
        .then(function () { st.loading = false; B.setBusy(btn, false); btn.classList.toggle("hidden", !st.more); });
    }
    function draw() {
      var p = B.cur();
      if (!p) return;
      if (st.pid !== p.id) { st.pid = p.id; st.rows = []; st.dl = []; st.seen = st.dseen = null; }
      $("evPanel").hidden = st.tab !== "events"; $("dlvPanel").hidden = st.tab !== "deliveries"; $("evType").hidden = st.tab !== "events";
      $("evNews").textContent = ""; S.clear($("evErr"));
      if (st.tab === "events" && !st.rows.length) skeleton($("evRows"), 5);
      if (st.tab === "deliveries" && !st.dl.length) skeleton($("dlvRows"), 7);
      liveLabel(); stamp(st.paused ? "Live updates are paused." : "Connecting…");
      start();
    }
    function pressGroup(sel, b) { d.querySelectorAll(sel + " button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); }); }
    d.querySelectorAll("#evMode button").forEach(function (b) {
      b.addEventListener("click", function () { st.mode = b.dataset.mode; pressGroup("#evMode", b); st.rows = []; st.dl = []; st.seen = st.dseen = null; draw(); });
    });
    d.querySelectorAll("#evTab button").forEach(function (b) {
      b.addEventListener("click", function () { st.tab = b.dataset.tab; pressGroup("#evTab", b); draw(); });
    });
    d.querySelectorAll("#evType button").forEach(function (b) {
      b.addEventListener("click", function () { st.type = b.dataset.type; pressGroup("#evType", b); drawRows([]); });
    });
    $("evMore").addEventListener("click", loadMore);
    $("evPause").addEventListener("click", function () { st.paused = !st.paused; liveLabel(); if (st.paused) { stop(); stamp("Live updates are paused."); } else draw(); });
    return { draw: draw, stop: stop };
  }
  g.PVDashEvents = { attach: attach };
})(window);
