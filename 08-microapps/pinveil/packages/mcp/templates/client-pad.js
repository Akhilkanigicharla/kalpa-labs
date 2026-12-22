// pinveil-pad.js: mounts the PinVeil pad (kept out of the HTML so a strict CSP can block inline scripts).
(function () {
  "use strict";
  var status = document.getElementById("pinveil-status");
  function post(url, body) {
    return fetch(url, { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json" }, body: JSON.stringify(body || {}) })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  }
  function refresh() { return post("/api/pinveil/session"); }
  refresh().then(function (s) {
    PinVeil.mount("#pinveil", {
      session: s.session, token: s.token, pairUrl: s.pairUrl, refresh: refresh,
      // onDone carries no result: ask your server, which calls /verify with the secret key
      onDone: function (d) {
        status.textContent = "Checking…";
        post("/api/pinveil/result", { session: d.session })
          .then(function (r) { status.textContent = r.ok ? "PIN accepted." : "PIN not accepted."; })
          .catch(function () { status.textContent = "Couldn't check the PIN. Please try again."; });
      },
    });
  }).catch(function () { status.textContent = "The PIN pad couldn't load. Please reload the page."; });
})();
