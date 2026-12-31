/* PinVeil dashboard (dashboard/index.html). Passkeys only: no passwords and no email. Every call goes through
   src/api.js (PVApi.dash); state-changing calls carry X-PinVeil-CSRF: 1 there. Secrets (secret keys, webhook signing
   secrets) arrive once, in the answer to the call that made them, are shown once in a dialog and never stored here.
   Views: #overview, #keys, #settings, #events (hash routes). Shortcuts: 1-4 views, Ctrl/Cmd+K command palette, ? help. */
(function (g) {
  "use strict";
  var d = g.document, S = g.PVSite, A = g.PVApi, D = A.dash, h = S.h;
  var $ = function (id) { return d.getElementById(id); };
  if (!$("app")) return;
  var VIEWS = ["overview", "keys", "settings", "events"];
  var MODES = ["test", "live"];
  var me = null, plan = null, projects = [], pid = null, view = "overview", usageLive = null;

  // ---------- small helpers ----------
  function cur() { return projects.filter(function (p) { return p.id === pid; })[0] || null; }
  function setBusy(btn, on, text) {
    if (!btn) return;
    if (on) { btn.dataset.label = btn.textContent; btn.disabled = true; if (text) btn.textContent = text; }
    else { btn.disabled = false; if (btn.dataset.label) btn.textContent = btn.dataset.label; }
  }
  // A failed load shows what happened, that nothing was lost, and a Retry button (UX pattern 20).
  function errorBox(box, err, retry) {
    S.clear(box).appendChild(h("div", { class: "note warn", role: "alert" },
      h("p", null, h("strong", null, (err && err.message) || "Something went wrong."), " Nothing you saved was lost."),
      retry ? h("button", { type: "button", class: "btn small quiet", onclick: retry }, "Retry") : null));
  }
  function guard(err) {
    if (err && err.status === 401) { signedOut("You were signed out. Sign in again to carry on."); return true; }
    return false;
  }
  function plural(n, one, many) { return n.toLocaleString("en-US") + " " + (n === 1 ? one : many || one + "s"); }

  // ---------- passkeys (WebAuthn JSON <-> ArrayBuffer) ----------
  function b64u(buf) {
    var s = "", b = new Uint8Array(buf);
    for (var i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
    return g.btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function unb64u(s) {
    s = String(s).replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "=";
    var bin = g.atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out.buffer;
  }
  var PKC = g.PublicKeyCredential;
  function creationOptions(o) {
    if (PKC && PKC.parseCreationOptionsFromJSON) return PKC.parseCreationOptionsFromJSON(o);
    var x = Object.assign({}, o, { challenge: unb64u(o.challenge), user: Object.assign({}, o.user, { id: unb64u(o.user.id) }) });
    x.excludeCredentials = (o.excludeCredentials || []).map(function (c) { return Object.assign({}, c, { id: unb64u(c.id) }); });
    return x;
  }
  function requestOptions(o) {
    if (PKC && PKC.parseRequestOptionsFromJSON) return PKC.parseRequestOptionsFromJSON(o);
    var x = Object.assign({}, o, { challenge: unb64u(o.challenge) });
    x.allowCredentials = (o.allowCredentials || []).map(function (c) { return Object.assign({}, c, { id: unb64u(c.id) }); });
    return x;
  }
  function credJSON(c) {
    if (typeof c.toJSON === "function") { try { return c.toJSON(); } catch (e) { /* fall through */ } }
    var r = c.response, out = { id: c.id, rawId: b64u(c.rawId), type: c.type,
      clientExtensionResults: c.getClientExtensionResults ? c.getClientExtensionResults() : {}, authenticatorAttachment: c.authenticatorAttachment || undefined,
      response: { clientDataJSON: b64u(r.clientDataJSON) } };
    if (r.attestationObject) { out.response.attestationObject = b64u(r.attestationObject); out.response.transports = r.getTransports ? r.getTransports() : []; }
    if (r.authenticatorData) {
      out.response.authenticatorData = b64u(r.authenticatorData); out.response.signature = b64u(r.signature);
      if (r.userHandle) out.response.userHandle = b64u(r.userHandle);
    }
    return out;
  }
  function passkeyError(err, creating) {
    var n = err && err.name;
    if (n === "NotAllowedError" || n === "AbortError") return "The passkey step was cancelled or timed out. Nothing changed; try again when you're ready.";
    if (n === "InvalidStateError" && creating) return "This device already has a PinVeil passkey. Use “Sign in with a passkey” instead.";
    if (n === "SecurityError") return "Passkeys only work on the PinVeil site itself, over https.";
    return (err && err.message) || "The passkey step didn't work. Try again.";
  }
  var canPasskey = !!(PKC && g.navigator.credentials && g.isSecureContext);

  // ---------- signed out: sign in / create account ----------
  function authMsg(text, kind) { var m = $("authMsg"); m.textContent = text || ""; m.className = "msg" + (kind ? " " + kind : ""); }
  function signedOut(text) {
    me = null; projects = []; pid = null;
    if (evLive) evLive.stop(); if (usageLive) { usageLive.stop(); usageLive = null; }
    $("boot").classList.add("hidden"); $("app").classList.add("hidden"); $("auth").classList.remove("hidden");
    $("acct").classList.add("hidden");
    d.title = "Sign in · PinVeil dashboard";
    if (!canPasskey) $("noPasskey").classList.remove("hidden");
    authMsg(text || "", text ? "warn" : "");
  }
  $("signinBtn").addEventListener("click", function () {
    var btn = this;
    if (!canPasskey) return;
    setBusy(btn, true, "Waiting for your passkey…"); authMsg("");
    D.loginOptions().then(function (o) { return g.navigator.credentials.get({ publicKey: requestOptions(o) }); })
      .then(function (c) { if (!c) throw new Error("No passkey was chosen."); return D.loginVerify(credJSON(c)); })
      .then(function () { return start(); })
      .catch(function (err) { authMsg(err instanceof A.ApiError ? err.message : passkeyError(err), "bad"); })
      .then(function () { setBusy(btn, false); });
  });
  var bizName = $("bizName"), bizErr = $("bizErr");
  function nameProblem(v) { v = v.trim(); return !v ? "Give your business a name." : v.length > 60 ? "Keep it to 60 characters." : ""; }
  bizName.addEventListener("blur", function () { if (bizName.value) { bizErr.textContent = nameProblem(bizName.value); bizName.setAttribute("aria-invalid", String(!!bizErr.textContent)); } });
  bizName.addEventListener("input", function () { if (bizName.getAttribute("aria-invalid") === "true") { bizErr.textContent = nameProblem(bizName.value); bizName.setAttribute("aria-invalid", String(!!bizErr.textContent)); } });
  // sign-in help: /dashboard/#recover=pvr_… from the admin page adds a passkey to the account (one use, 30 minutes)
  var recovery = (function () { var m = /^#recover=(pvr_[A-Za-z0-9_-]{32})$/.exec(g.location.hash || ""); return m ? m[1] : null; })();
  if (recovery) {
    try { g.history.replaceState(null, "", g.location.pathname + g.location.search); } catch (e) { /* old browser */ }   // keep it out of history
    $("recoverCard").classList.remove("hidden");
    $("recoverBtn").addEventListener("click", function () {
      var btn = $("recoverBtn");
      if (!canPasskey || btn.disabled) return;
      setBusy(btn, true, "Waiting for your passkey…"); authMsg("");
      D.registerOptions(null, recovery).then(function (o) { return g.navigator.credentials.create({ publicKey: creationOptions(o) }); })
        .then(function (c) { if (!c) throw new Error("No passkey was made."); return D.registerVerify(credJSON(c)); })
        .then(function () { recovery = null; $("recoverCard").classList.add("hidden"); return start(); })
        .then(function () { S.toast("New passkey added. Use it to sign in from now on."); })
        .catch(function (err) { authMsg(err instanceof A.ApiError ? err.message : passkeyError(err, true), "bad"); })
        .then(function () { setBusy(btn, false); });
    });
  }
  $("signupForm").addEventListener("submit", function (e) {
    e.preventDefault();
    var p = nameProblem(bizName.value), btn = $("signupBtn");
    bizErr.textContent = p; bizName.setAttribute("aria-invalid", String(!!p));
    if (p) { bizName.focus(); return; }
    if (!canPasskey || btn.disabled) return;
    setBusy(btn, true, "Waiting for your passkey…"); authMsg("");
    D.registerOptions(bizName.value.trim()).then(function (o) { return g.navigator.credentials.create({ publicKey: creationOptions(o) }); })
      .then(function (c) { if (!c) throw new Error("No passkey was made."); return D.registerVerify(credJSON(c)); })
      .then(function () { bizName.value = ""; return start(true); })
      .catch(function (err) { authMsg(err instanceof A.ApiError ? err.message : passkeyError(err, true), "bad"); })
      .then(function () { setBusy(btn, false); });
  });

  // ---------- signed in ----------
  function start(fresh) {
    $("boot").classList.remove("hidden");
    return Promise.all([D.me(), D.projects(), D.plan()]).then(function (r) {
      me = r[0]; projects = (r[1] && r[1].data) || []; plan = r[2];
      var saved = null; try { saved = g.localStorage.getItem("pinveil-project"); } catch (e) { /* private mode */ }
      pid = (projects.filter(function (p) { return p.id === saved; })[0] || projects[0] || {}).id || null;
      $("auth").classList.add("hidden"); $("boot").classList.add("hidden"); $("app").classList.remove("hidden"); $("acct").classList.remove("hidden");
      $("acctName").textContent = me.name;
      drawProjectPicker();
      route();
      if (bill) { bill.draw(); bill.redeem(); if (g.location.hash === "#billing") bill.focus(); }
      if (fresh) S.toast("Account made. Your passkey is your sign-in.");
    }).catch(function (err) {
      if (err.status === 401) return signedOut();
      $("boot").classList.add("hidden");
      errorBox($("bootErr"), err.status === 503 ? { message: "The PinVeil server isn't taking sign-ins right now." } : err, function () { S.clear($("bootErr")); start(); });
    });
  }

  function drawProjectPicker() {
    var sel = $("projSel"); S.clear(sel);
    projects.forEach(function (p) { sel.appendChild(h("option", { value: p.id }, p.name)); });
    sel.value = pid || "";
    $("projPick").classList.toggle("hidden", !projects.length);
    var max = (plan && plan.projects) || 1;
    $("newProj").disabled = projects.length >= max;
    $("newProj").title = projects.length >= max ? "Your " + ((plan && plan.name) || "Free") + " plan allows " + plural(max, "project") + "." : "";
  }
  $("projSel").addEventListener("change", function () {
    pid = this.value;
    try { g.localStorage.setItem("pinveil-project", pid); } catch (e) { /* ignore */ }
    render();
  });

  function route() {
    var v = (g.location.hash || "#overview").slice(1);
    view = VIEWS.indexOf(v) >= 0 ? v : "overview";
    d.querySelectorAll("[data-nav]").forEach(function (a) { if (a.dataset.nav === view) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    render();
  }
  g.addEventListener("hashchange", function () { if (me) route(); });

  function render() {
    var none = !projects.length;
    $("empty").classList.toggle("hidden", !none);
    VIEWS.forEach(function (v) { $("v-" + v).hidden = none || v !== view; });
    var label = { overview: "Overview", keys: "Keys", settings: "Settings", events: "Events" }[view];
    d.title = (none ? "Create a project" : label) + " · PinVeil dashboard";
    if (evLive && (none || view !== "events")) evLive.stop();
    if (usageLive && (none || view !== "overview")) { usageLive.stop(); usageLive = null; }
    if (none) { $("projName0").focus(); return; }
    ({ overview: drawOverview, keys: drawKeys, settings: drawSettings, events: drawEvents })[view]();
  }

  // ---------- projects ----------
  function createProject(name, btn, err, done) {
    setBusy(btn, true, "Creating…");
    return D.createProject(name).then(function (p) {
      projects.push(p); pid = p.id;
      try { g.localStorage.setItem("pinveil-project", pid); } catch (e) { /* ignore */ }
      drawProjectPicker(); if (done) done();
      g.location.hash = "#keys"; route();
      S.toast("Project “" + p.name + "” made. Next: create test keys.");
    }).catch(function (e) { if (!guard(e)) err.textContent = e.message; }).then(function () { setBusy(btn, false); });
  }
  function nameField(input, err) {
    var p = nameProblem(input.value);
    err.textContent = p; input.setAttribute("aria-invalid", String(!!p));
    if (p) input.focus();
    return !p;
  }
  $("emptyForm").addEventListener("submit", function (e) {
    e.preventDefault();
    if (nameField($("projName0"), $("projName0Err"))) createProject($("projName0").value.trim(), $("emptyBtn"), $("projName0Err"));
  });
  $("newProj").addEventListener("click", function () { $("newName").value = ""; $("newNameErr").textContent = ""; S.openDialog($("dlgNew")); $("newName").focus(); });
  $("newForm").addEventListener("submit", function (e) {
    e.preventDefault();
    if (nameField($("newName"), $("newNameErr"))) createProject($("newName").value.trim(), $("newGo"), $("newNameErr"), function () { S.closeDialog($("dlgNew")); });
  });
  $("newCancel").addEventListener("click", function () { S.closeDialog($("dlgNew")); });

  function refreshProject() {
    var id = pid;
    return D.projects().then(function (r) { projects = r.data || []; if (!cur()) pid = id; drawProjectPicker(); });
  }

  // ---------- confirm dialog (named item; typed name for the worst ones) ----------
  function confirmAction(o) {
    return new Promise(function (resolve) {
      var dlg = $("dlgConfirm"), go = $("cfGo"), typed = $("cfType"), wrap = $("cfTypeWrap");
      $("cfTitle").textContent = o.title; $("cfText").textContent = o.text;
      go.textContent = o.action; go.className = "btn " + (o.danger ? "danger" : "");
      wrap.classList.toggle("hidden", !o.typeName);
      typed.value = ""; $("cfTypeName").textContent = o.typeName || "";
      go.disabled = !!o.typeName;
      typed.oninput = function () { go.disabled = typed.value.trim() !== o.typeName; };
      function end(v) { go.onclick = $("cfNo").onclick = dlg.oncancel = null; S.closeDialog(dlg); resolve(v); }
      go.onclick = function () { end(true); };
      $("cfNo").onclick = function () { end(false); };
      dlg.oncancel = function (e) { e.preventDefault(); end(false); };
      S.openDialog(dlg);
      (o.typeName ? typed : $("cfNo")).focus();
    });
  }

  // ---------- secret shown once ----------
  function showSecret(o) {
    var dlg = $("dlgSecret"), ok = $("secOk"), done = $("secDone");
    $("secTitle").textContent = o.title; $("secNote").textContent = o.note;
    var box = $("secRows"); S.clear(box);
    o.rows.forEach(function (r) {
      var input = h("input", { type: "text", class: "mono", readonly: true, value: r.value, "aria-label": r.label, spellcheck: "false", autocomplete: "off" });
      var copy = h("button", { type: "button", class: "btn small quiet" }, "Copy");
      copy.addEventListener("click", function () {
        S.copyText(r.value).then(function () { copy.textContent = "Copied"; setTimeout(function () { copy.textContent = "Copy"; }, 1800); }, function () { input.select(); S.toast("Couldn't copy. The text is selected: copy it by hand."); });
      });
      input.addEventListener("focus", function () { input.select(); });
      box.appendChild(h("div", { class: "field" }, h("span", { class: "label-text" }, r.label), h("div", { class: "secret" }, input, copy)));
    });
    ok.checked = false; done.disabled = true;
    ok.onchange = function () { done.disabled = !ok.checked; };
    done.onclick = function () { $("secRows").textContent = ""; S.closeDialog(dlg); };
    dlg.oncancel = function (e) { if (!ok.checked) { e.preventDefault(); ok.focus(); } };
    S.openDialog(dlg);
    ok.focus();
  }

  // ---------- overview ----------
  function drawOverview() {
    var p = cur();
    $("ovName").textContent = p.name;
    drawPlan(); drawChecklist(p);
    var chart = $("usageChart"), status = $("usageStatus");
    S.clear(chart).appendChild(h("span", { class: "skel", "aria-hidden": "true" })); chart.firstChild.classList.add("chart-skel");
    status.textContent = "";
    if (usageLive) usageLive.stop();
    usageLive = A.poller(D.usagePath(p.id), 30000, function (u) {   // live: every 30 s while open, 304 when nothing changed
      if (p.id !== pid) return;
      drawChart(chart, u.months || []);
      var limit = u.limit || 0, used = u.used_this_month_all_projects || 0, pct = limit ? Math.min(100, Math.round(used / limit * 100)) : 0;
      $("planUsed").textContent = used.toLocaleString("en-US") + " of " + limit.toLocaleString("en-US");
      $("planMeter").style.width = pct + "%";
      $("planMeterWrap").setAttribute("aria-valuenow", String(pct));
      var now = new Date(), next = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + 1, 1));
      $("planReset").textContent = "Live PIN entries across all your projects this month. Counts start again on " + next.toLocaleDateString(undefined, { day: "numeric", month: "long", timeZone: "UTC" }) + " (UTC).";
      if (pct >= 80) status.textContent = pct >= 100 ? "This month's limit is used up: new live sessions answer 402 until the 1st." : "You've used " + pct + "% of this month's live PIN entries.";
    }, function (err) { if (!guard(err) && !chart.querySelector("svg")) { usageLive.stop(); errorBox(chart, err, drawOverview); } });
  }
  function drawPlan() {
    if (!plan) return;
    $("planName").textContent = plan.name || "Free";
    var inc = $("planIncludes"); S.clear(inc);
    [plural(plan.monthly || 0, "live PIN entry", "live PIN entries") + " a month",
     plural(plan.projects || 1, "project"),
     "Modes: " + (plan.modes || []).map(function (m) { return { shuffle: "Shuffle", shift: "Earphones", veil: "Phone Veil" }[m] || m; }).join(", "),
     plan.webhooks ? "Live webhooks" : "Webhooks on test keys only",
     plan.badge ? "Small PinVeil badge on the pad" : "No badge"
    ].forEach(function (t) { inc.appendChild(h("li", null, t)); });
  }
  function drawChecklist(p) {
    var list = $("checklist"); S.clear(list);
    [[!!p.keys.test, "Create test keys", "#keys"],
     [true, "Set a test PIN for a user and start a session (POST /accounts, POST /sessions)", "../docs/#step-2"],
     [p.origins.length > 0, "Add your website to the allowed origins", "#settings"],
     [!!(p.webhooks.test || p.webhooks.live), "Add a webhook (optional)", "#settings"],
     [!!p.keys.live, "Create live keys when you're ready", "#keys"]
    ].forEach(function (r, i) {
      var doneMark = i === 1 ? null : r[0];
      list.appendChild(h("li", { class: doneMark ? "done" : "" },
        h("span", { class: "tick", "aria-hidden": "true" }, doneMark ? "✓" : String(i + 1)),
        h("a", { href: r[2] }, r[1]),
        doneMark ? h("span", { class: "sr" }, " (done)") : null));
    });
  }
  // Plain SVG bars, newest month on the right; live in the world colour, test as an outline.
  function drawChart(box, months) {
    var ms = months.slice().reverse(), W = 560, H = 200, pad = 28, bw = (W - pad * 2) / Math.max(ms.length, 1);
    var max = Math.max.apply(null, [1].concat(ms.map(function (m) { return Math.max(m.live, m.test); })));
    var NS = "http://www.w3.org/2000/svg", svg = d.createElementNS(NS, "svg");
    var total = ms.reduce(function (s, m) { return s + m.live; }, 0);
    svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "PIN entries per month for the last " + ms.length + " months: " + ms.map(function (m) { return m.month + " " + m.live + " live, " + m.test + " test"; }).join("; "));
    function tip(node, text) { var t = d.createElementNS(NS, "title"); t.textContent = text; node.appendChild(t); }
    function el(tag, a, text) { var e = d.createElementNS(NS, tag); Object.keys(a).forEach(function (k) { e.setAttribute(k, a[k]); }); if (text != null) e.textContent = text; svg.appendChild(e); return e; }
    el("line", { class: "axis", x1: pad, x2: W - pad, y1: H - pad, y2: H - pad });
    el("text", { x: pad, y: 14 }, max.toLocaleString("en-US"));
    ms.forEach(function (m, i) {
      var x = pad + i * bw, hl = (H - pad * 2) * m.live / max, ht = (H - pad * 2) * m.test / max;
      tip(el("rect", { class: "bar-live", x: x + bw * 0.18, y: H - pad - hl, width: bw * 0.3, height: Math.max(hl, m.live ? 1 : 0), rx: 2 }), m.month + ": " + m.live + " live");
      tip(el("rect", { class: "bar-test", x: x + bw * 0.52, y: H - pad - ht, width: bw * 0.3, height: Math.max(ht, m.test ? 1 : 0), rx: 2 }), m.month + ": " + m.test + " test");
      el("text", { x: x + bw / 2, y: H - 8, "text-anchor": "middle" }, m.month.slice(5) + "/" + m.month.slice(2, 4));
    });
    S.clear(box).appendChild(svg);
    if (!total && !ms.some(function (m) { return m.test; })) box.appendChild(h("p", { class: "muted chart-empty" }, "No PIN entries yet. Finished keypad sessions show up here, right or wrong."));
  }

  // ---------- keys ----------
  function drawKeys() {
    var p = cur(), box = $("keysBox"); S.clear(box);
    MODES.forEach(function (mode) {
      var k = p.keys[mode], live = mode === "live";
      var card = h("section", { class: "card", "aria-labelledby": "kh-" + mode },
        h("div", { class: "card-head" }, h("h3", { id: "kh-" + mode }, live ? "Live keys" : "Test keys"),
          h("span", { class: "pill " + (k ? "ok" : "unknown") }, k ? "Active" : "None yet")),
        h("p", { class: "muted" }, live ? "For real customers. Finished entries count toward your plan." : "For building and testing. Never billed; capped at 10,000 finished entries a month per project. http://localhost on any port is allowed."));
      if (!k) {
        var mk = h("button", { type: "button", class: "btn" + (live ? " quiet" : "") }, live ? "Create live keys" : "Create test keys");
        mk.addEventListener("click", function () {
          setBusy(mk, true, "Creating…");
          D.createKeys(p.id, mode).then(function (r) {
            showSecret({ title: (live ? "Live" : "Test") + " keys for " + p.name, note: r.note || "Copy the secret key now. It won't be shown again.",
              rows: [{ label: "Secret key (server only)", value: r.secret_key }, { label: "Publishable key (fine in the browser)", value: r.publishable_key }] });
            return refreshProject().then(drawKeys);
          }).catch(function (e) { if (!guard(e)) S.toast(e.message); }).then(function () { setBusy(mk, false); });
        });
        card.appendChild(mk);
      } else {
        card.appendChild(h("dl", { class: "dl" },
          h("dt", null, "Secret key"), h("dd", null, k.secret_key),
          h("dt", null, "Publishable key"), h("dd", null, k.publishable_key),
          h("dt", null, "Created"), h("dd", null, S.time(k.created))));
        var roll = h("button", { type: "button", class: "btn small quiet" }, "Roll secret key");
        var revoke = h("button", { type: "button", class: "btn small danger" }, "Revoke keys");
        roll.addEventListener("click", function () {
          confirmAction({ title: "Roll the " + mode + " secret key?", action: "Roll secret key", danger: live, typeName: live ? p.name : null,
            text: "The current " + mode + " secret key for “" + p.name + "” stops working at once. Anything still using it fails until you paste the new key." })
            .then(function (yes) {
              if (!yes) return;
              setBusy(roll, true, "Rolling…");
              return D.rollKey(p.id, mode).then(function (r) {
                showSecret({ title: "New " + mode + " secret key for " + p.name, note: r.note, rows: [{ label: "Secret key (server only)", value: r.secret_key }] });
                return refreshProject().then(drawKeys);
              }).catch(function (e) { if (!guard(e)) S.toast(e.message); }).then(function () { setBusy(roll, false); });
            });
        });
        revoke.addEventListener("click", function () {
          confirmAction({ title: "Revoke the " + mode + " keys?", action: "Revoke keys", danger: true, typeName: live ? p.name : null,
            text: "Both " + mode + " keys for “" + p.name + "” stop working at once and can't be brought back. You can create new ones afterwards." })
            .then(function (yes) {
              if (!yes) return;
              setBusy(revoke, true, "Revoking…");
              return D.revokeKeys(p.id, mode).then(function () { S.toast((live ? "Live" : "Test") + " keys revoked."); return refreshProject().then(drawKeys); })
                .catch(function (e) { if (!guard(e)) S.toast(e.message); }).then(function () { setBusy(revoke, false); });
            });
        });
        card.appendChild(h("div", { class: "row" }, roll, revoke));
      }
      box.appendChild(card);
    });
    box.appendChild(h("p", { class: "note" }, "Secret keys go only on your server. In the browser, pass the session token your server gets from POST /sessions, never a key."));
  }

  // ---------- settings: name, origins, webhooks, account ----------
  var nameTimer = null;
  function drawSettings() {
    var p = cur();
    var input = $("setName"), err = $("setNameErr"), saved = $("setNameSaved");
    input.value = p.name; err.textContent = ""; saved.textContent = "";
    input.oninput = function () {
      clearTimeout(nameTimer); saved.textContent = "";
      nameTimer = setTimeout(function () {
        var v = input.value.trim(), problem = nameProblem(input.value);
        err.textContent = problem; input.setAttribute("aria-invalid", String(!!problem));
        if (problem || v === cur().name) return;
        saved.textContent = "Saving…";
        D.renameProject(p.id, v).then(function (np) {
          projects = projects.map(function (x) { return x.id === np.id ? np : x; }); drawProjectPicker(); saved.textContent = "Saved";
        }).catch(function (e) { if (!guard(e)) { saved.textContent = ""; err.textContent = e.message + " Your typing is still here."; } });
      }, 700);
    };
    drawOrigins(); drawHooks(); drawAccount();
  }

  function originProblem(v, list) {
    if (!v) return "Type a website address first.";
    if (/^http:\/\/localhost(:\d+)?\/?$/.test(v)) return "No need: test keys already allow http://localhost on any port.";
    var u; try { u = new URL(v); } catch (e) { return "That isn't a web address. It should look like https://shop.example.com"; }
    if (u.protocol !== "https:") return "Only https:// addresses can be allowed.";
    if (u.username || u.password) return "Leave out any user name or password.";
    if (u.origin !== v) return "Use only the start of the address: " + u.origin + " (no path or slash at the end).";
    if (list.indexOf(v) >= 0) return "That one is already on the list.";
    if (list.length >= 20) return "A project can allow up to 20 websites.";
    return "";
  }
  function drawOrigins() {
    var p = cur(), list = $("originList"); S.clear(list);
    if (!p.origins.length) list.appendChild(h("li", { class: "muted" }, "No websites yet. Until you add one, only http://localhost (with test keys) can show the pad."));
    p.origins.forEach(function (o) {
      var rm = h("button", { type: "button", class: "linkbtn", "aria-label": "Remove " + o }, "Remove");
      rm.addEventListener("click", function () {
        confirmAction({ title: "Remove " + o + "?", action: "Remove website", danger: true, text: "Pages on " + o + " can no longer show the PinVeil pad for “" + p.name + "”. Keypads open there right now stop working." })
          .then(function (yes) { if (yes) saveOrigins(p.origins.filter(function (x) { return x !== o; }), "Removed " + o + "."); });
      });
      list.appendChild(h("li", null, h("span", { class: "mono" }, o), rm));
    });
  }
  function saveOrigins(next, done) {
    var p = cur(), before = p.origins;
    p.origins = next; drawOrigins();              // optimistic: show it now, put it back if the save fails
    $("originSaved").textContent = "Saving…";
    return D.setOrigins(p.id, next).then(function (r) { p.origins = r.origins; drawOrigins(); $("originSaved").textContent = "Saved"; if (done) S.toast(done); })
      .catch(function (e) { if (guard(e)) return; p.origins = before; drawOrigins(); $("originSaved").textContent = ""; $("originErr").textContent = e.message + " The list is back as it was."; throw e; });
  }
  var oTimer = null;
  $("originIn").addEventListener("input", function () {
    var input = this; clearTimeout(oTimer);
    oTimer = setTimeout(function () { if (input.value.trim()) { var pr = originProblem(input.value.trim(), cur().origins); $("originErr").textContent = pr; input.setAttribute("aria-invalid", String(!!pr)); } else { $("originErr").textContent = ""; input.setAttribute("aria-invalid", "false"); } }, 300);
  });
  $("originForm").addEventListener("submit", function (e) {
    e.preventDefault();
    var input = $("originIn"), v = input.value.trim().replace(/\/$/, ""), btn = $("originAdd");
    var pr = originProblem(v, cur().origins);
    $("originErr").textContent = pr; input.setAttribute("aria-invalid", String(!!pr));
    if (pr || btn.disabled) { input.focus(); return; }
    setBusy(btn, true, "Adding…");
    saveOrigins(cur().origins.concat([v]), "Added " + v + ".").then(function () { input.value = ""; }, function () { /* message shown */ })
      .then(function () { setBusy(btn, false); });
  });

  function hookProblem(v) {
    if (!v) return "Type your webhook address.";
    var u; try { u = new URL(v); } catch (e) { return "That isn't a web address."; }
    if (u.protocol !== "https:") return "Webhooks must use https://.";
    if (/^(localhost|127\.|10\.|192\.168\.|\[)/.test(u.hostname)) return "Webhooks must reach a public address, not a local one.";
    return "";
  }
  function drawHooks() {
    var p = cur(), box = $("hooksBox"); S.clear(box);
    MODES.forEach(function (mode) {
      var w = p.webhooks[mode], live = mode === "live", locked = live && plan && !plan.webhooks;
      var id = "hook-" + mode, input = h("input", { type: "url", id: id, class: "mono", inputmode: "url", autocomplete: "off", spellcheck: "false", placeholder: "https://example.com/pinveil/webhook", value: w ? w.url : "", "aria-describedby": id + "-err" });
      var err = h("p", { class: "err", id: id + "-err", role: "alert" });
      var save = h("button", { type: "submit", class: "btn small" }, w ? "Save address" : "Add webhook");
      var form = h("form", { class: "hook", novalidate: true },
        h("h4", null, live ? "Live webhook" : "Test webhook", locked ? h("span", { class: "tag" }, "Starter plan") : null),
        h("div", { class: "field" }, h("label", { for: id }, "Address we send events to"), input, err));
      if (locked) { input.disabled = true; save.disabled = true; form.appendChild(h("p", { class: "muted" }, "Live webhooks come with the Starter and Pro plans. Test webhooks work on every plan.")); }
      var acts = h("div", { class: "row" }, save);
      if (w) {
        var test = h("button", { type: "button", class: "btn small quiet" }, "Send test event");
        var roll = h("button", { type: "button", class: "btn small quiet" }, "Roll signing secret");
        var rm = h("button", { type: "button", class: "btn small danger" }, "Remove");
        var out = h("p", { class: "msg", role: "status" });
        test.addEventListener("click", function () {
          setBusy(test, true, "Sending…"); out.textContent = "";
          D.testWebhook(p.id, mode).then(function (r) {
            out.textContent = r.delivered ? "Delivered: your endpoint answered HTTP " + r.status + "." : "Not delivered: your endpoint answered " + (r.status ? "HTTP " + r.status : "nothing") + ". Check the address and that it answers 2xx.";
            out.className = "msg " + (r.delivered ? "ok" : "bad");
          }).catch(function (e) { if (!guard(e)) { out.textContent = e.message; out.className = "msg bad"; } }).then(function () { setBusy(test, false); });
        });
        roll.addEventListener("click", function () {
          confirmAction({ title: "Roll the " + mode + " signing secret?", action: "Roll secret", text: "Webhooks for “" + p.name + "” are signed with a new secret at once. Your server rejects them until you paste the new one." })
            .then(function (yes) {
              if (!yes) return;
              return D.rollWebhook(p.id, mode).then(function (r) { showSecret({ title: "New " + mode + " webhook signing secret", note: r.note, rows: [{ label: "Signing secret", value: r.secret }] }); })
                .catch(function (e) { if (!guard(e)) S.toast(e.message); });
            });
        });
        rm.addEventListener("click", function () {
          confirmAction({ title: "Remove the " + mode + " webhook?", action: "Remove webhook", danger: true, text: "We stop sending " + mode + " events to " + w.url + ". Its signing secret is deleted." })
            .then(function (yes) {
              if (!yes) return;
              return D.setWebhook(p.id, mode, null).then(function () { S.toast("Webhook removed."); return refreshProject().then(drawHooks); })
                .catch(function (e) { if (!guard(e)) S.toast(e.message); });
            });
        });
        acts.appendChild(test); acts.appendChild(roll); acts.appendChild(rm);
        form.appendChild(acts); form.appendChild(out);
      } else form.appendChild(acts);
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var v = input.value.trim(), pr = hookProblem(v);
        err.textContent = pr; input.setAttribute("aria-invalid", String(!!pr));
        if (pr) { input.focus(); return; }
        if (w && v === w.url) { err.textContent = "That's already the address."; return; }
        setBusy(save, true, "Saving…");
        D.setWebhook(p.id, mode, v).then(function (r) {
          if (r.secret) showSecret({ title: (live ? "Live" : "Test") + " webhook signing secret", note: r.note, rows: [{ label: "Signing secret (pv_hook_)", value: r.secret }] });
          else S.toast("Webhook address saved.");
          return refreshProject().then(drawHooks);
        }).catch(function (e2) { if (!guard(e2)) err.textContent = e2.message; }).then(function () { setBusy(save, false); });
      });
      input.addEventListener("blur", function () { if (input.value.trim()) { var pr = hookProblem(input.value.trim()); err.textContent = pr; input.setAttribute("aria-invalid", String(!!pr)); } });
      box.appendChild(form);
    });
  }

  function drawAccount() {
    var list = $("passkeys"); S.clear(list);
    (me.passkeys || []).forEach(function (k) {
      list.appendChild(h("li", null, h("span", { class: "mono" }, k.id), h("span", { class: "muted" }, "Added " + S.time(k.created) + (k.last_used ? " · last used " + S.time(k.last_used) : ""))));
    });
    $("acctPlan").textContent = (plan && plan.name) || "Free";
  }
  $("addPasskey").addEventListener("click", function () {
    var btn = this; if (!canPasskey) return S.toast("This browser can't make passkeys.");
    setBusy(btn, true, "Waiting for your passkey…");
    D.registerOptions().then(function (o) { return g.navigator.credentials.create({ publicKey: creationOptions(o) }); })
      .then(function (c) { return D.registerVerify(credJSON(c)); })
      .then(function () { return D.me(); }).then(function (m) { me = m; drawAccount(); S.toast("Passkey added. You can sign in with either now."); })
      .catch(function (e) { if (!guard(e)) S.toast(e instanceof A.ApiError ? e.message : passkeyError(e, true)); })
      .then(function () { setBusy(btn, false); });
  });
  function signOut() {
    D.logout().catch(function () { /* the cookie is cleared either way */ }).then(function () { signedOut("You're signed out."); });
  }
  $("delAcct").addEventListener("click", function () {
    var btn = $("delAcct");
    confirmAction({ title: "Delete your PinVeil account?", action: "Delete everything", danger: true, typeName: me.name,
      text: "Every project, key, website, webhook, your customers' PIN records, events, usage and passkeys are deleted. Anything using your keys stops at once. This can't be undone." })
      .then(function (yes) {
        if (!yes) return;
        setBusy(btn, true, "Deleting…");
        D.deleteAccount(me.name).then(function () {
          try { g.localStorage.removeItem("pinveil-project"); } catch (e) { /* private mode */ }
          signedOut("Your account and its data are deleted. Thank you for trying PinVeil.");
        }).catch(function (err) { if (!guard(err)) S.toast(err.message); }).then(function () { setBusy(btn, false); });
      });
  });
  $("signOut").addEventListener("click", signOut);
  $("signOut2").addEventListener("click", signOut);

  // ---------- events + webhook deliveries, live: src/dash-events.js ----------
  var evLive = g.PVDashEvents && g.PVDashEvents.attach({ cur: cur, guard: guard, errorBox: errorBox, plural: plural, setBusy: setBusy });
  // ---------- plan and billing (Kalpa app checkout): src/dash-billing.js ----------
  var bill = g.PVDashBilling && g.PVDashBilling.attach({ plan: function () { return plan; }, setPlan: function (p) { plan = p; drawPlan(); if (view === "overview" && cur()) drawOverview(); },
    guard: guard, setBusy: setBusy });
  function drawEvents() { if (evLive) evLive.draw(); }

  // ---------- keyboard: 1-4 views, Ctrl/Cmd+K palette, ? help ----------
  var ACTIONS = [
    { name: "Go to Overview", run: function () { g.location.hash = "#overview"; } },
    { name: "Go to Keys", run: function () { g.location.hash = "#keys"; } },
    { name: "Go to Settings", run: function () { g.location.hash = "#settings"; } },
    { name: "Go to Events", run: function () { g.location.hash = "#events"; } },
    { name: "New project", run: function () { $("newProj").click(); } },
    { name: "Open the docs", run: function () { g.location.href = "../docs/"; } },
    { name: "Sign out", run: signOut }
  ];
  function palette() {
    var dlg = $("dlgPalette"), input = $("palIn"), list = $("palList");
    function draw() {
      var q = input.value.trim().toLowerCase(); S.clear(list);
      ACTIONS.filter(function (a) { return a.name.toLowerCase().indexOf(q) >= 0; }).forEach(function (a, i) {
        var b = h("button", { type: "button", class: "pal-item" + (i === 0 ? " first" : "") }, a.name);
        b.addEventListener("click", function () { S.closeDialog(dlg); a.run(); });
        list.appendChild(h("li", null, b));
      });
    }
    input.value = ""; draw(); input.oninput = draw;
    input.onkeydown = function (e) { if (e.key === "Enter") { e.preventDefault(); var f = list.querySelector("button"); if (f) f.click(); } };
    S.openDialog(dlg); input.focus();
  }
  $("palBtn").addEventListener("click", palette);
  d.addEventListener("keydown", function (e) {
    if (!me) return;
    var typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target && e.target.tagName) || "") || d.querySelector("dialog[open]");
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); if (!d.querySelector("dialog[open]")) palette(); return; }
    if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
    var n = "1234".indexOf(e.key);
    if (n >= 0 && projects.length) { g.location.hash = "#" + VIEWS[n]; return; }
    if (e.key === "?") { S.openDialog($("dlgHelp")); $("helpClose").focus(); }
  });
  $("helpClose").addEventListener("click", function () { S.closeDialog($("dlgHelp")); });

  // ---------- go ----------
  if (!canPasskey) $("noPasskey").classList.remove("hidden");
  start();
})(window);
