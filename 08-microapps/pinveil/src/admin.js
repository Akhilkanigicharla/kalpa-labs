/* PinVeil owner admin page (admin/index.html; Kalpa standard admin-page-12 + ENG 146-147). Kalpa admins only: the admin
   token is typed here, kept in this tab's sessionStorage, and sent as a Bearer header on every call; the server checks it
   every time (a hidden page is not a lock). Shows: customers with joined / last seen / plan / status and a search bar, a
   read-only view of what a customer sees (logged first by the server), plan by hand, sign-in help link, pause/unpause,
   errors with who hit them, feature switches without a deploy, and the admin log. No innerHTML; all text via PVSite.h. */
(function (g) {
  "use strict";
  var d = g.document, S = g.PVSite, A = g.PVApi, AD = A.admin, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  if (!$("tokenForm")) return;
  var KEY = "pinveil-admin-token", token = null, current = null;
  var SW = { sessions: ["PIN sessions", "New PIN entries for every business"], demo: ["Landing sandbox", "The public try-it pad"],
    signups: ["New sign-ups", "Creating new PinVeil accounts"], webhooks: ["Webhook delivery", "Events still recorded; sending waits"] };
  var PLAN = { free: "Free", starter: "Starter", pro: "Pro" };

  function day(iso) { return iso ? S.time(iso) : "never"; }
  function store(v) { try { if (v === null) g.sessionStorage.removeItem(KEY); else if (v !== undefined) g.sessionStorage.setItem(KEY, v); return g.sessionStorage.getItem(KEY); } catch (e) { return null; } }
  function msg(id, text, kind) { var m = $(id); m.textContent = text || ""; m.className = "msg" + (kind ? " " + kind : ""); }
  function busy(btn, on, label) { if (on) { btn.dataset.label = btn.textContent; btn.textContent = label; btn.disabled = true; btn.setAttribute("aria-busy", "true"); } else { btn.textContent = btn.dataset.label || btn.textContent; btn.disabled = false; btn.removeAttribute("aria-busy"); } }
  function trouble(e, box, retry) {
    if (e && (e.status === 401 || e.status === 404)) { lock(e.status === 404 ? "Admin isn't switched on for this site (no admin token set)." : "That token wasn't accepted."); return; }
    if (box) {
      var again = retry ? h("button", { type: "button", class: "btn small quiet" }, "Try again") : null;
      if (again) again.addEventListener("click", retry);
      S.clear(box).appendChild(h("div", { class: "note warn", role: "alert" }, h("p", null, e.message || "Something went wrong."), again));
    }
    else S.toast(e.message || "Something went wrong.");
  }
  function confirmDanger(title, text, action) {
    return new Promise(function (resolve) {
      var dlg = $("dlgConfirm"), go = $("cfGo"), reason = $("cfReason");
      $("cfTitle").textContent = title; $("cfText").textContent = text; go.textContent = action; reason.value = "";
      function end(v) { go.onclick = $("cfNo").onclick = dlg.oncancel = null; S.closeDialog(dlg); resolve(v ? { reason: reason.value.trim() } : null); }
      go.onclick = function () { end(true); }; $("cfNo").onclick = function () { end(false); };
      dlg.oncancel = function (e) { e.preventDefault(); end(false); };
      S.openDialog(dlg); $("cfNo").focus();
    });
  }

  // ---------- lock ----------
  function lock(why) {
    token = null; store(null);
    $("app").classList.add("hidden"); $("lockBtn").classList.add("hidden"); $("tokenForm").classList.remove("hidden");
    $("tokenErr").textContent = why || ""; $("tokenIn").value = ""; $("tokenIn").focus();
  }
  $("tokenForm").addEventListener("submit", function (e) {
    e.preventDefault();
    var v = $("tokenIn").value.trim(), btn = $("tokenBtn");
    if (v.length < 32) { $("tokenErr").textContent = "The admin token is at least 32 characters."; $("tokenIn").setAttribute("aria-invalid", "true"); return; }
    $("tokenIn").setAttribute("aria-invalid", "false"); $("tokenErr").textContent = "";
    busy(btn, true, "Checking…");
    AD.switches(v).then(function (sw) { token = v; store(v); open(sw); }).catch(function (err) {
      $("tokenErr").textContent = err.status === 404 ? "Admin isn't switched on for this site (no admin token set)." : err.status === 429 ? err.message : "That token wasn't accepted.";
    }).then(function () { busy(btn, false); });
  });
  $("lockBtn").addEventListener("click", function () { lock("Locked. Type the token to open again."); });

  function open(sw) {
    $("tokenForm").classList.add("hidden"); $("app").classList.remove("hidden"); $("lockBtn").classList.remove("hidden");
    drawSwitches(sw); loadCustomers(""); loadErrors(); loadLog();
  }

  // ---------- switches ----------
  function drawSwitches(sw) {
    var box = $("switches"); S.clear(box); box.removeAttribute("aria-busy");
    Object.keys(SW).forEach(function (k) {
      var on = sw[k] !== false, b = h("button", { type: "button", role: "switch", class: "switch" + (on ? " on" : ""), "aria-checked": String(on), "aria-describedby": "sw-" + k }, on ? "On" : "Paused");
      b.addEventListener("click", function () { flip(k, !on, b); });
      box.appendChild(h("div", { class: "sw-row" }, h("div", null, h("strong", null, SW[k][0]), h("p", { class: "muted small", id: "sw-" + k }, SW[k][1])), b));
    });
  }
  function flip(k, to, b) {
    var go = to ? Promise.resolve({}) : confirmDanger("Pause " + SW[k][0].toLowerCase() + "?", "Customers see a plain “paused for now” message until you switch it back on. No deploy needed.", "Pause");
    go.then(function (ok) {
      if (!ok) return;
      var body = {}; body[k] = to;
      busy(b, true, "Saving…");
      AD.setSwitches(token, body).then(function (sw) { drawSwitches(sw); msg("swMsg", SW[k][0] + (to ? " is on again." : " is paused."), to ? "ok" : "warn"); loadLog(); })
        .catch(function (e) { busy(b, false); trouble(e); });
    });
  }

  // ---------- customers ----------
  function skeleton(tb, cols) { S.clear(tb); for (var i = 0; i < 3; i++) tb.appendChild(h("tr", { class: "skel-row", "aria-hidden": "true" }, h("td", { colspan: String(cols) }, h("span", { class: "skel" })))); }
  function loadCustomers(qq) {
    skeleton($("custRows"), 6); S.clear($("custErr"));
    AD.owners(token, qq).then(function (r) {
      var tb = $("custRows"); S.clear(tb);
      $("custEmpty").classList.toggle("hidden", r.data.length > 0);
      $("custCount").textContent = "(" + r.total + ")";
      r.data.forEach(function (o) {
        var view = h("button", { type: "button", class: "btn small quiet" }, "View");
        view.addEventListener("click", function () { showOwner(o.id); });
        tb.appendChild(h("tr", null,
          h("th", { scope: "row", "data-th": "Business" }, o.name, h("span", { class: "mono muted small" }, " " + o.id)),
          h("td", { "data-th": "Joined" }, day(o.created)), h("td", { "data-th": "Last seen" }, day(o.last_seen)),
          h("td", { "data-th": "Plan" }, PLAN[o.plan] + (o.plan_until ? " until " + day(o.plan_until) : "")),
          h("td", { "data-th": "Status" }, h("span", { class: "pill " + (o.blocked ? "bad" : "ok") }, o.blocked ? "Paused" : "Active")),
          h("td", { "data-th": "" }, view)));
      });
    }).catch(function (e) { S.clear($("custRows")); trouble(e, $("custErr"), function () { loadCustomers(qq); }); });
  }
  $("searchForm").addEventListener("submit", function (e) { e.preventDefault(); loadCustomers($("searchIn").value.trim()); });

  function showOwner(id) {
    var box = $("detail"); box.classList.remove("hidden"); $("helpOut").classList.add("hidden"); msg("detMsg", "Loading…");
    AD.owner(token, id).then(function (r) {
      current = r.owner; msg("detMsg", "");
      $("detH").textContent = r.owner.name;
      var dl = $("detOwner"); S.clear(dl);
      [["Account", r.owner.id], ["Joined", day(r.owner.created)], ["Last seen", day(r.owner.last_seen)],
       ["Plan", PLAN[r.owner.plan] + (r.owner.plan_until ? " until " + day(r.owner.plan_until) : "")], ["Passkeys", String(r.owner.passkeys)],
       ["Status", r.owner.blocked ? "Paused" + (r.owner.blocked_reason ? ": " + r.owner.blocked_reason : "") : "Active"]]
        .forEach(function (x) { dl.appendChild(h("dt", null, x[0])); dl.appendChild(h("dd", null, x[1])); });
      var ul = $("detProjects"); S.clear(ul);
      if (!r.projects.length) ul.appendChild(h("li", { class: "muted" }, "No projects yet."));
      r.projects.forEach(function (p) {
        ul.appendChild(h("li", null, h("strong", null, p.name), " · keys: " + ["test", "live"].filter(function (m) { return p.keys[m]; }).join(" + ") +
          " · websites: " + (p.origins.length || 0) + " · this month: " + p.usage_this_month.live + " live, " + p.usage_this_month.test + " test"));
      });
      $("planSel").value = r.owner.plan; $("planUntil").value = r.owner.plan_until ? r.owner.plan_until.slice(0, 10) : "";
      $("blockBtn").textContent = r.owner.blocked ? "Unpause account" : "Pause account";
      $("blockBtn").className = "btn small " + (r.owner.blocked ? "quiet" : "danger");
      box.focus(); loadLog();
    }).catch(function (e) { msg("detMsg", ""); trouble(e, $("detMsg")); });
  }
  $("detClose").addEventListener("click", function () { $("detail").classList.add("hidden"); current = null; });
  $("planForm").addEventListener("submit", function (e) {
    e.preventDefault(); if (!current) return;
    var until = $("planUntil").value ? new Date($("planUntil").value + "T23:59:59Z").toISOString() : null, btn = e.target.querySelector("button");
    busy(btn, true, "Saving…");
    AD.setPlan(token, current.id, $("planSel").value, until).then(function (o) { msg("detMsg", "Plan set: " + PLAN[o.plan] + (o.plan_until ? " until " + day(o.plan_until) : "") + ".", "ok"); showOwner(o.id); loadCustomers($("searchIn").value.trim()); })
      .catch(function (err) { trouble(err, $("detMsg")); }).then(function () { busy(btn, false); });
  });
  $("blockBtn").addEventListener("click", function () {
    if (!current) return;
    var to = !current.blocked, btn = $("blockBtn");
    var go = to ? confirmDanger("Pause " + current.name + "?", "Their dashboard and new PIN sessions stop until you unpause. Their data stays.", "Pause account") : Promise.resolve({ reason: "" });
    go.then(function (ok) {
      if (!ok) return;
      busy(btn, true, "Saving…");
      AD.block(token, current.id, to, ok.reason).then(function (o) { msg("detMsg", o.blocked ? "Paused." : "Unpaused.", o.blocked ? "warn" : "ok"); showOwner(o.id); loadCustomers($("searchIn").value.trim()); })
        .catch(function (err) { trouble(err, $("detMsg")); }).then(function () { busy(btn, false); });
    });
  });
  $("helpBtn").addEventListener("click", function () {
    if (!current) return;
    var btn = $("helpBtn"); busy(btn, true, "Making…");
    AD.recovery(token, current.id).then(function (r) {
      $("helpNote").textContent = r.note + " Expires " + day(r.expires_at) + ".";
      $("helpLink").textContent = r.link; $("helpOut").classList.remove("hidden"); loadLog();
    }).catch(function (err) { trouble(err, $("detMsg")); }).then(function () { busy(btn, false); });
  });
  $("helpCopy").addEventListener("click", function () {
    var b = $("helpCopy");
    S.copyText($("helpLink").textContent).then(function () { b.textContent = "Copied"; setTimeout(function () { b.textContent = "Copy link"; }, 1800); })
      .catch(function () { S.toast("Couldn't copy. Select the link and copy it by hand."); });
  });

  // ---------- backup (ENG 13): all pages, saved as one JSON file ----------
  $("bkBtn").addEventListener("click", function () {
    var btn = $("bkBtn"), all = { format: "pinveil-backup-1", at: null, items: {} };
    busy(btn, true, "Collecting…"); msg("bkMsg", "");
    (function page(after) {
      return AD.backup(token, after).then(function (r) {
        all.at = all.at || r.at; Object.assign(all.items, r.items);
        msg("bkMsg", Object.keys(all.items).length + " of " + r.total + " records…");
        return r.next ? page(r.next) : null;
      });
    })(null).then(function () {
      var blob = new g.Blob([JSON.stringify(all)], { type: "application/json" }), url = g.URL.createObjectURL(blob);
      var a = h("a", { href: url, download: "pinveil-backup-" + all.at.slice(0, 10) + ".json", class: "sr" }, "download");
      d.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { g.URL.revokeObjectURL(url); }, 4000);
      msg("bkMsg", "Saved " + Object.keys(all.items).length + " records. Keep the file private.", "ok"); loadLog();
    }).catch(function (e) { trouble(e, $("bkMsg")); }).then(function () { busy(btn, false); });
  });

  // ---------- errors + log ----------
  function list(box, rows, empty, line) {
    S.clear(box);
    if (!rows.length) { box.appendChild(h("li", { class: "muted" }, empty)); return; }
    rows.forEach(function (x) { box.appendChild(h("li", null, h("time", { datetime: x.at }, S.time(x.at)), " ", line(x))); });
  }
  function loadErrors() {
    AD.errors(token).then(function (r) { list($("errList"), r.data, "No server errors in the last 14 days.", function (x) { return x.route + ": " + x.message + (x.owner ? " (customer " + x.owner + ")" : ""); }); })
      .catch(function (e) { trouble(e, $("errList")); });
  }
  function loadLog() {
    AD.log(token).then(function (r) { list($("logList"), r.data, "No admin actions yet.", function (x) {
      return x.action.replace(/_/g, " ") + (x.owner ? " · " + x.owner : "") + (x.plan ? " · " + x.plan : "") + (x.reason ? " · " + x.reason : "") +
        (x.action === "switches" ? " · " + Object.keys(x).filter(function (k) { return k in SW; }).map(function (k) { return k + (x[k] ? " on" : " off"); }).join(", ") : "");
    }); }).catch(function (e) { trouble(e, $("logList")); });
  }

  var saved = store();
  if (saved) AD.switches(saved).then(function (sw) { token = saved; open(sw); }).catch(function () { lock(""); });
  else lock("");
})(window);
