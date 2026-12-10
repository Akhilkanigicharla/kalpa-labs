// A136: "Your team's work" card on the owner dashboard. Shows what the salon's agents did and the drafts waiting for
// the owner's OK. Only text nodes (no innerHTML): agent text is untrusted. Same dashboard key as the rest of the page.
(function () {
  "use strict";
  var API = "/.netlify/functions/activity";
  var OA = window.OwnerApp || { t: function (en) { return en; }, onLang: function () {} };
  var T = function (en, te) { return OA.t(en, te); };
  var $ = function (id) { return document.getElementById(id); };
  var AGENT = { social: ["Social Team", "సోషల్ టీమ్"], growth: ["Growth agent", "గ్రోత్ ఏజెంట్"], reviews: ["Reviews agent", "రివ్యూల ఏజెంట్"], ads: ["Ads agent", "యాడ్స్ ఏజెంట్"] };
  var STATUS = { info: ["came", "Done", "చేసింది"], pending: ["hot", "Needs your OK", "మీ OK కావాలి"], approved: ["sure", "OK'd · posting soon", "OK అయ్యింది"],
    rejected: ["cancelled", "You said no", "వద్దన్నారు"], posted: ["sure", "Posted", "పోస్ట్ అయింది"], failed: ["noshow", "Couldn't post", "పోస్ట్ కాలేదు"] };
  var S = { key: "", demo: false, items: [], more: false, pending: 0, busy: false };

  function el(tag, attrs, kids) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { if (k === "text") n.textContent = attrs[k]; else n.setAttribute(k, attrs[k]); });
    (kids || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }
  function ago(iso) { var s = (Date.now() - Date.parse(iso)) / 1000; if (!(s >= 0)) return ""; if (s < 3600) return T(Math.max(1, Math.round(s / 60)) + " min ago", Math.max(1, Math.round(s / 60)) + " ని. క్రితం"); if (s < 86400) return T(Math.round(s / 3600) + " h ago", Math.round(s / 3600) + " గం. క్రితం"); return T(Math.round(s / 86400) + " d ago", Math.round(s / 86400) + " రో. క్రితం"); }
  function toast(m) { var t = $("toast"); if (!t) return; t.textContent = m; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(function () { t.hidden = true; }, 3600); }
  function demoItems() {
    var now = Date.now(), iso = function (min) { return new Date(now - min * 60000).toISOString(); };
    return [
      { id: 3, agent: "social", kind: "ask", ref: "social:demo:W2-reel", title: "Post Fri 7:30 PM · reel", body: "Bridal trial this Sunday 💄 Book your slot on WhatsApp. #JubileeHills", status: "pending", created_at: iso(12) },
      { id: 2, agent: "growth", kind: "did", title: "Sent 4 follow-ups to last week's enquiries", body: "Only to people who messaged us first. 1 booked.", status: "info", created_at: iso(95) },
      { id: 1, agent: "social", kind: "ask", ref: "social:demo:W1-carousel", title: "Post Mon 7:30 PM · carousel", body: "3 hair spa offers for the wedding season.", status: "posted", result: "posted 1789", created_at: iso(60 * 30) }];
  }

  function api(method, body, query) {
    return fetch(API + (query || ""), { method: method, headers: Object.assign({ Authorization: "Bearer " + S.key }, body ? { "Content-Type": "application/json" } : {}), body: body ? JSON.stringify(body) : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { return { status: r.status, data: d }; }); });
  }
  function load(older) {
    if (S.demo) { S.items = demoItems(); S.pending = 1; S.more = false; return Promise.resolve(render()); }
    var last = S.items[S.items.length - 1];
    return api("GET", null, older && last ? "?before=" + encodeURIComponent(last.created_at) : "").then(function (r) {
      if (r.status !== 200) return;
      S.items = older ? S.items.concat(r.data.items || []) : (r.data.items || []); S.more = !!r.data.more; S.pending = r.data.pending || 0; render();
    }, function () { toast(T("You're offline: team updates will load later.", "ఇంటర్నెట్ లేదు: టీమ్ అప్‌డేట్స్ తర్వాత వస్తాయి.")); });
  }
  function decide(it, ok, li) {
    if (S.busy) return; S.busy = true;
    li.querySelectorAll("button").forEach(function (b) { b.disabled = true; });
    var finish = function (item) { S.busy = false; if (item) { Object.assign(it, item); if (it.status !== "pending") S.pending = Math.max(0, S.pending - 1); } render(); };
    if (S.demo) { toast(T("Demo: nothing is posted.", "డెమో: ఏదీ పోస్ట్ కాదు.")); return finish({ status: ok ? "approved" : "rejected", decided_at: new Date().toISOString() }); }
    api("POST", { action: "decide", id: it.id, ok: ok }).then(function (r) {
      if (r.status === 200) { toast(ok ? T("OK sent. It will be posted at its time.", "OK పంపాం. టైమ్‌కి పోస్ట్ అవుతుంది.") : T("Done. It won't be posted.", "సరే. ఇది పోస్ట్ కాదు.")); return finish(r.data.item); }
      S.busy = false; if (r.status === 409) { toast(T("Already decided.", "ఇప్పటికే నిర్ణయించారు.")); return load(); }
      toast(T("Couldn't save. Try again.", "సేవ్ కాలేదు. మళ్ళీ ప్రయత్నించండి.")); render();
    }, function () { S.busy = false; toast(T("You're offline. Tap again when you're back online.", "ఇంటర్నెట్ లేదు. మళ్ళీ ఆన్‌లైన్ అయ్యాక నొక్కండి.")); render(); });
  }

  function render() {
    var card = $("activity"), list = $("acts"); if (!card || !list) return;
    card.hidden = false; list.textContent = "";
    var pend = $("act-pending"); pend.hidden = !S.pending; pend.textContent = S.pending + " " + T("need your OK", "మీ OK కోసం");
    if (!S.items.length) list.appendChild(el("li", { class: "muted small", text: T("Nothing yet. When your agents do something, it shows here.", "ఇంకా ఏమీ లేదు. మీ ఏజెంట్లు ఏదైనా చేస్తే ఇక్కడ కనిపిస్తుంది.") }));
    S.items.forEach(function (it) {
      var who = AGENT[it.agent] ? T(AGENT[it.agent][0], AGENT[it.agent][1]) : it.agent, st = STATUS[it.status] || STATUS.info;
      var li = el("li", { class: "act" + (it.status === "pending" ? " ask" : ""), "data-id": String(it.id) }, [
        el("div", { class: "act-top" }, [el("span", { class: "act-who", text: who }), el("span", { class: "pill " + st[0], text: T(st[1], st[2]) })]),
        el("p", { class: "act-title", text: it.title }),
        it.body ? el("p", { class: "act-body", text: it.body }) : null,
        el("small", { class: "muted", text: ago(it.created_at) + (it.status === "failed" && it.result ? " · " + it.result : "") })]);
      if (it.status === "pending") {
        var yes = el("button", { class: "btn", type: "button", "data-act": "ok", text: T("OK, post it", "OK, పోస్ట్ చేయండి") });
        var no = el("button", { class: "btn ghost", type: "button", "data-act": "no", text: T("No", "వద్దు") });
        yes.addEventListener("click", function () { decide(it, true, li); });
        no.addEventListener("click", function () { decide(it, false, li); });
        li.appendChild(el("div", { class: "row act-btns" }, [yes, no]));
      }
      list.appendChild(li);
    });
    $("act-more").hidden = !S.more;
  }

  window.Activity = {
    start: function (key, demo) {
      var first = !S.started; S.key = key || ""; S.demo = !!demo; S.started = true;
      if (first) { $("act-more").addEventListener("click", function () { load(true); }); OA.onLang(render); }
      return load();
    },
  };
})();
