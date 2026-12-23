/* PinVeil site chrome, shared by every page: theme switch, phone menu, copy buttons on code, code tabs, the offline
   notice, and small DOM helpers (no innerHTML anywhere: text goes in as text). */
(function (g) {
  "use strict";
  var d = g.document;

  // h("p", {class: "x", onclick: fn}, "text", child) -> element
  function h(tag, attrs) {
    var e = d.createElement(tag), kids = Array.prototype.slice.call(arguments, 2);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v == null || v === false) return;
      if (k.slice(0, 2) === "on" && typeof v === "function") e.addEventListener(k.slice(2), v);
      else if (k === "class") e.className = v;
      else if (k === "text") e.textContent = v;
      else e.setAttribute(k, v === true ? "" : String(v));
    });
    kids.forEach(function add(c) {
      if (c == null || c === false) return;
      if (Array.isArray(c)) return c.forEach(add);
      e.appendChild(typeof c === "object" ? c : d.createTextNode(String(c)));
    });
    return e;
  }
  function clear(e) { while (e && e.firstChild) e.removeChild(e.firstChild); return e; }

  var toastTimer = null;
  function toast(text) {
    var t = d.getElementById("pv-toast");
    if (!t) { t = h("div", { id: "pv-toast", class: "toast", role: "status" }); d.body.appendChild(t); }
    t.textContent = text; t.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.add("hidden"); }, 3200);
  }

  // copy text: the async clipboard, then the old select-and-copy for older browsers
  function copyText(text) {
    if (g.navigator.clipboard && g.isSecureContext) return g.navigator.clipboard.writeText(text);
    return new Promise(function (res, rej) {
      var ta = h("textarea", { "aria-hidden": "true", class: "sr", readonly: true });
      ta.value = text; d.body.appendChild(ta); ta.select();
      try { d.execCommand("copy") ? res() : rej(new Error("copy")); } catch (e) { rej(e); } finally { ta.remove(); }
    });
  }

  // a dialog that works where <dialog>.showModal doesn't exist yet
  function openDialog(dlg) {
    if (typeof dlg.showModal === "function") { try { dlg.showModal(); return; } catch (e) { /* fall through */ } }
    dlg.setAttribute("open", "");
  }
  function closeDialog(dlg) {
    if (typeof dlg.close === "function") { try { dlg.close(); } catch (e) { /* ignore */ } }
    dlg.removeAttribute("open");
  }

  function initTheme() {
    try { var t = g.localStorage.getItem("pinveil-theme"); if (t === "light" || t === "dark") d.documentElement.dataset.theme = t; } catch (e) { /* private mode */ }
    var btn = d.getElementById("theme");
    if (!btn) return;
    btn.addEventListener("click", function () {
      var root = d.documentElement, mq = g.matchMedia ? g.matchMedia("(prefers-color-scheme: dark) and (max-width: 0px)").matches : false;
      var dark = root.dataset.theme ? root.dataset.theme === "dark" : mq;
      root.dataset.theme = dark ? "light" : "dark";
      try { g.localStorage.setItem("pinveil-theme", root.dataset.theme); } catch (e) { /* private mode */ }
    });
  }

  function initMenu() {
    var btn = d.getElementById("menuBtn"), menu = d.getElementById("menu");
    if (!btn || !menu) return;
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!open));
      menu.classList.toggle("hidden", open);
    });
    d.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") { btn.click(); btn.focus(); }
    });
  }

  // every .code block gets a header with its language and a Copy button
  function initCode(root) {
    (root || d).querySelectorAll(".code[data-lang]").forEach(function (box) {
      if (box.querySelector(".code-head")) return;
      var pre = box.querySelector("pre");
      var btn = h("button", { type: "button", class: "copy", "data-no-tap": true, "aria-label": "Copy the " + box.dataset.lang + " code" }, "Copy");
      btn.addEventListener("click", function () {
        copyText(pre.textContent.replace(/\n$/, "")).then(function () {
          btn.textContent = "Copied"; btn.classList.add("done");
          setTimeout(function () { btn.textContent = "Copy"; btn.classList.remove("done"); }, 1800);
        }).catch(function () { toast("Couldn't copy. Select the code and copy it by hand."); });
      });
      box.insertBefore(h("div", { class: "code-head" }, h("span", null, box.dataset.lang), btn), pre);
    });
  }

  // tabs: [role=tablist] with buttons[aria-controls]; arrow keys move between tabs (WAI-ARIA tabs pattern)
  function initTabs(root) {
    (root || d).querySelectorAll("[role=tablist]").forEach(function (list) {
      var tabs = Array.prototype.slice.call(list.querySelectorAll("[role=tab]"));
      function pick(t, focus) {
        tabs.forEach(function (x) {
          var on = x === t;
          x.setAttribute("aria-selected", String(on)); x.tabIndex = on ? 0 : -1;
          var p = d.getElementById(x.getAttribute("aria-controls")); if (p) p.hidden = !on;
        });
        if (focus) t.focus();
        if (list.dataset.remember) { try { g.localStorage.setItem(list.dataset.remember, t.dataset.key || t.id); } catch (e) { /* ignore */ } }
      }
      tabs.forEach(function (t, i) {
        t.addEventListener("click", function () { pick(t); });
        t.addEventListener("keydown", function (e) {
          var j = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : null;
          if (j === null) return;
          e.preventDefault(); pick(tabs[(j + tabs.length) % tabs.length], true);
        });
      });
      var saved = null;
      if (list.dataset.remember) { try { saved = g.localStorage.getItem(list.dataset.remember); } catch (e) { /* ignore */ } }
      pick(tabs.filter(function (t) { return (t.dataset.key || t.id) === saved; })[0] || tabs.filter(function (t) { return t.getAttribute("aria-selected") === "true"; })[0] || tabs[0]);
    });
  }

  function initOffline() {
    var bar = null;
    function show() {
      if (g.navigator.onLine !== false) { if (bar) bar.classList.add("hidden"); return; }
      if (!bar) { bar = h("div", { class: "offline", role: "status" }, "You're offline. What you've typed stays here; we'll carry on when you're back."); d.body.insertBefore(bar, d.body.firstChild); }
      bar.classList.remove("hidden");
    }
    g.addEventListener("online", show); g.addEventListener("offline", show); show();
  }

  function time(iso) {
    var t = new Date(iso);
    if (isNaN(t)) return "";
    try { return t.toLocaleString(undefined, { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }); }
    catch (e) { return t.toISOString().replace("T", " ").slice(0, 16) + " UTC"; }
  }

  g.PVSite = { h: h, clear: clear, toast: toast, copyText: copyText, openDialog: openDialog, closeDialog: closeDialog, initCode: initCode, initTabs: initTabs, time: time };

  // Docs menu: open beside the page on wide screens, folded under "Docs pages" on phones so the guide is the first screen (UI pass 23 Dec 2026)
  function initDocNav() {
    var nav = d.querySelector(".docnav details");
    if (!nav || !g.matchMedia) return;
    var wide = g.matchMedia("(min-width: 960px)");
    function fit() { nav.open = wide.matches; }
    fit();
    if (wide.addEventListener) wide.addEventListener("change", fit);
  }

  // A box that scrolls sideways (code, wide tabs) takes keyboard focus, so keyboard users can scroll it too (axe scrollable-region-focusable)
  function initScrollRegions() {
    d.querySelectorAll("pre, .tabs, [role=tablist], .tablewrap").forEach(function (el) {
      if (el.scrollWidth > el.clientWidth + 1 && !el.hasAttribute("tabindex")) {
        el.tabIndex = 0;
        if (!el.getAttribute("aria-label") && el.tagName === "PRE") el.setAttribute("aria-label", "Code, scrolls sideways");
      }
    });
  }

  function boot() { initTheme(); initMenu(); initCode(); initTabs(); initOffline(); initDocNav(); initScrollRegions(); }
  if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", boot); else boot();
})(window);
