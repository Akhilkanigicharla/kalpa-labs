/* Kalpa QR Pro dashboard: the panel under one code (QR download, edit, scans, history). One panel open per code. */
(function (root) {
  "use strict";
  var U = root.KQUi, el = U.el;
  var KQ = function () { return root.KQ; };
  // form.target is the form's own target attribute, not the input named "target": always look fields up by name.
  var fld = function (f, n) { return f.querySelector("[name=" + n + "]"); };

  function qr(c, done) {
    var q = KQ(), t = q.t(), url = q.shortUrl(c.slug), name = "kalpa-qr-" + c.slug, d = c.design, logo = "";
    var img = el("img", { class: "qr", alt: t.qr + ": " + url, width: 240, height: 240 });
    var svg = function () { return U.qrSvg(url, d, logo); };
    var paint = function () { img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg()); };
    paint();
    if (d && d.logo) U.logoData(d.logo, q.call).then(function (data) { logo = data; paint(); });
    var box = el("div", { class: "pan-qr" }, img,
      el("div", { class: "acts" },
        el("button", { type: "button", class: "btn", "data-dl": "png", text: t.png, on: { click: function () { U.qrPng(url, function (b) { if (b) U.download(name + ".png", b); }, d, logo); } } }),
        el("button", { type: "button", class: "btn ghost", "data-dl": "svg", text: t.svg, on: { click: function () { U.download(name + ".svg", new Blob([svg()], { type: "image/svg+xml" })); } } })),
      el("p", { class: "note", text: t.scanFirst }),
      // 24 Dec 2026: the design is made on the free maker, on this very short link, and saved with this code on the server
      el("a", { class: "linkish", "data-act-design": "edit", href: "./?design=" + encodeURIComponent(url) + "&code=" + encodeURIComponent(c.id), text: d ? t.designEdit : t.designNew,
        on: { click: function () { try {
          sessionStorage.setItem("kq-edit", JSON.stringify({ code: c.id, name: c.label || c.slug, design: d ? Object.assign({}, d, { logo: logo }) : null }));
          if (q.key) sessionStorage.setItem("kq-hop", q.key);   // read once and removed by the dashboard when you come back
        } catch (e) { /* the designer starts plain */ } } } }));
    if (d) {
      var row = el("div", { class: "design-acts" });
      row.appendChild(el("button", { type: "button", class: "btn ghost small", "data-act-design": "all", text: t.designAll, on: { click: function (ev) { copyAll(c, ev.currentTarget); } } }));
      row.appendChild(el("button", { type: "button", class: "btn ghost small", "data-act-design": "default", text: t.designDefault, on: { click: function (ev) { useDefault(c, ev.currentTarget); } } }));
      box.appendChild(row);
    }
    return box;
  }
  // The same design on every code (Pro), and the owner's own design for new codes and CSV uploads. The logo goes by its
  // hash, which the server already keeps.
  function copyAll(c, b) {
    var q = KQ(), t = q.t();
    U.ask(t.designAllQ, t.designAllYes, t.cancel).then(function (yes) {
      if (!yes) return;
      b.disabled = true;
      q.call("POST", "/api/codes/design", { body: { all: true, design: c.design } }).then(function (r) {
        U.toast(q.fmt(t.designAllDone, { n: r.changed })); root.KQList.load(true);
      }, function (e) { U.toast(q.says(e), true); }).then(function () { b.disabled = false; });
    });
  }
  function useDefault(c, b) {
    var q = KQ(), t = q.t();
    b.disabled = true;
    q.call("PATCH", "/api/me", { body: { design: c.design } }).then(function () { U.toast(t.designDefaultDone); }, function (e) { U.toast(q.says(e), true); })
      .then(function () { b.disabled = false; });
  }

  function edit(c, done, close) {
    var q = KQ(), t = q.t();
    var f = el("form", { class: "pan-edit", novalidate: true },
      el("label", {}, el("span", { text: t.target }), el("input", { name: "target", type: "url", inputmode: "url", maxlength: 2048, value: c.target, autocapitalize: "none", spellcheck: "false", required: true })),
      el("label", {}, el("span", { text: t.label }), el("input", { name: "label", maxlength: 80, value: c.label })),
      el("label", { class: "check" }, el("input", { name: "check", type: "checkbox", checked: !!c.interstitial }), el("span", { text: t.checkOpt })),
      el("div", { class: "acts" }, el("button", { type: "submit", class: "btn", text: t.save }), el("button", { type: "button", class: "btn ghost", text: t.cancel, on: { click: close } })),
      el("p", { class: "err", role: "alert" }));
    f.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var b = f.querySelector("[type=submit]"), err = f.querySelector(".err");
      err.textContent = "";
      if (!fld(f, "target").value.trim()) { err.textContent = t.e.target_empty; fld(f, "target").focus(); return; }
      b.disabled = true;
      q.call("PATCH", "/api/codes/" + encodeURIComponent(c.id), { body: { target: fld(f, "target").value.trim(), label: fld(f, "label").value, interstitial: fld(f, "check").checked } })
        .then(function (u) { U.toast(t.saved2); done(u); }, function (e) { err.textContent = q.says(e); b.disabled = false; });
    });
    return f;
  }

  function stats(c) {
    var q = KQ(), t = q.t(), box = el("div", { class: "pan-stats" }), body = el("div", { class: "stats-body" });
    var seg = el("div", { class: "segs", role: "group", "aria-label": t.stats });
    [[7, t.d7], [30, t.d30], [365, t.d365]].forEach(function (d) {
      seg.appendChild(el("button", { type: "button", class: "seg2", "aria-pressed": String(d[0] === 30), "data-days": d[0], text: d[1], on: { click: function () { show(d[0]); } } }));
    });
    var csvBtn = el("button", { type: "button", class: "btn ghost", text: t.csv });
    var days = 30;
    csvBtn.addEventListener("click", function () {
      csvBtn.disabled = true;
      q.call("GET", "/api/codes/" + encodeURIComponent(c.id) + "/stats?format=csv&days=" + days, { raw: true })
        .then(function (b) { U.download("kalpa-qr-" + c.slug + "-scans.csv", b); }, function (e) { U.toast(q.says(e), true); })
        .then(function () { csvBtn.disabled = false; });
    });
    function show(d) {
      days = d;
      Array.prototype.forEach.call(seg.children, function (b) { b.setAttribute("aria-pressed", String(Number(b.dataset.days) === d)); });
      body.textContent = "";
      body.appendChild(el("div", { class: "sk-line w90 tall", "aria-hidden": "true" }));
      body.setAttribute("aria-busy", "true");
      q.call("GET", "/api/codes/" + encodeURIComponent(c.id) + "/stats?days=" + d).then(function (s) {
        body.textContent = "";
        var tot = body.appendChild(el("p", { class: "total", text: s.total === 1 ? t.total1 : q.fmt(t.total, { n: s.total }) }));
        if (window.KlMotion && s.total > 1) { var pp = t.total.split("{n}"); window.KlMotion.count(tot, s.total, { prefix: pp[0], suffix: pp[1] || "" }); } // motion kit 2
        if (!q.me.pro) body.appendChild(el("p", { class: "note", text: t.proStats }));
        if (!s.total) { body.appendChild(el("p", { class: "muted", text: t.noScans })); return; }
        body.appendChild(el("h4", { text: t.byDay }));
        body.appendChild(U.columns(s.byDay, s.days, t.byDay));
        body.appendChild(el("h4", { text: t.byCountry }));
        body.appendChild(U.bars(s.byCountry.map(function (r) { return { name: q.country(r.country), n: Number(r.n) }; }), t.byCountry));
        body.appendChild(el("h4", { text: t.byDevice }));
        body.appendChild(U.bars(s.byDevice.map(function (r) { return { name: t[r.device] || r.device, n: Number(r.n) }; }), t.byDevice));
        body.appendChild(el("div", { class: "acts one" }, csvBtn));
      }, function (e) {
        body.textContent = "";
        body.appendChild(el("p", { class: "err", text: q.says(e) }));
        body.appendChild(el("button", { type: "button", class: "btn ghost", text: t.retry, on: { click: function () { show(days); } } }));
      }).then(function () { body.removeAttribute("aria-busy"); });
    }
    box.appendChild(seg); box.appendChild(body);
    show(30);
    return box;
  }

  function history(c) {
    var q = KQ(), t = q.t(), box = el("div", { class: "pan-hist", "aria-busy": "true" }, el("div", { class: "sk-line w90", "aria-hidden": "true" }));
    q.call("GET", "/api/codes/" + encodeURIComponent(c.id) + "/history").then(function (h) {
      box.textContent = "";
      if (!h.items.length) { box.appendChild(el("p", { class: "muted", text: t.noHist })); return; }
      var ol = el("ol", { class: "hist" });
      h.items.forEach(function (e) {
        ol.appendChild(el("li", {}, el("time", { datetime: new Date(Number(e.at)).toISOString(), text: q.date(e.at) }), " ",
          el("strong", { text: t["ev_" + e.kind] || e.kind }), e.detail ? el("span", { class: "hist-d", text: e.detail }) : null));
      });
      box.appendChild(ol);
    }, function (e) { box.textContent = ""; box.appendChild(el("p", { class: "err", text: q.says(e) })); })
      .then(function () { box.removeAttribute("aria-busy"); });
    return box;
  }

  // Opens kind under the code, or closes it when it is already open. done(updatedCode) after a save.
  function toggle(li, c, kind, btn, done) {
    var p = li.querySelector(".panel"), open = p.dataset.kind === kind && !p.classList.contains("hidden");
    li.querySelectorAll("[aria-expanded]").forEach(function (b) { b.setAttribute("aria-expanded", "false"); });
    p.textContent = "";
    if (open) { p.classList.add("hidden"); p.dataset.kind = ""; return; }
    var close = function () { toggle(li, c, kind, btn); btn.focus(); };
    var node = kind === "qr" ? qr(c) : kind === "edit" ? edit(c, done || function () {}, close) : kind === "stats" ? stats(c) : history(c);
    p.appendChild(node);
    p.dataset.kind = kind;
    p.classList.remove("hidden");
    if (btn) btn.setAttribute("aria-expanded", "true");
    var first = p.querySelector("input");
    if (first && kind === "edit") first.focus();
  }

  root.KQPanel = { toggle: toggle };
})(this);
