// A134 owner app shell, shared by dashboard.html and inbox.html (load it before the page script):
// Telugu / English switch, offline banner, "add to home screen", hand-over alerts (Web Push), service worker.
// Static words: <el data-te="తెలుగు">English</el>. Page scripts: OwnerApp.t("English", "తెలుగు") and OwnerApp.onLang(render).
(function () {
  "use strict";
  var LANG_KEY = "botbhai.lang", KEY = "botbhai.inbox.key", PUSH = "/.netlify/functions/push";
  var DEMO = new URLSearchParams(location.search).get("demo") === "1";
  var get = function (k) { try { return localStorage.getItem(k) || ""; } catch (e) { return ""; } };
  var set = function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} };
  var hashLang = /(?:^|[#&])lang=(te|en)\b/.exec(location.hash);
  if (hashLang) set(LANG_KEY, hashLang[1]);
  var lang = get(LANG_KEY) || (/^te\b/i.test(navigator.language || "") ? "te" : "en");
  var subs = [];
  var A = window.OwnerApp = {
    get lang() { return lang; },
    t: function (en, te) { return lang === "te" && te ? te : en; },
    onLang: function (fn) { subs.push(fn); },
    refresh: function () { if (ready) ready.then(pushUi).catch(function () {}); }, // call after sign-in
    setLang: function (l) { lang = l === "te" ? "te" : "en"; set(LANG_KEY, lang); apply(); subs.forEach(function (f) { try { f(lang); } catch (e) {} }); },
  };
  function apply() {
    document.documentElement.lang = lang === "te" ? "te" : "en";
    document.querySelectorAll("[data-te]").forEach(function (n) {
      if (!n.hasAttribute("data-en")) n.setAttribute("data-en", n.textContent);
      n.textContent = lang === "te" ? n.getAttribute("data-te") : n.getAttribute("data-en");
    });
    document.querySelectorAll("[data-te-label]").forEach(function (n) {
      if (!n.hasAttribute("data-en-label")) n.setAttribute("data-en-label", n.getAttribute("aria-label") || "");
      n.setAttribute("aria-label", lang === "te" ? n.getAttribute("data-te-label") : n.getAttribute("data-en-label"));
    });
    var b = document.getElementById("oa-lang");
    if (b) { b.textContent = lang === "te" ? "English" : "తెలుగు"; b.setAttribute("lang", lang === "te" ? "en" : "te"); b.setAttribute("aria-label", lang === "te" ? "Switch to English" : "తెలుగులో చూడండి"); }
    var al = document.getElementById("oa-push"); if (al && !al.disabled) al.textContent = A.t("Turn on alerts", "అలర్ట్‌లు ఆన్ చేయండి");
    var ins = document.getElementById("oa-install"); if (ins) ins.textContent = A.t("Add to home screen", "హోమ్ స్క్రీన్‌లో పెట్టండి");
    var ios = document.getElementById("oa-ios"); if (ios) ios.textContent = A.t("To keep this app: tap Share, then “Add to Home Screen”.", "ఈ యాప్ ఫోన్‌లో ఉంచాలంటే: Share నొక్కి, “Add to Home Screen” ఎంచుకోండి.");
    var off = document.getElementById("oa-offline"); if (off) off.textContent = A.t("No internet. Showing what was saved on this phone.", "ఇంటర్నెట్ లేదు. ఈ ఫోన్‌లో ఉన్నవి చూపిస్తున్నాం.");
  }
  function el(tag, attrs) { var n = document.createElement(tag); for (var k in attrs) n.setAttribute(k, attrs[k]); return n; }
  function toast(m) { var t = document.getElementById("toast"); if (!t) return; t.textContent = m; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(function () { t.hidden = true; }, 4000); }

  // ---------- the bar under the header: language, install, alerts
  var bar = el("div", { class: "oa-bar", id: "oa-bar" });
  var langBtn = el("button", { type: "button", class: "oa-btn", id: "oa-lang" });
  langBtn.addEventListener("click", function () { A.setLang(lang === "te" ? "en" : "te"); });
  bar.appendChild(langBtn);
  var offline = el("p", { class: "oa-offline", id: "oa-offline", role: "status" }); offline.hidden = navigator.onLine !== false;
  // navigator.onLine can say "online" with no real connection, so also ask our own API once (never cached by the service worker)
  function probe() { fetch(PUSH, { cache: "no-store" }).then(function () { offline.hidden = true; }, function () { offline.hidden = false; }); }
  addEventListener("online", function () { offline.hidden = true; probe(); });
  addEventListener("offline", function () { offline.hidden = false; });

  var standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  var deferred = null;
  addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault(); deferred = e;
    if (document.getElementById("oa-install")) return;
    var b = el("button", { type: "button", class: "oa-btn", id: "oa-install" });
    b.addEventListener("click", function () { if (!deferred) return; deferred.prompt(); deferred.userChoice.then(function () { deferred = null; b.remove(); }); });
    bar.appendChild(b); apply();
  });
  if (!standalone && /iP(hone|ad|od)/.test(navigator.userAgent) && !("onbeforeinstallprompt" in window)) bar.appendChild(el("p", { class: "oa-hint", id: "oa-ios" }));

  // ---------- service worker (https or localhost); drop the A286 inbox-only one so push has one home
  var swOk = "serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1");
  var ready = swOk ? navigator.serviceWorker.register("owner-sw.js", { scope: "./" }).then(function () {
    navigator.serviceWorker.getRegistrations().then(function (rs) { rs.forEach(function (r) { if (/\/inbox\.html$/.test(r.scope)) r.unregister(); }); });
    return navigator.serviceWorker.ready;
  }) : null;

  // ---------- alerts (Web Push). Signed in (or demo), push supported, and not already on.
  function b64uToBytes(s) { var b = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)); var a = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; }
  function pushUi(reg) {
    if (!reg || !("PushManager" in window) || !("Notification" in window) || Notification.permission === "denied") return;
    if ((!DEMO && !get(KEY)) || pushUi.busy || document.getElementById("oa-push")) return;
    pushUi.busy = true; // sign-in and page load can both ask; one button only
    reg.pushManager.getSubscription().then(function (cur) {
      pushUi.busy = false;
      if ((cur && Notification.permission === "granted") || document.getElementById("oa-push")) return;
      var b = el("button", { type: "button", class: "oa-btn primary", id: "oa-push" });
      b.addEventListener("click", function () { turnOn(reg, b); });
      bar.appendChild(b); apply();
    }).catch(function () {});
  }
  function turnOn(reg, b) {
    b.disabled = true;
    Notification.requestPermission().then(function (p) {
      if (p !== "granted") throw new Error("perm");
      if (DEMO) return reg.showNotification(A.t("BotBhai is on", "BotBhai పని చేస్తోంది"), { body: A.t("This is how a hand-over alert looks.", "కస్టమర్ మీ కోసం అడిగితే ఇలా తెలుస్తుంది."), tag: "test", icon: "icons/inbox-192.png", data: { url: "/inbox.html?demo=1" } });
      return fetch(PUSH).then(function (r) { return r.json(); }).then(function (d) {
        if (!d.public_key) throw new Error("nokey");
        return reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64uToBytes(d.public_key) });
      }).then(function (sub) {
        return fetch(PUSH, { method: "POST", headers: { Authorization: "Bearer " + get(KEY), "Content-Type": "application/json" }, body: JSON.stringify({ action: "subscribe", subscription: sub.toJSON(), lang: lang }) })
          .then(function (r) { if (!r.ok) throw new Error("save"); });
      });
    }).then(function () { b.remove(); toast(A.t("Alerts are on. You'll get a ping when a customer needs you.", "అలర్ట్‌లు ఆన్ అయ్యాయి. కస్టమర్ మీ కోసం అడిగితే ఫోన్‌కి తెలుస్తుంది.")); })
      .catch(function (e) {
        b.disabled = false; apply();
        toast(e.message === "perm" ? A.t("Alerts are blocked. Allow notifications for this site in your phone settings.", "అలర్ట్‌లు ఆగిపోయాయి. ఫోన్ సెట్టింగ్స్‌లో ఈ సైట్‌కి నోటిఫికేషన్లు అనుమతించండి.")
          : e.message === "nokey" ? A.t("Alerts aren't ready yet. Kalpa is setting them up.", "అలర్ట్‌లు ఇంకా సిద్ధం కాలేదు. Kalpa సెట్ చేస్తోంది.")
          : A.t("Couldn't turn on alerts. Try again.", "అలర్ట్‌లు ఆన్ కాలేదు. మళ్ళీ ప్రయత్నించండి."));
      });
  }

  var CSS = ".oa-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0 0}.oa-bar:empty{display:none}" +
    ".oa-btn{min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--rule);background:var(--panel);color:var(--fg);font:inherit;font-size:15px;cursor:pointer}" +
    ".oa-btn.primary{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}.oa-btn:disabled{opacity:.6}" +
    ".oa-btn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.oa-hint{margin:0;font-size:14px;color:var(--muted);flex-basis:100%}" +
    ".oa-offline{position:sticky;top:0;z-index:30;margin:0;padding:10px 16px;background:var(--hero);color:var(--hero-fg);font-size:15px;text-align:center}" +
    ".day-sum{margin:12px 0 0;padding:12px 14px;border-radius:var(--r-m,12px);background:var(--soft);color:var(--fg);font-size:15px;line-height:1.5}.day-sum:empty{display:none}" +
    "html:lang(te){line-height:1.6}html:lang(te) *{letter-spacing:0!important;text-transform:none!important}" +
    "html:lang(te) :is(h2,h3,.eyebrow,.kpi span,.pill,.chip,.tab,.count,[data-te]){font-family:\"Anek Telugu\",\"Anek Latin\",ui-sans-serif,system-ui,sans-serif}"; // tracked caps split Telugu letters
  function mount() {
    var st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
    var head = document.querySelector("header.topbar, header.hero");
    if (head) head.insertAdjacentElement("afterend", bar); else document.body.prepend(bar);
    var slot = document.getElementById("oa-slot"); if (slot) slot.appendChild(langBtn); // 18 Dec 2026: language is a small control in the top bar
    document.body.prepend(offline);
    apply(); probe();
    if (ready) ready.then(pushUi).catch(function () {});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount); else mount();
})();
