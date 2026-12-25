/* Kalpa QR Pro dashboard: account key (make, show once, sign in, sign out), plan line, Pro unlock, delete account. */
(function (root) {
  "use strict";
  var C = root.KQConfig, U = root.KQUi;
  var KQ = function () { return root.KQ; };
  var $ = function (s) { return document.querySelector(s); };
  var KEY = /^kq_[A-Za-z0-9]{32}$/;
  var remember = true;

  function busy(btn, on) { btn.disabled = on; btn.setAttribute("aria-busy", String(on)); }

  function enter(key, keep) {
    var q = KQ();
    return q.call("GET", "/api/me", { key: key }).then(function (me) {
      q.key = key; q.me = me;
      q.put(C.STORE, keep ? key : null); // eng-check: ok the owner ticked "keep me signed in"; strict CSP, no third-party scripts
      plan();
      q.view("inView");
      return saveDesign().then(function () { root.KQList.load(true); return claimStored(); });
    });
  }

  // Coming back from the free maker's "Save to this code": the design made there is saved with that code on the server.
  function saveDesign() {
    var q = KQ(), t = q.t(), job = null;
    try { job = JSON.parse(sessionStorage.getItem("kq-save") || "null"); sessionStorage.removeItem("kq-save"); } catch (e) { job = null; }
    if (!job || !/^qr_[A-Za-z0-9_-]{1,40}$/.test(String(job.code))) return Promise.resolve();
    return q.call("PATCH", "/api/codes/" + encodeURIComponent(job.code) + "/design", { body: { design: job.design || null } })
      .then(function () { U.toast(q.fmt(t.designSaved, { name: String(job.name || "").slice(0, 80) })); }, function (e) { U.toast(q.says(e), true); });
  }

  function plan() {
    var q = KQ(), t = q.t(), me = q.me;
    if (!me) return;
    var p = $("#plan");
    if (me.pro) p.textContent = me.pro_until > Date.now() + 50 * 365 * 86400000 ? t.planLife : q.fmt(t.planPro, { date: q.date(me.pro_until) });
    else p.textContent = q.fmt(t.planFree, { n: root.KQList ? root.KQList.count() : "…", max: me.free_codes });
    $("#getPro").classList.toggle("hidden", !C.PAYMENTS || me.pro);
    $("#getProIntl").classList.toggle("hidden", !C.PAYMENTS || me.pro);
    $("#restoreBox").classList.toggle("hidden", !C.PAYMENTS || me.pro);
    $("#bulkCard").classList.toggle("is-locked", !me.pro);
    $("#bulkFile").disabled = !me.pro;
    var slug = $("#createForm [name=slug]");
    slug.disabled = !me.pro;
    $("#slugHint").textContent = me.pro ? t.slugHint : t.slugFree;
  }

  // The checkout leaves a signed unlock in this browser; the Worker checks it with the checkout and ties it to this key.
  function claimStored() {
    var q = KQ(), raw = q.get(C.UNLOCK), u;
    try { u = JSON.parse(raw || "null"); } catch (e) { u = null; }
    if (!u || !u.sig || (q.me.pro && q.me.pro_until >= (u.exp || Infinity))) return Promise.resolve();
    return claim(u).catch(function (e) { if (e.code !== "used_elsewhere") U.toast(q.says(e), true); });
  }
  function claim(u) {
    var q = KQ();
    return q.call("POST", "/api/pro/claim", { body: { item: u.item, pid: u.pid, exp: u.exp, sig: u.sig } }).then(function (r) {
      q.me.pro = r.pro; q.me.pro_until = r.pro_until; plan(); U.toast(q.t().proOn);
    });
  }

  function restore(ev) {
    ev.preventDefault();
    var q = KQ(), pid = $("#pidIn").value.trim(), btn = $("#restoreBtn");
    if (!pid) return;
    busy(btn, true);
    var ctl = new AbortController(), stop = setTimeout(function () { ctl.abort(); }, 15000);   // a restore check never hangs
    fetch(C.RESTORE, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ payment_id: pid, unlocks: "qr-pro" }), credentials: "same-origin", signal: ctl.signal })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok || !j.unlock) throw new root.KQApi.ApiError(r.status, "not_paid", j.error); return j.unlock; }); })
      .then(function (u) { q.put(C.UNLOCK, JSON.stringify(u)); return claim(u); })
      .catch(function (e) { U.toast(e instanceof root.KQApi.ApiError ? q.says(e) : q.t().e.offline, true); })
      .then(function () { clearTimeout(stop); busy(btn, false); });
  }

  function newKey() {
    var q = KQ(), btn = $("#newKey");
    busy(btn, true);
    q.call("POST", "/api/accounts", {}).then(function (r) {
      $("#keyText").textContent = r.key;
      $("#savedOk").checked = false; $("#contKey").disabled = true;
      q.pendingKey = r.key;
      q.view("keyView");
    }, function (e) { U.toast(q.says(e), true); }).then(function () { busy(btn, false); });
  }

  function signIn(ev) {
    ev.preventDefault();
    var q = KQ(), t = q.t(), k = $("#keyIn").value.trim(), err = $("#signErr"), btn = $("#signForm [type=submit]");
    err.textContent = "";
    if (!KEY.test(k)) { err.textContent = t.e.no_key; $("#keyIn").focus(); return; }
    busy(btn, true);
    enter(k, $("#remember").checked).then(function () { $("#keyIn").value = ""; }, function (e) { err.textContent = q.says(e); })
      .then(function () { busy(btn, false); });
  }

  function signOut() {
    var q = KQ();
    q.key = null; q.me = null; q.put(C.STORE, null);
    root.KQList.clear();
    q.view("outView");
  }

  function deleteAccount() {
    var q = KQ(), t = q.t();
    if ($("#delType").value.trim() !== "DELETE") { U.toast(t.e.type, true); $("#delType").focus(); return; }
    U.ask(t.dangerP, t.dangerBtn, t.cancel).then(function (yes) {
      if (!yes) return;
      return q.call("DELETE", "/api/me", {}).then(function () { signOut(); U.toast(t.goneAcct); }, function (e) { U.toast(q.says(e), true); });
    });
  }

  function start() {
    var q = KQ();
    $("#newKey").addEventListener("click", newKey);
    $("#signForm").addEventListener("submit", signIn);
    $("#copyKey").addEventListener("click", function () {
      var k = $("#keyText").textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(k) : Promise.reject()).then(function () { U.toast(q.t().copied); }, function () {
        var r = document.createRange(); r.selectNodeContents($("#keyText")); var s = getSelection(); s.removeAllRanges(); s.addRange(r);
      });
    });
    $("#saveKey").addEventListener("click", function () {
      U.download("kalpa-qr-account-key.txt", new Blob(["Kalpa QR account key\r\n" + $("#keyText").textContent + "\r\n\r\nKeep this file safe. Anyone with this key can change your codes. It can't be reset.\r\n"], { type: "text/plain" }));
    });
    $("#savedOk").addEventListener("change", function () { $("#contKey").disabled = !this.checked; });
    $("#contKey").addEventListener("click", function () {
      var k = q.pendingKey; q.pendingKey = null; $("#keyText").textContent = "";
      enter(k, remember).catch(function (e) { U.toast(q.says(e), true); q.view("outView"); });
    });
    $("#signOut").addEventListener("click", signOut);
    $("#restoreForm").addEventListener("submit", restore);
    $("#delAcct").addEventListener("click", deleteAccount);
    $("#getPro").href = C.PAY_IN; $("#getProIntl").href = C.PAY_INTL;
    // Back from the designer in this same tab: the key rode along in sessionStorage once (never in the address) and is
    // taken out at once, so a design can be saved without typing the key again when "keep me signed in" was off.
    var hop = null;
    try { hop = sessionStorage.getItem("kq-hop"); sessionStorage.removeItem("kq-hop"); } catch (e) { hop = null; }
    var saved = q.get(C.STORE), keep = !!saved;
    if (!saved && hop && KEY.test(hop)) saved = hop;
    if (saved && KEY.test(saved)) {
      $("#outView").setAttribute("aria-busy", "true");
      enter(saved, keep).catch(function (e) {
        if (e.code === "bad_key") q.put(C.STORE, null);
        q.view("outView");
        $("#signErr").textContent = q.says(e);
      }).then(function () { $("#outView").removeAttribute("aria-busy"); });
    } else q.view("outView");
  }

  root.KQAccount = { start: start, plan: plan };
})(this);
