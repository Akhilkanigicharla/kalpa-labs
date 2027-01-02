/* Kalpa Map Story pages: download (paid skill zips: Map Story, Chart Story) and order (brief -> pay -> claim -> status). No library, no tracking.
   Talks only to this site's /map-story/api/* and reads the signed purchase record the app checkout saved in this browser.
   In a browser that will not save, the restore box (restore-box.js) hands the same record over and the page goes on with it. */
(function () {
  "use strict";
  var page = document.body.getAttribute("data-page");
  var $ = function (id) { return document.getElementById(id); };
  function unlock(name) { try { var v = JSON.parse(localStorage.getItem("kalpa-unlock:" + name) || "null"); return v && v.sig ? v : null; } catch (e) { return null; } }
  function store(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function post(url, body) {
    return fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
      signal: AbortSignal.timeout ? AbortSignal.timeout(30000) : undefined });
  }
  function say(el, text, cls) { el.textContent = text; if (cls !== undefined) el.className = cls; }
  function busy(btn, on, label) { btn.disabled = on; if (label) btn.textContent = label; }

  if (page === "download") {
    // Map Story: "mapstory" or the two-skill pack "storypack"; Chart Story: "chartstory" or "storypack" (22 Dec 2026).
    // here: found by the restore box in a browser that will not save it, so it lives only while this page is open.
    var SKILLS = ["storypack", "mapstory", "chartstory", "mapstory-pro"], here = {}, wired = {};
    // The purchase record for one name: handed over on this page, or saved in this browser. Out: the record or null.
    var has = function (name) { return here[name] || unlock(name); };
    // Show the download card of each skill that is paid for and wire its button once. Out: true when at least one is open.
    var openAll = function () {
    var pack = has("storypack"), found = false;
    [["map", has("mapstory") || pack || has("mapstory-pro"), "map-story.zip"], ["chart", has("chartstory") || pack, "chart-story.zip"]].forEach(function (k) {
      var skill = k[0], u = k[1], fallback = k[2];
      if (!u) return;
      found = true;
      if (wired[skill]) return;
      wired[skill] = true;
      $("have-" + skill).hidden = false;
      var dl = $("dl-" + skill), msg = $("dlmsg-" + skill), label = dl.textContent;
      dl.addEventListener("click", function () {
        if (dl.disabled) return;
        busy(dl, true, "Preparing your download…"); say(msg, "", "small");
        post("/map-story/api/file", { unlock: u, skill: skill }).then(function (r) {
          if (!r.ok) return r.json().catch(function () { return {}; }).then(function (j) { throw new Error(j.error || "The download did not start. Please try again."); });
          var name = (/filename="([^"]+)"/.exec(r.headers.get("content-disposition") || "") || [])[1] || fallback;
          return r.blob().then(function (b) {
            var a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = name;
            document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
            say(msg, "Downloaded " + name + ". Next: add it to Claude with the steps below.", "small okmsg");
          });
        }).catch(function (e) { say(msg, e && e.message && e.name !== "TimeoutError" ? e.message : "The connection dropped. Please try again.", "small err"); })
          .then(function () { busy(dl, false, label); });
      });
    });
    if (found) { $("none").hidden = true; $("steps").hidden = false; }
    return found;
    };
    openAll();
    document.addEventListener("kalpa:restored", function (e) {
      var d = e.detail;
      if (!d || !d.sig || SKILLS.indexOf(d.item) < 0) return;
      here[d.item] = d; if (openAll()) e.preventDefault();
    });
    return;
  }

  if (page !== "order") return;
  var q = new URLSearchParams(location.search), P = q.get("p"), K = q.get("k");
  var show = function (id) { ["brief", "claiming", "status"].forEach(function (s) { $(s).hidden = s !== id; }); };

  if (P && K) { show("status"); store("ms-status", location.pathname + location.search); poll(); return; }

  var vu = unlock("mapstory-video"), bid = read("ms-brief-id"), formReady = false, unsaved = false;
  // The restore box found the payment in a browser that will not save it: go on with it in this page view, and never show Pay again.
  document.addEventListener("kalpa:restored", function (e) {
    var d = e.detail;
    if (vu || !d || !d.sig || d.item !== "mapstory-video") return;
    vu = d; unsaved = true; e.preventDefault(); start();
  });
  start();
  // "Already paid?" above the form is one closed line, and opens by itself for a buyer who comes from this video's payment page.
  if (String(document.referrer || "").indexOf(location.origin + "/apps/pay/mapstory-video") === 0) {
    var fold = $("paidFold"); fold.open = true;
    fold.getBoundingClientRect();   // lays the page out, which starts its fonts: a font that comes in late moves the text by a line
    Promise.resolve(document.fonts && document.fonts.ready).then(function () { fold.scrollIntoView({ block: "nearest" }); });   // moves only when the box does not fit on the screen
  }

  // Where this buyer stands: not paid (the brief form), paid with a brief waiting (claim it), or paid with no brief here.
  function start() {
    if (!vu) openForm();
    else if (bid) claim(bid);
    else {   // paid, but no brief in this browser: maybe already claimed on this payment
      show("claiming");
      ask("/map-story/api/link", {}).then(function (j) {
        if (j.status) { toOrder(j.status); return; }
        if (j._s === 402) { spent(); openForm(j.error, "err"); return; }
        if (!j.ok) { stuck(j.error || "Please try again in a minute."); return; }
        openForm((unsaved ? "We have your payment." : "Your payment is saved.") + " Fill your brief and we'll start right away.", "okmsg");
      }).catch(dropped);
    }
  }

  function ask(url, body) { body.unlock = vu; return post(url, body).then(function (r) { return r.json().then(function (j) { j._s = r.status; return j; }); }); }
  // A try that failed, with its reason in text. A saved payment survives a reload. An unsaved one would be lost by it,
  // so the brief comes back with its button and the payment stays in this page.
  function stuck(text) { if (unsaved && vu) openForm(text + " Press Send my brief to try again.", "err"); else say($("cmsg"), text); }
  function dropped() { stuck(unsaved ? "The connection dropped. Your payment is safe." : "The connection dropped. Reload this page to try again; your payment is safe."); }
  // One payment makes one video. Once it has its order (or its money went back) this browser forgets it, so a second video can be bought here.
  function spent() { store("kalpa-unlock:mapstory-video", null); vu = null; }
  function toOrder(link) { spent(); store("ms-status", link); location.replace(link); }

  function claim(id) {
    show("claiming"); say($("cmsg"), "");
    ask("/map-story/api/claim", { brief: id }).then(function (j) {
      if (j.ok && j.status) { store("ms-brief-id", null); store("ms-draft", null); toOrder(j.status); return; }
      if (j._s === 404) { store("ms-brief-id", null); openForm(j.error, "err"); return; }
      if (j._s === 402 || j._s === 409) { if (j.status) store("ms-status", j.status); spent(); openForm(j.error, "err"); return; }
      stuck(j.error || "Please try again in a minute.");
    }).catch(dropped);
  }

  function openForm(text, cls) {
    show("brief"); if (!formReady) form();
    var last = read("ms-status"), waiting = !!read("ms-brief-id") && !vu;
    $("last").hidden = !last; if (last) $("lastlink").href = last;
    $("bf").hidden = waiting; $("pay").hidden = !waiting;
    $("paidFold").hidden = !!vu;   // the payment is in hand: nothing to bring back
    if ($("lead")) $("lead").textContent = vu ? "Tell us what the video is about." : "Step 1 of 2: tell us what the video is about. Step 2: pay. Your brief stays saved in this browser while you pay.";
    if (vu) $("save").textContent = "Send my brief";
    say($(waiting ? "pmsg" : "bmsg"), text || "", cls || "");
  }

  function form() {
    var f = $("bf"), shown = Date.now(), fields = ["topic", "facts", "places", "lang", "aspect", "style"];
    formReady = true;
    try { var d = JSON.parse(read("ms-draft") || "{}"); fields.forEach(function (k) { if (d[k]) $(k).value = d[k]; }); } catch (e) {}
    var count = function () { say($("fc"), $("facts").value.length + " / 1200"); };
    count();
    f.addEventListener("input", function () {   // autosave the draft in this browser only
      var d = {}; fields.forEach(function (k) { d[k] = $(k).value; }); store("ms-draft", JSON.stringify(d)); count();
    });
    $("edit").addEventListener("click", function () { store("ms-brief-id", null); $("pay").hidden = true; f.hidden = false; $("topic").focus(); });
    f.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var btn = $("save"), m = $("bmsg");
      if (btn.disabled) return;
      if ($("topic").value.trim().length < 5) { say(m, "Please say what the video is about (at least a few words).", "err"); $("topic").focus(); return; }
      if (!$("agree").checked) { say(m, "Please tick the box about private details.", "err"); $("agree").focus(); return; }
      var trap = $("leave-empty"), body = { website: trap.value, elapsed: Date.now() - shown, agree: "yes" };
      fields.forEach(function (k) { body[k] = $(k).value; });
      trap.value = "";   // if an autofill tool filled the hidden bot trap, the next try goes through
      busy(btn, true); say(m, "Saving…", "");
      post("/map-story/api/brief", body).then(function (r) { return r.json(); }).then(function (j) {
        if (!j.ok) { say(m, j.error || "Please try again.", "err"); return; }
        store("ms-brief-id", j.id); say(m, "", "");
        if (vu) { claim(j.id); return; }
        f.hidden = true; $("pay").hidden = false; $("pay").scrollIntoView({ block: "start" });
      }).catch(function () { say(m, "The connection dropped. Your brief is still here; please try again.", "err"); })
        .then(function () { busy(btn, false); });
    });
  }

  function poll() {
    var url = "/map-story/api/status?p=" + encodeURIComponent(P) + "&k=" + encodeURIComponent(K), timer = null;
    var cf = $("cf"), sent = false;
    cf.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var m = $("chmsg"), t = $("change").value.trim(), btn = cf.querySelector("button");
      if (t.length < 5) { say(m, "Please say what to change.", "err"); return; }
      if (btn.disabled) return;
      busy(btn, true);
      post("/map-story/api/revise", { p: P, k: K, change: t }).then(function (r) { return r.json(); }).then(function (j) {
        if (j.ok) { sent = true; cf.hidden = true; tick(); } else say(m, j.error || "Please try again.", "err");
      }).catch(function () { say(m, "The connection dropped. Please try again.", "err"); }).then(function () { busy(btn, false); });
    });
    function ended(state) { return ["ready", "needs_help", "refunded", "expired"].indexOf(state) >= 0; }
    function tick() {
      fetch(url, { cache: "no-store" }).then(function (r) { if (r.status === 503 || r.status === 429) throw new Error("busy"); return r.json(); }).then(function (j) {
        if (j.error) { say($("words"), j.error, "err"); return; }
        var w = $("words"); w.className = j.state === "ready" ? "okmsg" : j.state === "needs_help" || j.late ? "err" : "";
        w.textContent = j.words;
        if (!ended(j.state)) { var s = document.createElement("span"); s.className = "skel"; s.setAttribute("aria-hidden", "true"); w.prepend(s, " "); }
        say($("topicline"), j.topic ? "Topic: " + j.topic + " · " + j.aspect : "");
        $("getrow").hidden = !j.video;
        if (j.video) $("get").href = "/map-story/api/video?p=" + encodeURIComponent(P) + "&k=" + encodeURIComponent(K);
        say($("exp"), j.video && j.expires_at ? "Download it before " + new Date(j.expires_at).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) + "; we delete it after that for your privacy." : "");
        var ol = $("script"); ol.replaceChildren();
        (j.script || []).forEach(function (line) { var li = document.createElement("li"); li.textContent = line; ol.appendChild(li); });
        $("scriptbox").hidden = !(j.script && j.script.length);
        say($("sources"), j.sources && j.sources.length ? "Facts from: " + j.sources.join("; ") : "");
        cf.hidden = !(j.changes_left > 0) || sent;
        var done = ended(j.state);
        clearTimeout(timer); if (!done) timer = setTimeout(tick, 20000);
      }).catch(function () { say($("words"), "Can't reach the server. Retrying…", ""); clearTimeout(timer); timer = setTimeout(tick, 30000); });
    }
    tick();
  }
})();
