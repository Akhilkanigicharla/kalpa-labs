/* Kalpa QR Pro dashboard: the list of codes (pages of 20), making one code, bulk upload, CSV export. */
(function (root) {
  "use strict";
  var C = root.KQConfig, U = root.KQUi, el = U.el;
  var KQ = function () { return root.KQ; };
  // form.target is the form's own target attribute, not the input named "target": always look fields up by name.
  var fld = function (f, n) { return f.querySelector("[name=" + n + "]"); };
  var $ = function (s) { return document.querySelector(s); };
  var items = [], next = null, loading = false;

  function busy(btn, on) { btn.disabled = on; btn.setAttribute("aria-busy", String(on)); }

  function load(first) {
    var q = KQ(), list = $("#codes");
    if (loading) return Promise.resolve();
    loading = true;
    $("#listErr").classList.add("hidden");
    if (first) { items = []; next = null; U.skeleton(list, 3); $("#emptyMsg").classList.add("hidden"); }
    var more = $("#moreBtn");
    busy(more, true);
    var path = "/api/codes?limit=" + C.PAGE + (next ? "&before=" + encodeURIComponent(next) : "");
    return q.call("GET", path).then(function (r) {
      items = items.concat(r.items); next = r.next;
      draw();
    }, function (e) {
      if (first) list.textContent = "";
      $("#listErrText").textContent = q.t().loadErr + " " + q.says(e);
      $("#listErr").classList.remove("hidden");
    }).then(function () { loading = false; busy(more, false); });
  }

  function badge(text, cls) { return el("span", { class: "badge " + cls, text: text }); }

  function row(c) {
    var q = KQ(), t = q.t(), short = q.shortUrl(c.slug);
    var li = el("li", { class: "code", "data-id": c.id });
    var head = el("div", { class: "code-head" }, el("strong", { class: "code-name", text: c.label || c.slug }));
    if (c.disabled) head.appendChild(badge(t.off, "bad"));
    else if (c.interstitial || Number(c.check_until) > Date.now()) head.appendChild(badge(t.checking, "info"));
    li.appendChild(head);
    li.appendChild(el("p", { class: "code-link" },
      el("a", { href: short, target: "_blank", rel: "noopener noreferrer", text: short.replace(/^https:\/\//, "") }),
      el("button", { type: "button", class: "mini", "data-act": "copy", "aria-label": t.copyShort + " " + short }, el("span", { class: "kl-m-swap" }, el("span", { text: t.copyShort })))));
    li.appendChild(el("p", { class: "code-target", text: c.target }));
    var acts = el("div", { class: "code-acts", role: "group" });
    [["qr", t.qr], ["edit", t.edit], ["stats", t.stats], ["history", t.history], ["delete", t.del]].forEach(function (a) {
      acts.appendChild(el("button", { type: "button", class: "chip" + (a[0] === "delete" ? " danger" : ""), "data-act": a[0], "aria-expanded": a[0] === "delete" || a[0] === "copy" ? null : "false", text: a[1] }));
    });
    li.appendChild(acts);
    li.appendChild(el("div", { class: "panel hidden", "aria-live": "polite" }));
    return li;
  }

  function draw() {
    var list = $("#codes");
    list.textContent = "";
    items.forEach(function (c) { list.appendChild(row(c)); });
    if (root.KlMotion) root.KlMotion.reveal(list); // the grey rows give way with a short fade, not a jump
    $("#emptyMsg").classList.toggle("hidden", items.length > 0);
    $("#moreBtn").classList.toggle("hidden", !next);
    root.KQAccount.plan();
  }

  function act(ev) {
    var b = ev.target.closest("[data-act]");
    if (!b) return;
    var li = b.closest("li.code"), c = items.filter(function (x) { return x.id === li.dataset.id; })[0];
    if (!c) return;
    var q = KQ(), t = q.t(), a = b.dataset.act;
    if (a === "copy") {
      var s = q.shortUrl(c.slug);
      var sw = b.querySelector(".kl-m-swap"), M = root.KlMotion; // Copy turns into Copied on the button itself, then back
      (navigator.clipboard ? navigator.clipboard.writeText(s) : Promise.reject()).then(function () {
        if (M && sw) { M.swap(sw, t.copied); setTimeout(function () { M.swap(sw, t.copyShort); }, 1600); } else U.toast(t.copied);
      }, function () { U.toast(s); });
    } else if (a === "delete") {
      U.ask(t.delQ, t.delYes, t.cancel).then(function (yes) {
        if (!yes) return;
        busy(b, true);
        return q.call("DELETE", "/api/codes/" + encodeURIComponent(c.id)).then(function () {
          items = items.filter(function (x) { return x.id !== c.id; }); draw(); U.toast(t.deleted);
        }, function (e) { busy(b, false); U.toast(q.says(e), true); });
      });
    } else root.KQPanel.toggle(li, c, a, b, function (updated) {
      items = items.map(function (x) { return x.id === updated.id ? updated : x; });
      var fresh = row(updated); li.replaceWith(fresh); root.KQPanel.toggle(fresh, updated, "qr", fresh.querySelector("[data-act=qr]"));
    });
  }

  function create(ev) {
    ev.preventDefault();
    var q = KQ(), f = ev.target, err = $("#createErr"), btn = f.querySelector("[type=submit]");
    err.textContent = "";
    var body = { target: fld(f, "target").value.trim(), label: fld(f, "label").value, interstitial: fld(f, "check").checked };
    if (!body.target) { err.textContent = q.t().e.target_empty; fld(f, "target").focus(); return; }
    if (!fld(f, "slug").disabled && fld(f, "slug").value.trim()) body.slug = fld(f, "slug").value.trim();
    busy(btn, true);
    q.call("POST", "/api/codes", { body: body }).then(function (c) {
      f.reset();
      items.unshift(c); draw();
      var li = $("#codes li.code");
      root.KQPanel.toggle(li, c, "qr", li.querySelector("[data-act=qr]"));
      U.toast(q.t().made);
    }, function (e) { err.textContent = q.says(e); }).then(function () { busy(btn, false); });
  }

  function bulk(ev) {
    var q = KQ(), t = q.t(), file = ev.target.files && ev.target.files[0], out = $("#bulkOut");
    ev.target.value = "";
    if (!file) return;
    out.textContent = t.loading;
    if (file.size > 1000000) { out.textContent = t.e.bad_file; return; }
    file.text().then(function (text) {
      var p = root.KQCsv.parse(text, C.BULK_MAX);
      if (!p.rows.length) { out.textContent = t.bulkBad; return; }
      return q.call("POST", "/api/codes/bulk", { body: { rows: p.rows } }).then(function (r) {
        out.textContent = q.fmt(t.bulkDone, { ok: r.created.length, bad: r.failed.length + p.skipped + p.over });
        var ul = el("ul", { class: "bulk-errs" });
        r.failed.slice(0, 20).forEach(function (f) { ul.appendChild(el("li", { text: q.fmt(t.bulkRow, { row: f.row, err: f.error }) })); });
        if (r.failed.length) out.appendChild(ul);
        load(true);
      });
    }).catch(function (e) { out.textContent = e instanceof root.KQApi.ApiError ? q.says(e) : t.e.bad_file; });
  }

  function exportAll() {
    var q = KQ(), b = $("#exportBtn");
    busy(b, true);
    q.call("GET", "/api/export", { raw: true }).then(function (blob) { U.download("kalpa-qr-codes.csv", blob); }, function (e) { U.toast(q.says(e), true); })
      .then(function () { busy(b, false); });
  }

  $("#codes").addEventListener("click", act);
  $("#moreBtn").addEventListener("click", function () { load(false); });
  $("#retry").addEventListener("click", function () { load(items.length === 0); });
  $("#createForm").addEventListener("submit", create);
  $("#bulkFile").addEventListener("change", bulk);
  $("#exportBtn").addEventListener("click", exportAll);

  root.KQList = {
    load: load, count: function () { return items.length + (next ? "+" : ""); },
    clear: function () { items = []; next = null; $("#codes").textContent = ""; },
    repaint: function () { if (items.length) draw(); }
  };
})(this);
