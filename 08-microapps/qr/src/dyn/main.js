/* Kalpa QR Pro dashboard: start-up, language, theme, which view shows, offline bar. Shared state lives in KQ. */
(function (root) {
  "use strict";
  var C = root.KQConfig, X = root.KQText, U = root.KQUi;
  var $ = function (s) { return document.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private mode: fine */ } }
  function phoneLang() { try { var l = String(navigator.language || "").slice(0, 2).toLowerCase(); return X.T[l] ? l : "en"; } catch (e) { return "en"; } }

  var KQ = root.KQ = {
    key: null, me: null, lang: X.T[get("kq-lang")] ? get("kq-lang") : phoneLang(),
    t: function () { return X.T[KQ.lang]; }, fmt: X.fmt, get: get, put: put, $: $, $$: $$,
    call: function (method, path, opt) { opt = opt || {}; opt.key = opt.key || KQ.key; return root.KQApi.call(method, path, opt); },
    says: function (e) { return root.KQApi.says(e, KQ.t()); },
    shortUrl: function (slug) { return C.API + "/" + slug; },
    date: function (ms) { try { return new Intl.DateTimeFormat(KQ.lang === "en" ? undefined : KQ.lang + "-IN", { dateStyle: "medium" }).format(new Date(Number(ms))); } catch (e) { return new Date(Number(ms)).toISOString().slice(0, 10); } },
    country: function (cc) {
      if (!/^[A-Z]{2}$/.test(cc) || cc === "XX") return KQ.t().unknown;
      try { return new Intl.DisplayNames([KQ.lang], { type: "region" }).of(cc) || cc; } catch (e) { return cc; }
    },
    view: function (name) {
      ["outView", "keyView", "inView"].forEach(function (id) { $("#" + id).classList.toggle("hidden", id !== name); });
      var h = $("#" + name + " h1, #" + name + " h2");
      if (h) { h.setAttribute("tabindex", "-1"); h.focus({ preventScroll: true }); }
    },
    paint: function () {
      var t = KQ.t();
      document.documentElement.lang = KQ.lang;
      $$("[data-t]").forEach(function (n) { if (t[n.dataset.t] != null) n.textContent = t[n.dataset.t]; });
      $$("[data-tp]").forEach(function (n) { if (t[n.dataset.tp] != null) n.setAttribute("placeholder", t[n.dataset.tp]); });
      $$("[data-ta]").forEach(function (n) { if (t[n.dataset.ta] != null) { n.setAttribute("aria-label", t[n.dataset.ta]); n.title = t[n.dataset.ta]; } });
      $$("[data-lang]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.lang === KQ.lang)); });
      if (KQ.me && root.KQAccount) root.KQAccount.plan();
      if (KQ.me && root.KQList) root.KQList.repaint();
    }
  };

  $$("[data-lang]").forEach(function (b) { b.addEventListener("click", function () { KQ.lang = b.dataset.lang; put("kq-lang", KQ.lang); KQ.paint(); }); });
  $("#theme").addEventListener("click", function () {
    var r = document.documentElement, dark = r.dataset.theme === "dark";
    r.dataset.theme = dark ? "light" : "dark"; put("kq-theme", r.dataset.theme);
  });
  var th = get("kq-theme"); if (th === "light" || th === "dark") document.documentElement.dataset.theme = th;

  function online() { $("#offline").classList.toggle("hidden", navigator.onLine !== false); }
  root.addEventListener("online", online); root.addEventListener("offline", online); online();

  KQ.paint();
  root.KQAccount.start();
  void U;
})(this);
