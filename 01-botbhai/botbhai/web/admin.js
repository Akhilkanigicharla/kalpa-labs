// admin.html page script (A132). Kalpa admins only: the server checks the key on every call.
(function () {
  "use strict";
  var API = "/.netlify/functions/admin", KEY = "kalpa.billing.key"; // same admin key as billing: one sign-in for both
  var DEMO = new URLSearchParams(location.search).get("demo") === "1";
  var $ = function (id) { return document.getElementById(id); };
  // The master admin key lives in sessionStorage: gone when the tab closes, never left on a phone (audit 17 Dec 2026, row 99).
  // An old copy in localStorage (before that fix) is moved once and wiped.
  try { var old = localStorage.getItem(KEY); if (old) { sessionStorage.setItem(KEY, old); localStorage.removeItem(KEY); } } catch (e) {}
  var store = { get: function () { try { return sessionStorage.getItem(KEY) || ""; } catch (e) { return ""; } },
                set: function (v) { try { v ? sessionStorage.setItem(KEY, v) : sessionStorage.removeItem(KEY); } catch (e) {} },
                lang: function (v) { try { if (v) localStorage.setItem("kalpa.admin.lang", v); return localStorage.getItem("kalpa.admin.lang") || "en"; } catch (e) { return v || "en"; } } };
  var S = { key: store.get(), data: null, armed: null, busy: false, lang: store.lang(), q: "" };

  // Words from K307 (free-model draft, checked by Claude 9 Dec 2026).
  var T = {
    en: { title: "Salons", open: "Open admin", openbtn: "Open", list: "Health", demo: "See a demo with sample salons", back: "Back to salons",
      keyhelp: "Paste your Kalpa admin key (the BILLING_ADMIN_KEY you saved in Netlify). It is forgotten when you close this tab.",
      ro: "Read-only. Opening this was written to the audit log.", last: "Last message", rem: "Reminders this week", err: "Errors today",
      pause: "Pause bot", resume: "Turn bot on", again: "Tap again to pause", view: "Support view", none: "No salons yet", never: "never",
      ok: "OK", errors: "Errors", quiet: "Quiet 3+ days", paused: "Paused", nomsg: "No messages yet.", lang: "తెలుగు",
      k_salons: "salons", k_err: "with errors", k_paused: "paused",
      find: "Find a salon", findph: "Type a name", joined: "Joined", bill: "Last bill", nobill: "No bill yet", due: "due", paid: "paid", nomatch: "No salon with that name" },
    te: { title: "సలూన్లు", open: "అడ్మిన్ తెరవండి", openbtn: "తెరవండి", list: "ఆరోగ్యం", demo: "నమూనా సలూన్లతో డెమో చూడండి", back: "సలూన్లకు తిరిగి",
      keyhelp: "మీ Kalpa అడ్మిన్ కీ (Netlifyలో పెట్టిన BILLING_ADMIN_KEY) ఇక్కడ పెట్టండి. ఈ ట్యాబ్ మూసేస్తే ఇది మరిచిపోతుంది.",
      ro: "చదవడానికి మాత్రమే. ఇది తెరిచినట్లు ఆడిట్ లాగ్‌లో రాశాం.", last: "చివరి సందేశం", rem: "ఈ వారం రిమైండర్లు", err: "ఈ రోజు తప్పులు",
      pause: "బాట్‌ను నిలిపివేయండి", resume: "బాట్ ఆన్ చేయండి", again: "బాట్ నిలిపివేయాలా? మళ్ళీ నొక్కండి", view: "సపోర్ట్ వ్యూ", none: "ఇంకా సలూన్లు లేవు", never: "ఎప్పుడూ లేదు",
      ok: "బాగుంది", errors: "తప్పులు", quiet: "3+ రోజులు నిశ్శబ్దం", paused: "ఆపేశారు", nomsg: "ఇంకా సందేశాలు లేవు.", lang: "English",
      k_salons: "సలూన్లు", k_err: "తప్పులతో", k_paused: "ఆపేశారు",
      find: "సలూన్ వెతకండి", findph: "పేరు టైప్ చేయండి", joined: "చేరిన రోజు", bill: "చివరి బిల్లు", nobill: "ఇంకా బిల్లు లేదు", due: "బాకీ", paid: "చెల్లించారు", nomatch: "ఆ పేరుతో సలూన్ లేదు" }
  };
  function t(k) { return (T[S.lang] || T.en)[k] || T.en[k]; }

  function el(tag, attrs, kids) {
    var n = document.createElement(tag);
    for (var k in attrs || {}) { if (k === "text") n.textContent = attrs[k]; else if (k.slice(0, 2) === "on") n.addEventListener(k.slice(2), attrs[k]); else if (attrs[k] != null) n.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) n.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return n;
  }
  function ago(iso) {
    if (!iso) return t("never");
    var m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 60000));
    return m < 60 ? m + " min" : m < 2880 ? Math.round(m / 60) + " h" : Math.round(m / 1440) + " d";
  }
  // Admin page reel (23 Dec 2026): the day a salon joined, in IST, and its newest bill.
  function day(iso) { var d = iso ? new Date(iso) : null; return d && !isNaN(d) ? d.toLocaleDateString(S.lang === "te" ? "te-IN" : "en-IN", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata" }) : "—"; }
  function billText(b) { return b ? "₹" + Number(b.rupees || 0).toLocaleString("en-IN") + (b.period ? " · " + b.period : "") + " · " + t(b.status === "paid" ? "paid" : "due") : t("nobill"); }
  // Search: lower-case, accents and spaces ignored, so "glow studio" finds "Glow  Studio" and Telugu names match as typed.
  function norm(x) { return String(x || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/\s+/g, " ").trim(); }
  function toast(m) { var x = $("toast"); x.textContent = m; x.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(function () { x.hidden = true; }, 4200); }

  function call(method, body) {
    if (DEMO) return Demo.call(method, body);
    return fetch(API, { method: method, headers: Object.assign({ Authorization: "Bearer " + S.key }, body ? { "Content-Type": "application/json" } : {}), body: body ? JSON.stringify(body) : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { return { status: r.status, data: d }; }); });
  }
  function showSignin(msg) { $("main").hidden = true; $("view").hidden = true; $("signin").hidden = false; $("signin-err").textContent = msg || ""; $("key").setAttribute("aria-invalid", msg ? "true" : "false"); }
  function load() {
    return call("GET").then(function (r) {
      if (r.status === 401 || r.status === 403) { store.set(""); S.key = ""; return showSignin((r.data && r.data.error) || "That key didn't work."); }
      if (r.status === 429) return showSignin(r.data.error);
      if (r.status !== 200) return toast("Couldn't load salons. Try again.");
      S.data = r.data; $("signin").hidden = true; $("main").hidden = false; render();
    }, function () { toast("You're offline."); });
  }

  function render() {
    document.documentElement.lang = S.lang === "te" ? "te" : "en";
    document.querySelectorAll("[data-t]").forEach(function (n) { n.textContent = t(n.getAttribute("data-t")); });
    $("lang").textContent = t("lang"); $("lang").setAttribute("lang", S.lang === "te" ? "en" : "te"); $("q").placeholder = t("findph");
    if (!S.data) return;
    var cs = S.data.clients || [], list = $("salons");
    var kp = $("kpis"); kp.textContent = "";
    [[cs.length, t("k_salons")], [cs.filter(function (c) { return c.health === "errors"; }).length, t("k_err")], [cs.filter(function (c) { return !c.active; }).length, t("k_paused")]]
      .forEach(function (k) { kp.appendChild(el("div", { class: "kpi" }, [el("b", { text: String(k[0]) }), el("span", { text: k[1] })])); });
    list.textContent = ""; list.setAttribute("aria-busy", "false");
    if (!cs.length) { list.appendChild(el("li", { class: "empty", text: t("none") })); return; }
    var q = norm(S.q), shown = q ? cs.filter(function (c) { return norm(c.name).indexOf(q) !== -1; }) : cs;
    if (!shown.length) { list.appendChild(el("li", { class: "empty", text: t("nomatch") })); return; }
    shown.forEach(function (c) {
      var armed = S.armed === c.id;
      var toggle = el("button", { type: "button", class: c.active ? "btn danger" : "btn ok", "data-id": c.id, onclick: function () { flip(c); } }, [c.active ? (armed ? t("again") : t("pause")) : t("resume")]);
      list.appendChild(el("li", { class: "inv salon " + c.health }, [
        el("div", { class: "top" }, [el("span", { class: "name", text: c.name }), el("span", { class: "pill " + c.health, text: t(c.health) })]),
        el("dl", { class: "stats" }, [
          el("div", {}, [el("dt", { text: t("last") }), el("dd", { text: ago(c.last_message_at) })]),
          el("div", {}, [el("dt", { text: t("rem") }), el("dd", { text: String(c.reminders_week) })]),
          el("div", {}, [el("dt", { text: t("err") }), el("dd", { text: String(c.errors_today) })]),
          el("div", {}, [el("dt", { text: t("joined") }), el("dd", { text: day(c.joined_at) })]),
          el("div", { class: "wide" }, [el("dt", { text: t("bill") }), el("dd", { class: c.last_bill && c.last_bill.status === "due" ? "due" : null, text: billText(c.last_bill) })])]),
        el("div", { class: "acts" }, [toggle, el("button", { type: "button", class: "btn ghost", onclick: function () { view(c); } }, [t("view")])])
      ]));
    });
  }

  function flip(c) {
    if (S.busy) return;
    if (c.active && S.armed !== c.id) { S.armed = c.id; render(); clearTimeout(flip.t); flip.t = setTimeout(function () { S.armed = null; render(); }, 5000); return; }
    S.busy = true; S.armed = null;
    call("POST", { action: c.active ? "pause" : "resume", client_id: c.id }).then(function (r) {
      S.busy = false;
      if (r.status !== 200) return toast((r.data && r.data.error) || "Didn't work. Try again.");
      toast(c.name.slice(0, 40) + ": " + (r.data.active ? t("ok") : t("paused"))); load();
    }, function () { S.busy = false; toast("You're offline."); });
  }

  function view(c) {
    call("POST", { action: "view", client_id: c.id }).then(function (r) {
      if (r.status !== 200) return toast((r.data && r.data.error) || "Didn't work. Try again.");
      $("view-h").textContent = r.data.client.name;
      var ul = $("msgs"); ul.textContent = "";
      var ms = (r.data.messages || []).slice().reverse();
      if (!ms.length) ul.appendChild(el("li", { class: "empty", text: t("nomsg") }));
      ms.forEach(function (m) { ul.appendChild(el("li", { class: "msg " + (m.direction === "out" ? "out" : "in") }, [el("small", { text: (m.direction === "out" ? "Bot → " : "") + m.contact + " · " + ago(m.at) }), m.body])); });
      $("main").hidden = true; $("view").hidden = false; $("view").focus(); scrollTo(0, 0);
    }, function () { toast("You're offline."); });
  }

  $("close").addEventListener("click", function () { $("view").hidden = true; $("main").hidden = false; });
  $("q").addEventListener("input", function () { S.q = $("q").value.slice(0, 80); render(); });
  $("lang").addEventListener("click", function () { S.lang = store.lang(S.lang === "te" ? "en" : "te"); render(); });
  $("signin-form").addEventListener("submit", function (e) {
    e.preventDefault(); var v = $("key").value.trim();
    if (v.length < 32) return showSignin("The admin key is 32 or more characters.");
    S.key = v; store.set(v); $("key").value = ""; load();
  });

  var Demo = { // sample salons, worst cases included (long Telugu name with emoji, errors, paused, no messages)
    clients: [
      { id: "d1", name: "శ్రీ లక్ష్మి 💇 Beauty Parlour & Spa, Dilsukhnagar Main Road Branch", niche: "salon", active: true, health: "errors", last_message_at: new Date(Date.now() - 5 * 60000).toISOString(), reminders_week: 128, errors_today: 3, joined_at: "2026-11-02T04:30:00Z", last_bill: { period: "Dec 2026", rupees: 1499, status: "due" } },
      { id: "d2", name: "Glow Studio", niche: "salon", active: true, health: "ok", last_message_at: new Date(Date.now() - 2 * 3600e3).toISOString(), reminders_week: 14, errors_today: 0, joined_at: "2026-12-01T06:00:00Z", last_bill: { period: "Nov 2026", rupees: 1499, status: "paid" } },
      { id: "d3", name: "Old Gym", niche: "gym", active: false, health: "paused", last_message_at: null, reminders_week: 0, errors_today: 0, joined_at: null, last_bill: null }],
    call: function (method, body) {
      var self = this;
      return new Promise(function (res) { setTimeout(function () {
        if (method === "GET") return res({ status: 200, data: { clients: self.clients } });
        var c = self.clients.filter(function (x) { return x.id === body.client_id; })[0];
        if (body.action === "view") return res({ status: 200, data: { read_only: true, client: { id: c.id, name: c.name }, messages: c.id === "d3" ? [] : [
          { contact: "•••• 5678", direction: "out", body: "Booked ✅ Haircut, tomorrow 5 PM. Reply 1 to confirm.", at: new Date(Date.now() - 4 * 60000).toISOString() },
          { contact: "•••• 5678", direction: "in", body: "రేపు సాయంత్రం 5 కి haircut కావాలి", at: new Date(Date.now() - 5 * 60000).toISOString() }] } });
        c.active = body.action === "resume"; c.health = c.active ? "ok" : "paused";
        res({ status: 200, data: { id: c.id, active: c.active } });
      }, 150); });
    }
  };

  render();
  if (DEMO) { $("foot").textContent = "Demo: sample salons, nothing is saved."; load(); }
  else if (S.key) load(); else showSignin();
})();
