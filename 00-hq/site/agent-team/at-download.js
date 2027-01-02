/* Agent Team Template download page (24 Dec 2026). Reads the signed purchase record the app checkout saved in this browser
   (kalpa-unlock:agentteam or kalpa-unlock:agentteam-setup), asks /agent-team/api/link for a 10-minute signed link, then
   starts the download. Talks only to this site. No library, no tracking.
   In a browser that will not save, the restore box hands the same record over and the page opens for this view. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  function unlock(name) { try { var v = JSON.parse(localStorage.getItem("kalpa-unlock:" + name) || "null"); return v && v.sig ? v : null; } catch (e) { return null; } }
  var u = unlock("agentteam-setup") || unlock("agentteam");
  if (u) { openPage(); return; }
  // The restore box found the purchase in a browser that will not save it: open it for this page view (restore-box.js).
  document.addEventListener("kalpa:restored", function (e) {
    var d = e.detail;
    if (u || !d || !d.sig || (d.item !== "agentteam" && d.item !== "agentteam-setup")) return;
    u = d; openPage(); e.preventDefault();
  });
  // Show the download, the steps and, for the setup offer, the call card. Uses the purchase record in u.
  function openPage() {
  $("none").hidden = true; $("have").hidden = false; $("steps").hidden = false;
  if (u.item === "agentteam-setup") {
    $("call").hidden = false;
    var pid = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/.test(String(u.pid)) ? u.pid : "";
    if (pid) $("call-mail").href = "mailto:hustlerlobo29@gmail.com?subject=" + encodeURIComponent("Agent Team Template setup call · " + pid);
  }
  var get = $("get"), msg = $("msg"), label = get.textContent, timer = 0;
  function say(text, cls) { msg.textContent = text; msg.className = "small " + (cls || ""); }
  function countdown(until) {
    clearInterval(timer);
    timer = setInterval(function () {
      var s = Math.max(0, Math.round((until - Date.now()) / 1000));
      $("left").textContent = s ? Math.floor(s / 60) + " min " + (s % 60) + " s" : "no longer";
      if (!s) { clearInterval(timer); $("linkbox").hidden = true; say("The link ended. Press the button for a new one."); }
    }, 1000);
  }
  get.addEventListener("click", function () {
    if (get.disabled) return;
    get.disabled = true; get.textContent = "Preparing your download…"; say("");
    fetch("/agent-team/api/link", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock: u }),
      signal: AbortSignal.timeout ? AbortSignal.timeout(30000) : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok || !/^\/agent-team\/api\/file\?t=[0-9a-f.]+$/.test(String(j.url))) throw new Error(j.error || "The download did not start. Please try again."); return j; }); })
      .then(function (j) {
        var full = location.origin + j.url;
        $("link").value = full; $("linkbox").hidden = false; countdown(Date.parse(j.expires));
        var a = document.createElement("a"); a.href = j.url; a.rel = "noopener"; document.body.appendChild(a); a.click(); a.remove();
        say("Your download has started. Next: the setup steps below.", "okmsg");
      })
      .catch(function (e) { say(e && e.message && e.name !== "TimeoutError" ? e.message : "The connection dropped. Please try again.", "err"); })
      .then(function () { get.disabled = false; get.textContent = label; });
  });
  $("copy").addEventListener("click", function () {
    var v = $("link").value;
    (navigator.clipboard ? navigator.clipboard.writeText(v) : Promise.reject()).then(function () { say("Link copied. Open it on your other device within the time shown.", "okmsg"); },
      function () { $("link").select(); say("Select the link and copy it.", ""); });
  });
  }
})();
