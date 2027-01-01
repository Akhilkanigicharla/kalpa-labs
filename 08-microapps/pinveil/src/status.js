/* Status page, live: asks GET /health ({ok, status, version, checked_at, store_ms, checks}) every 30 s while the tab is
   visible and right away when it comes back or goes online. Shows each check, the round trip this browser saw, a strip of
   the last 30 checks made from this browser (kept in sessionStorage, never sent anywhere), and the incident history from
   status/incidents.json (a hand-kept file, read as plain text). Unreachable reads "unknown", never a guess. */
(function (g) {
  "use strict";
  var d = g.document, S = g.PVSite, A = g.PVApi, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  if (!$("statusBig")) return;
  var EVERY = 30000, KEEP = 30, SLOW_MS = 1500, STORE = "pinveil-status-checks";
  var NAMES = { store: "Data store", secret: "Server key (PINVEIL_SECRET)", webhooks: "Webhook delivery" };
  var WORD = { ok: ["Working", "ok"], missing: ["Not set up", "bad"], error: ["Failing", "bad"], backlog: ["Delayed", "warn"], degraded: ["Slow", "warn"], down: ["Down", "bad"] };
  var timer = null, busy = false, history = [];
  try { history = JSON.parse(g.sessionStorage.getItem(STORE) || "[]").slice(-KEEP); } catch (e) { history = []; }

  function big(kind, title, text) {
    $("statusBig").className = "status-big " + kind;
    $("statusLed").className = "led " + (kind === "ok" ? "on" : kind === "bad" ? "err" : "wait");
    $("statusTitle").textContent = title;
    $("statusText").textContent = text;
  }
  function rows(r, reached, ms) {
    var list = $("checks"); S.clear(list);
    var api = !reached ? ["Unknown", "unknown"] : ms > SLOW_MS ? ["Slow · " + ms + " ms", "warn"] : ["Answering · " + ms + " ms", "ok"];
    list.appendChild(h("li", null, h("span", null, "API at /pinveil/api/v1"), h("span", { class: "pill " + api[1] }, api[0])));
    Object.keys(NAMES).forEach(function (k) {
      var v = r && r.checks && r.checks[k], w = v ? (WORD[v] || [String(v), "warn"]) : ["Unknown", "unknown"];
      if (k === "store" && v === "ok" && typeof r.store_ms === "number") w = ["Working · " + r.store_ms + " ms", "ok"];
      list.appendChild(h("li", null, h("span", null, NAMES[k]), h("span", { class: "pill " + w[1] }, w[0])));
    });
  }
  function remember(kind, ms) {
    history.push({ at: Date.now(), kind: kind, ms: ms });
    history = history.slice(-KEEP);
    try { g.sessionStorage.setItem(STORE, JSON.stringify(history)); } catch (e) { /* private mode: keep it in memory */ }
    drawSpark();
  }
  function drawSpark() {
    var box = $("spark"); S.clear(box);
    history.forEach(function (c) {
      var bar = h("i", { class: c.kind === "ok" ? (c.ms > SLOW_MS ? "slow" : "") : c.kind === "warn" ? "slow" : "bad", title: S.time(new Date(c.at).toISOString()) + ": " + (c.kind === "ok" ? c.ms + " ms" : c.kind) });
      bar.style.height = Math.max(6, Math.min(28, Math.round((c.ms || 400) / 60))) + "px";
      box.appendChild(bar);
    });
    var good = history.filter(function (c) { return c.kind === "ok" || c.kind === "warn"; }).length;
    $("sparkText").textContent = history.length ? good + " of " + history.length + " checks from this browser answered" + (history.length < KEEP ? " (this visit)." : ".") : "No checks yet.";
  }
  function show(r, ms) {
    var st = r.status || (r.ok ? "operational" : "down");
    if (st === "operational") big("ok", "All systems working", "PIN entry, pairing, webhooks and the dashboard can run.");
    else if (st === "degraded") big("warn", "Working, with delays", "PIN entry works. Webhooks are running late and are being retried; none are lost.");
    else big("bad", "Not working right now", "The API answers, but a check below is failing, so PIN entry won't start. Nothing already saved is lost.");
    rows(r, true, ms);
    $("version").textContent = r.version || "unknown";
    remember(st === "operational" ? "ok" : st === "degraded" ? "warn" : "bad", ms);
  }
  function check() {
    if (busy) return;
    busy = true; $("again").disabled = true; $("statusBig").setAttribute("aria-busy", "true");
    var t0 = Date.now();
    A.health().then(function (r) { show(r, Date.now() - t0); }, function (err) {
      if (err.body && err.body.checks) show(err.body, Date.now() - t0);
      else {
        big("unknown", "Unknown", "We couldn't reach the status check from here. That can be your connection or ours, so this page won't guess.");
        rows(null, false, 0); $("version").textContent = "unknown"; remember("unknown", 0);
      }
    }).then(function () {
      busy = false; $("again").disabled = false; $("statusBig").removeAttribute("aria-busy");
      $("checked").textContent = S.time(new Date().toISOString());
      clearTimeout(timer); timer = setTimeout(tick, EVERY);
    });
  }
  function tick() { if (d.hidden) { clearTimeout(timer); timer = setTimeout(tick, EVERY); return; } check(); }

  // ---- incident history (plain text from status/incidents.json) ----
  var STATE = { investigating: "Investigating", identified: "Cause found", monitoring: "Fixed, watching", resolved: "Resolved" };
  function incidents() {
    var box = $("incidents");
    A.incidents().then(function (data) {
      var list = (data && Array.isArray(data.incidents) ? data.incidents : []).slice(0, 20);
      S.clear(box);
      $("incUpdated").textContent = data && data.updated ? "History updated " + String(data.updated).slice(0, 10) + "." : "";
      if (!list.length) { box.appendChild(h("li", { class: "empty small" }, h("p", null, "No incidents in the last 90 days."))); return; }
      list.forEach(function (x) {
        var ups = h("ol", { class: "timeline" });
        (Array.isArray(x.updates) ? x.updates : []).slice(0, 12).forEach(function (u) {
          ups.appendChild(h("li", null, h("time", { datetime: String(u.at || "") }, u.at ? S.time(String(u.at)) : ""), h("span", null, String(u.text || "").slice(0, 500))));
        });
        box.appendChild(h("li", { class: "card" },
          h("h3", null, String(x.title || "Incident").slice(0, 120), " ", h("span", { class: "pill " + (x.status === "resolved" ? "ok" : x.impact === "major" ? "bad" : "warn") }, STATE[x.status] || "Update")),
          h("p", { class: "muted small" }, (x.started ? "Started " + S.time(String(x.started)) : "") + (x.resolved ? " · resolved " + S.time(String(x.resolved)) : "")),
          ups));
      });
    }).catch(function () {
      S.clear(box).appendChild(h("li", { class: "note warn" }, h("p", null, "The incident history didn't load. The live checks above still work."),
        h("button", { type: "button", class: "btn small quiet", onclick: incidents }, "Retry")));
    });
  }

  $("again").addEventListener("click", check);
  g.addEventListener("online", check);
  d.addEventListener("visibilitychange", function () { if (!d.hidden) check(); });
  drawSpark();
  check();
  incidents();
})(window);
