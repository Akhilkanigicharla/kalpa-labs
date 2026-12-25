// onboard.html page script (A133). Same checks as the server (onboard-rules.js = core/onboard.js).
// Form mode: owner fills the form → POST submit (Turnstile when the server asks). Owner mode: after the invite link
// (#access_token=… from Supabase Auth) the page shows the 10 test chats and a two-tap Go live.
(function () {
  "use strict";
  var API = "/.netlify/functions/onboard", R = window.KalpaOnboard;
  var Q = new URLSearchParams(location.search), DEMO = Q.get("demo") === "1", DEMO_OWNER = Q.get("demo") === "owner";
  var $ = function (id) { return document.getElementById(id); };
  var lang = (function () { try { return localStorage.getItem("kalpa.onboard.lang") || "en"; } catch (e) { return "en"; } })();
  var S = { token: "", client: Q.get("c") || "", armed: false, busy: false, errors: [], status: null };

  var T = {
    en: { title: "Set up your BotBhai", sub: "Five minutes. Your bot is built from these answers, tested, and stays off until you tap Go live.",
      about: "Your salon", business: "Salon name", owner_name: "Your name", address: "Full address", owner_whatsapp: "Your WhatsApp number",
      owner_email: "Email (your login link goes here)", open: "Opens at", close: "Closes at", chairs: "How many customers can you serve at the same time?", weekly_off: "Weekly holiday (tap the days you are closed)",
      services: "Services and prices", s_name: "Service", s_price: "Price ₹", s_min: "Minutes", add: "+ Add a service", remove: "Remove",
      review_link: "Google review link (optional)", consent: "I agree to the", privacy: "privacy notice", submit: "Send to Kalpa", sending: "Sending…",
      step1: "Step 1 of 3: about you", step2: "Step 2 of 3: days and services", step3: "Step 3 of 3: review link and consent", saved: "Saved on this phone. You can close this page and finish later.",
      demo: "See a filled-in demo", sent: "Got it", sent2: "We built your bot from these answers. Kalpa will run 10 test chats and email you a login link. Your bot stays off until you tap Go live.",
      golive: "Go live", again: "Tap again to turn your bot on", isLive: "Your bot is on ✅", fix: "Some answers need a fix (marked in red).",
      human: "Please finish the 'I am human' check below.", net: "No internet? Your answers are still here. Try again.",
      passed: "test chats passed", notyet: "Kalpa has not run the test chats yet. We will message you.", stale: "Your setup changed after the test. Kalpa will test again.",
      needAll: "Go live opens when all 10 pass.", foot: "Your answers are used only to set up your bot (DPDP). Questions? WhatsApp Kalpa Labs.", lang: "తెలుగు",
      days: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], signin: "Your login link has expired. Ask Kalpa for a new one." },
    te: { title: "మీ BotBhai సెటప్", sub: "ఐదు నిమిషాలు. ఈ జవాబులతో మీ బాట్ తయారై, టెస్ట్ అవుతుంది. మీరు Go live నొక్కే వరకు ఆఫ్‌లోనే ఉంటుంది.",
      about: "మీ సలూన్", business: "సలూన్ పేరు", owner_name: "మీ పేరు", address: "పూర్తి చిరునామా", owner_whatsapp: "మీ WhatsApp నంబర్",
      owner_email: "ఈమెయిల్ (లాగిన్ లింక్ ఇక్కడికి వస్తుంది)", open: "తెరిచే సమయం", close: "మూసే సమయం", chairs: "ఒకేసారి ఎంతమంది కస్టమర్లకు సేవ చేయగలరు?", weekly_off: "వారపు సెలవు (మూసి ఉండే రోజులు నొక్కండి)",
      services: "సేవలు, ధరలు", s_name: "సేవ", s_price: "ధర ₹", s_min: "నిమిషాలు", add: "+ సేవ చేర్చండి", remove: "తీసేయండి",
      review_link: "Google రివ్యూ లింక్ (ఐచ్ఛికం)", consent: "నేను ఒప్పుకుంటున్నాను:", privacy: "ప్రైవసీ నోటీసు", submit: "Kalpaకు పంపండి", sending: "పంపుతున్నాం…",
      step1: "దశ 1 / 3: మీ వివరాలు", step2: "దశ 2 / 3: సెలవులు, సేవలు", step3: "దశ 3 / 3: రివ్యూ లింక్, అంగీకారం", saved: "ఈ ఫోన్‌లో సేవ్ అయింది. పేజీ మూసి, తర్వాత పూర్తి చేయవచ్చు.",
      demo: "నింపిన డెమో చూడండి", sent: "అందింది", sent2: "ఈ జవాబులతో మీ బాట్ తయారైంది. Kalpa 10 టెస్ట్ చాట్లు చేసి మీకు లాగిన్ లింక్ ఈమెయిల్ చేస్తుంది. మీరు Go live నొక్కే వరకు బాట్ ఆఫ్‌లోనే ఉంటుంది.",
      golive: "Go live", again: "బాట్ ఆన్ చేయాలా? మళ్ళీ నొక్కండి", isLive: "మీ బాట్ ఆన్ అయింది ✅", fix: "కొన్ని జవాబులు సరిచేయాలి (ఎరుపులో చూపాం).",
      human: "కింద 'నేను మనిషిని' చెక్ పూర్తి చేయండి.", net: "ఇంటర్నెట్ లేదా? మీ జవాబులు ఇక్కడే ఉన్నాయి. మళ్ళీ ప్రయత్నించండి.",
      passed: "టెస్ట్ చాట్లు పాస్ అయ్యాయి", notyet: "Kalpa ఇంకా టెస్ట్ చాట్లు చేయలేదు. మేము మీకు మెసేజ్ చేస్తాం.", stale: "టెస్ట్ తర్వాత సెటప్ మారింది. Kalpa మళ్ళీ టెస్ట్ చేస్తుంది.",
      needAll: "10కి 10 పాస్ అయితేనే Go live తెరుచుకుంటుంది.", foot: "మీ జవాబులు మీ బాట్ సెటప్‌కు మాత్రమే (DPDP). ప్రశ్నలు ఉంటే Kalpa Labsకు WhatsApp చేయండి.", lang: "English",
      days: ["ఆది", "సోమ", "మంగళ", "బుధ", "గురు", "శుక్ర", "శని"], signin: "మీ లాగిన్ లింక్ గడువు ముగిసింది. Kalpaను కొత్తది అడగండి." }
  };
  function t(k) { return (T[lang] || T.en)[k] || T.en[k]; }
  function toast(msg) { var x = $("toast"); x.textContent = msg; x.hidden = false; clearTimeout(toast.h); toast.h = setTimeout(function () { x.hidden = true; }, 3500); }
  function el(tag, attrs, kids) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (a) { if (a === "text") n.textContent = attrs[a]; else n.setAttribute(a, attrs[a]); });
    (kids || []).forEach(function (k) { n.appendChild(k); });
    return n;
  }

  // ---- services list
  var svcN = 0;
  function addSvc(s) {
    s = s || {}; var i = svcN++;
    var li = el("li", { class: "svc" }, [
      el("input", { "aria-label": t("s_name"), maxlength: "60", "data-k": "name", id: "sn" + i }),
      el("input", { "aria-label": t("s_price"), inputmode: "numeric", "data-k": "price", id: "sp" + i }),
      el("input", { "aria-label": t("s_min"), inputmode: "numeric", "data-k": "minutes", id: "sm" + i }),
      el("button", { type: "button", class: "x", "aria-label": t("remove"), text: "×" })
    ]);
    li.querySelector("[data-k=name]").value = s.name || ""; li.querySelector("[data-k=price]").value = s.price || ""; li.querySelector("[data-k=minutes]").value = s.minutes || "";
    li.querySelector(".x").addEventListener("click", function () { if ($("svcs").children.length > 1) li.remove(); else li.querySelectorAll("input").forEach(function (x) { x.value = ""; }); });
    $("svcs").appendChild(li);
  }
  function days() {
    var box = $("days"); box.textContent = "";
    t("days").forEach(function (d, i) {
      var b = el("button", { type: "button", class: "chip", "aria-pressed": (S.off || []).indexOf(i) >= 0 ? "true" : "false", "data-d": String(i), text: d });
      b.addEventListener("click", function () { var on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", on ? "true" : "false"); });
      box.appendChild(b);
    });
  }
  function read() {
    var f = { services: [] };
    ["business", "owner_name", "address", "owner_whatsapp", "owner_email", "open", "close", "chairs", "review_link"].forEach(function (k) { f[k] = $(k).value; });
    f.weekly_off = [].slice.call(document.querySelectorAll("#days [aria-pressed=true]")).map(function (b) { return +b.getAttribute("data-d"); });
    [].slice.call(document.querySelectorAll("#svcs .svc")).forEach(function (li) {
      var g = function (k) { return li.querySelector("[data-k=" + k + "]").value.trim(); };
      if (g("name") || g("price") || g("minutes")) f.services.push({ name: g("name"), price: g("price"), minutes: Number(g("minutes")) });
    });
    f.consent = $("consent").checked;
    return f;
  }
  function showErrors(errors) {
    S.errors = errors || [];
    document.querySelectorAll("[aria-invalid]").forEach(function (x) { x.removeAttribute("aria-invalid"); });
    document.querySelectorAll(".ferr").forEach(function (x) { if (x.id !== "e-form") x.textContent = ""; });
    var first = null;
    S.errors.forEach(function (e) {
      var box = $("e-" + e.field); if (box && !box.textContent) box.textContent = e[lang] || e.en;
      var input = e.row !== undefined ? document.querySelectorAll("#svcs .svc")[e.row] : $(e.field === "weekly_off" ? "days" : e.field);
      var target = input && (input.matches && input.matches(".svc") ? input.querySelector("input") : input);
      if (target && target.tagName !== "DIV") target.setAttribute("aria-invalid", "true");
      first = first || target;
    });
    $("e-form").textContent = S.errors.length ? t("fix") : "";
    if (first && first.focus) first.focus();
  }

  // ---- Turnstile (only when the server asks; loads Cloudflare's script then)
  var tsLoad = null;
  function loadTurnstile() {
    return tsLoad || (tsLoad = new Promise(function (ok, no) {
      var s = document.createElement("script"); s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"; s.async = true;
      s.onload = function () { window.turnstile ? ok(window.turnstile) : no(new Error("turnstile")); }; s.onerror = function () { tsLoad = null; no(new Error("turnstile")); };
      document.head.appendChild(s);
    }));
  }
  function post(body, auth) {
    var h = { "Content-Type": "application/json" }; if (auth) h.Authorization = "Bearer " + auth;
    return fetch(API, { method: "POST", headers: h, body: JSON.stringify(body) }).then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { d._status = r.status; return d; }); });
  }
  function submit(token) {
    var form = read(), v = R.validate(form);
    if (!v.ok) return showErrors(v.errors);
    showErrors([]);
    if (DEMO) return done();
    if (S.busy) return; S.busy = true; $("submit").disabled = true; $("submit").textContent = t("sending");
    post({ action: "submit", form: form, turnstile: token || "" }).then(function (d) {
      if (d._status === 201) return done();
      if (d._status === 403 && d.sitekey) {
        $("ts").hidden = false; $("e-form").textContent = t("human");
        return loadTurnstile().then(function (ts) {
          $("ts").textContent = "";
          ts.render($("ts"), { sitekey: d.sitekey, action: "onboard", size: "flexible", callback: function (tok) { $("ts").hidden = true; submit(tok); } });
        });
      }
      if (d.errors) return showErrors(d.errors);
      $("e-form").textContent = d.error || t("net");
    }).catch(function () { $("e-form").textContent = t("net"); }).then(function () { S.busy = false; $("submit").disabled = false; $("submit").textContent = t("submit"); });
  }
  function done() { clearDraft(); $("form").hidden = true; $("sent").hidden = false; $("sent").focus(); }

  // ---- autosave (audit 17 Dec 2026, UX pattern 6): a half-filled form survives a phone sleep or reload. Kept in
  // sessionStorage on this phone only (gone when the tab closes), cleared once Kalpa has the form. Consent is never kept.
  var DRAFT = "kalpa.onboard.draft", saveT = null;
  function saveDraft() {
    clearTimeout(saveT);
    saveT = setTimeout(function () {
      var f = read(); delete f.consent;
      try { sessionStorage.setItem(DRAFT, JSON.stringify(f)); $("saved").textContent = t("saved"); } catch (e) {}
    }, 300);
  }
  function loadDraft() { try { var d = JSON.parse(sessionStorage.getItem(DRAFT) || "null"); return d && typeof d === "object" ? d : null; } catch (e) { return null; } }
  function clearDraft() { clearTimeout(saveT); try { sessionStorage.removeItem(DRAFT); } catch (e) {} }

  // ---- owner mode
  function renderOwner() {
    var d = S.status; if (!d) return;
    $("form").hidden = true; $("sent").hidden = true; $("owner").hidden = false;
    $("owner-h").textContent = d.business || "";
    var list = $("tests"); list.textContent = "";
    var tst = d.tests, live = d.status === "live";
    if (tst) tst.results.forEach(function (r) {
      list.appendChild(el("li", { class: r.pass ? "pass" : "fail" }, [el("b", { text: r.pass ? "✓" : "✗" }), el("span", { text: r.en }, r.why ? [el("small", { text: r.why })] : [])]));
    });
    var ready = !!(tst && tst.current && tst.passed === tst.total && tst.total >= 10);
    $("o-note").textContent = live ? t("isLive") : !tst ? t("notyet") : !tst.current ? t("stale") : tst.passed + "/" + tst.total + " " + t("passed") + (ready ? "" : ". " + t("needAll"));
    $("live").hidden = live; $("live").disabled = !ready || S.busy; $("o-done").hidden = !live;
    $("live").textContent = S.armed ? t("again") : t("golive");
  }
  function goLive() {
    if (!S.armed) { S.armed = true; renderOwner(); setTimeout(function () { S.armed = false; renderOwner(); }, 4000); return; }
    S.armed = false;
    if (DEMO_OWNER) { S.status.status = "live"; return renderOwner(); }
    S.busy = true; renderOwner();
    post({ action: "go_live", client_id: S.client }, S.token).then(function (d) {
      if (d._status === 200) S.status = d; else toast(d.error || t("net"));
    }).catch(function () { toast(t("net")); }).then(function () { S.busy = false; renderOwner(); });
  }
  function demoStatus() {
    var long = "శ్రీ లక్ష్మి 💇 Beauty Parlour & Bridal Studio, KPHB Colony Phase 3 (Ladies Only)";
    var names = ["Hi gets a welcome with the salon's name", "Price list shows every service and price", "Timings show hours and address", "Booking by numbers ends in a booking",
      "Booking by typing the service name works", "Every offered time is inside opening hours", "A weekly-off day is refused", "Telugu message gets a Telugu reply", "Hindi message gets a Hindi reply", "Hostile text books nothing and is not echoed"];
    return { client_id: "demo", business: long, status: "tested", tests: { passed: 10, total: 10, current: true, results: names.map(function (n) { return { en: n, pass: true, why: "" }; }) } };
  }

  // ---- language + start
  function paint() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-t]").forEach(function (n) { n.textContent = t(n.getAttribute("data-t")); });
    $("lang").textContent = t("lang"); $("lang").setAttribute("lang", lang === "en" ? "te" : "en");
    document.querySelectorAll("#svcs .svc").forEach(function (li) {
      li.querySelector("[data-k=name]").setAttribute("aria-label", t("s_name")); li.querySelector("[data-k=price]").setAttribute("aria-label", t("s_price"));
      li.querySelector("[data-k=minutes]").setAttribute("aria-label", t("s_min")); li.querySelector(".x").setAttribute("aria-label", t("remove"));
    });
    if ($("days").children.length) S.off = [].slice.call(document.querySelectorAll("#days [aria-pressed=true]")).map(function (b) { return +b.getAttribute("data-d"); });
    days();
    if (S.errors.length) showErrors(S.errors);
    renderOwner();
  }
  $("lang").addEventListener("click", function () { lang = lang === "en" ? "te" : "en"; try { localStorage.setItem("kalpa.onboard.lang", lang); } catch (e) {} paint(); });
  $("add").addEventListener("click", function () { if ($("svcs").children.length < 60) { addSvc(); $("svcs").lastChild.querySelector("input").focus(); } });
  $("form").addEventListener("submit", function (e) { e.preventDefault(); submit(); });
  if (!DEMO) { $("form").addEventListener("input", saveDraft); $("form").addEventListener("click", function (e) { if (e.target.closest("button")) saveDraft(); }); }
  $("live").addEventListener("click", goLive);

  var hash = new URLSearchParams(location.hash.slice(1)), at = hash.get("access_token");
  if (at && /^[\w-]+\.[\w-]+\.[\w-]+$/.test(at)) { try { sessionStorage.setItem("kalpa.onboard.at", at); } catch (e) {} history.replaceState(null, "", location.pathname + location.search); }
  try { S.token = sessionStorage.getItem("kalpa.onboard.at") || ""; } catch (e) {}
  if (DEMO_OWNER) { S.status = demoStatus(); }
  else if (S.token && /^[0-9a-f-]{36}$/i.test(S.client)) {
    post({ action: "status", client_id: S.client }, S.token).then(function (d) { if (d._status === 200) { S.status = d; renderOwner(); } else toast(t("signin")); }).catch(function () { toast(t("net")); });
  }
  if (DEMO) {
    var demo = { business: "Glow Studio Unisex Salon", owner_name: "Lakshmi", address: "Road No. 36, Jubilee Hills, Hyderabad", owner_whatsapp: "98490 12345", owner_email: "owner@example.com", open: "10:00", close: "21:00", chairs: "3" };
    Object.keys(demo).forEach(function (k) { $(k).value = demo[k]; });
    [{ name: "Haircut (men)", price: 250, minutes: 30 }, { name: "Threading", price: 50, minutes: 10 }, { name: "Bridal makeup", price: 15000, minutes: 180 }].forEach(addSvc);
    S.off = [2];
  } else {
    var draft = loadDraft();
    if (draft) {
      ["business", "owner_name", "address", "owner_whatsapp", "owner_email", "open", "close", "chairs", "review_link"].forEach(function (k) { if (typeof draft[k] === "string") $(k).value = draft[k].slice(0, 200); });
      (Array.isArray(draft.services) ? draft.services.slice(0, 60) : []).forEach(function (x) { addSvc({ name: String(x.name || ""), price: String(x.price || ""), minutes: x.minutes || "" }); });
      S.off = (Array.isArray(draft.weekly_off) ? draft.weekly_off : []).filter(function (d) { return d >= 0 && d <= 6; });
    }
    while ($("svcs").children.length < 3) addSvc();
  }
  paint();
})();
