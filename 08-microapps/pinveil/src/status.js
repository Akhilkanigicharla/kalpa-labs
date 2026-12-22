/* Status page: reads GET /health ({ok, version, checks}) through src/api.js. The server answers 503 with the same body
   when a check fails. If the check can't be reached at all, the page says "unknown" rather than guessing. */
(function (g) {
  "use strict";
  var d = g.document, S = g.PVSite, A = g.PVApi, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  if (!$("statusBig")) return;
  var NAMES = { store: "Data store", secret: "Server key (PINVEIL_SECRET)" };
  var WORD = { ok: ["Working", "ok"], missing: ["Not set up", "bad"], error: ["Failing", "bad"], degraded: ["Slow", "warn"], down: ["Down", "bad"] };
  var timer = null, busy = false;

  function big(kind, title, text) {
    $("statusBig").className = "status-big " + kind;
    $("statusLed").className = "led " + (kind === "ok" ? "on" : kind === "bad" ? "err" : "wait");
    $("statusTitle").textContent = title;
    $("statusText").textContent = text;
  }
  function rows(checks, reached) {
    var list = $("checks"); S.clear(list);
    var api = reached ? ["Answering", "ok"] : ["Unknown", "unknown"];
    list.appendChild(h("li", null, h("span", null, "API at /pinveil/api/v1"), h("span", { class: "pill " + api[1] }, api[0])));
    Object.keys(NAMES).forEach(function (k) {
      var v = checks && checks[k], w = v ? (WORD[v] || [String(v), "warn"]) : ["Unknown", "unknown"];
      list.appendChild(h("li", null, h("span", null, NAMES[k]), h("span", { class: "pill " + w[1] }, w[0])));
    });
  }
  function check() {
    if (busy) return;
    busy = true; $("again").disabled = true; $("statusBig").setAttribute("aria-busy", "true");
    A.health().then(function (r) { show(r, true); }, function (err) {
      if (err.body && err.body.checks) show(err.body, true);
      else { big("unknown", "Unknown", "We couldn't reach the status check from here. That can be your connection or ours, so this page won't guess."); rows(null, false); $("version").textContent = "unknown"; }
    }).then(function () {
      busy = false; $("again").disabled = false; $("statusBig").removeAttribute("aria-busy");
      $("checked").textContent = S.time(new Date().toISOString());
      clearTimeout(timer); timer = setTimeout(check, 60000);
    });
  }
  function show(r, reached) {
    if (r.ok) big("ok", "All systems working", "PIN entry, pairing and the dashboard can run.");
    else big("bad", "Not working right now", "The API answers, but a check below is failing, so PIN entry won't start. Nothing already saved is lost.");
    rows(r.checks, reached);
    $("version").textContent = r.version || "unknown";
  }
  $("again").addEventListener("click", check);
  g.addEventListener("online", check);
  check();
})(window);
