/* Small DOM helpers for the dashboard. Text always goes in with textContent (never as HTML), so a code's
   label or link can't inject markup. Also: toasts, the confirm dialog, downloads, QR images and scan bars. */
(function (root) {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs) {
    var n = tag.indexOf("svg:") === 0 ? document.createElementNS(NS, tag.slice(4)) : document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v == null || v === false) return;
      if (k === "text") n.textContent = v;
      else if (k === "on") Object.keys(v).forEach(function (ev) { n.addEventListener(ev, v[ev]); });
      else n.setAttribute(k, v === true ? "" : String(v));
    });
    for (var i = 2; i < arguments.length; i++) {
      var c = arguments[i];
      if (c == null || c === false) continue;
      n.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    }
    return n;
  }

  var toastTimer;
  function toast(msg, bad) {
    var t = document.getElementById("toast");
    t.textContent = msg;
    t.classList.toggle("bad", !!bad);
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove("show"); }, bad ? 6000 : 3500);
  }

  // A real <dialog>: focus stays inside it, Esc cancels. Resolves true only on the confirm button.
  function ask(text, yes, no) {
    var d = document.getElementById("ask");
    document.getElementById("askText").textContent = text;
    document.getElementById("askYes").textContent = yes;
    document.getElementById("askNo").textContent = no;
    return new Promise(function (resolve) {
      d.addEventListener("close", function done() { d.removeEventListener("close", done); resolve(d.returnValue === "yes"); });
      d.returnValue = "";
      if (typeof d.showModal === "function") d.showModal(); else resolve(root.confirm(text));
    });
  }

  function download(name, blob) {
    var u = URL.createObjectURL(blob);
    var a = el("a", { href: u, download: name, hidden: true });
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(u); a.remove(); }, 1000);
  }

  // QR of a short link, drawn with the code's own design (kept on the server with the code, 24 Dec 2026) or plain.
  // A logo is fetched once by its hash and kept on this phone; `logo` is its PNG data URL, or "" while it loads.
  function rowsFor(text, d) { return root.KalpaRender.matrix(text, d && d.logo ? "H" : "M"); }
  function withLogo(d, logo) { return d ? Object.assign({}, d, { logo: d.logo ? logo || "" : "" }) : null; }
  function qrSvg(text, d, logo) {
    if (!d) return root.KalpaRender.svg(root.KalpaRender.matrix(text, "M"), { title: text });
    return root.KalpaStyle.svg(rowsFor(text, d), withLogo(d, logo), text);
  }
  function qrPng(text, cb, d, logo) {
    if (!d) {
      var rows = root.KalpaRender.matrix(text, "M"), q = 4, s = 16, n = rows.length, w = (n + q * 2) * s;
      var c = el("canvas", { width: w, height: w }), x = c.getContext("2d");
      x.fillStyle = "#FFFFFF"; x.fillRect(0, 0, w, w); x.fillStyle = "#111111";
      for (var r = 0; r < n; r++) for (var k = 0; k < n; k++) if (rows[r][k]) x.fillRect((k + q) * s, (r + q) * s, s, s);
      return c.toBlob(cb, "image/png");
    }
    var dd = withLogo(d, logo), draw = function (img) { root.KalpaStyle.canvas(rowsFor(text, d), dd, 24, img).toBlob(cb, "image/png"); };
    if (!dd.logo) return draw(null);
    var im = new Image(); im.onload = function () { draw(im); }; im.onerror = function () { draw(null); }; im.src = dd.logo;
  }
  var logos = {};
  function logoData(hash, call) {
    if (!hash) return Promise.resolve("");
    if (logos[hash]) return Promise.resolve(logos[hash]);
    try { var kept = localStorage.getItem("kq-logo:" + hash); if (kept) return Promise.resolve(logos[hash] = kept); } catch (e) { /* private mode */ }
    return call("GET", "/api/logos/" + hash).then(function (r) {
      logos[hash] = r.data; try { localStorage.setItem("kq-logo:" + hash, r.data); } catch (e) { /* full: fetched again next time */ }
      return r.data;
    }, function () { return ""; });
  }

  // Horizontal bars: [{name, n}] -> an SVG list readable by screen readers (each bar has its own text).
  function bars(items, title) {
    var max = Math.max.apply(null, items.map(function (i) { return i.n; }).concat([1]));
    var row = 32, h = items.length * row;
    var svg = el("svg:svg", { viewBox: "0 0 320 " + h, class: "bars", role: "img", "aria-label": title, preserveAspectRatio: "none" });
    items.forEach(function (it, i) {
      var y = i * row, w = Math.max(2, Math.round((it.n / max) * 180));
      svg.appendChild(el("svg:text", { x: 0, y: y + 20, class: "bl", text: it.name }));
      svg.appendChild(el("svg:rect", { x: 110, y: y + 7, width: w, height: 18, rx: 4, class: "bb" }));
      svg.appendChild(el("svg:text", { x: 116 + w, y: y + 20, class: "bn", text: String(it.n) }));
    });
    return svg;
  }

  // Columns by day: every day in the window gets a column, so quiet days show as gaps, not as missing dates.
  function columns(byDay, days, title, now) {
    var map = {}, out = [], t = now || Date.now();
    byDay.forEach(function (r) { map[r.day] = Number(r.n); });
    for (var i = days - 1; i >= 0; i--) { var d = new Date(t - i * 86400000).toISOString().slice(0, 10); out.push({ day: d, n: map[d] || 0 }); }
    var max = Math.max.apply(null, out.map(function (o) { return o.n; }).concat([1]));
    var w = 320, h = 120, bw = w / out.length;
    var svg = el("svg:svg", { viewBox: "0 0 " + w + " " + (h + 18), class: "cols", role: "img", "aria-label": title });
    out.forEach(function (o, i) {
      var bh = o.n ? Math.max(2, (o.n / max) * h) : 0;
      var r = el("svg:rect", { x: (i * bw + bw * 0.15).toFixed(2), y: (h - bh).toFixed(2), width: (bw * 0.7).toFixed(2), height: bh.toFixed(2), rx: 2, class: "bb" });
      r.appendChild(el("svg:title", { text: o.day + ": " + o.n }));
      svg.appendChild(r);
    });
    svg.appendChild(el("svg:text", { x: 0, y: h + 15, class: "bl", text: out[0].day }));
    svg.appendChild(el("svg:text", { x: w, y: h + 15, class: "bl", "text-anchor": "end", text: out[out.length - 1].day }));
    return svg;
  }

  function skeleton(list, n) {
    list.textContent = "";
    for (var i = 0; i < n; i++) list.appendChild(el("li", { class: "code sk", "aria-hidden": "true" }, el("span", { class: "sk-line w60" }), el("span", { class: "sk-line w90" }), el("span", { class: "sk-line w40" })));
  }

  root.KQUi = { logoData: logoData, el: el, toast: toast, ask: ask, download: download, qrSvg: qrSvg, qrPng: qrPng, bars: bars, columns: columns, skeleton: skeleton };
})(this);
