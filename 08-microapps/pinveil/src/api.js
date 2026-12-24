/* Every call the PinVeil site makes to the PinVeil API lives in this file, so wiring a new server or the JS SDK means
   changing one place. Contract: spec/API.md (browser, business, site and dashboard routes). The site only talks to its
   own origin (CSP connect-src 'self'), so it is served from the same host as /pinveil/api/v1 (see netlify.toml).
   - GET requests retry twice on a network error, 502, 503 or 504 (backoff 400 ms, 800 ms + jitter); a POST never
     retries on its own, so a tap or a key is never sent twice.
   - Every request times out after 10 s (8 s for a tap), and errors come back as PVApi.ApiError with a plain message.
   - PVApi.poller(): the dashboard's live lists. Each GET sends the last ETag (If-None-Match); a 304 means "nothing new",
     so a quiet project costs a tiny reply. A 429 is waited out for its retry_after_s. */
(function (g) {
  "use strict";
  var BASE = "/pinveil/api/v1";
  var PLAIN = {
    0: "Can't reach PinVeil right now. Check your connection and try again.",
    400: "Something in that request wasn't right.",
    401: "Please sign in again.",
    403: "That isn't allowed for this account.",
    404: "That wasn't found.",
    409: "That changed while you were looking. Try again.",
    410: "That code has expired.",
    413: "That was too long.",
    423: "This PIN is locked for now.",
    429: "Too many tries from here. Wait a minute and try again.",
    503: "PinVeil is resting right now. Nothing you did was lost."
  };

  function ApiError(status, code, message, body) {
    this.name = "ApiError"; this.status = status; this.code = code; this.message = message; this.body = body || null;
    var ra = body && body.error && typeof body.error === "object" ? body.error.retry_after_s : body && body.retry_after_s;
    this.retryAfter = typeof ra === "number" ? ra : null;
  }
  ApiError.prototype = Object.create(Error.prototype);

  function waitText(s) { return s < 90 ? s + " seconds" : s < 5400 ? Math.round(s / 60) + " minutes" : Math.round(s / 3600) + " hours"; }
  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function jitter() { var b = new Uint8Array(1); g.crypto.getRandomValues(b); return b[0]; }  // 0-255 ms from the secure random source

  // the API's error shape is {error:{code,message}}; the early v2 server sends {error:"text"}; both are read
  function toError(status, body) {
    var e = body && body.error, code = "http_" + status, msg = PLAIN[status] || "Something went wrong (" + status + ").";
    if (e && typeof e === "object") { code = e.code || code; msg = e.message || msg; }
    else if (typeof e === "string" && e) { msg = e; }
    if (status === 503 && !(e && e.code)) code = "unavailable";
    var wait = (e && typeof e === "object" && typeof e.retry_after_s === "number" && e.retry_after_s) || (body && typeof body.retry_after_s === "number" && body.retry_after_s) || 0;
    if (status === 429 && wait) msg = msg.replace(/\s*(Wait a minute\.?|Try again in an hour\.?)\s*$/, "") + " You can try again in " + waitText(wait) + ".";
    return new ApiError(status, code, msg, body);
  }

  function once(method, path, opts) {
    var ctl = typeof AbortController === "function" ? new AbortController() : null;
    var timer = ctl ? setTimeout(function () { ctl.abort(); }, opts.timeout || 10000) : null;
    var headers = { accept: "application/json" };
    if (opts.body !== undefined) headers["content-type"] = "application/json";
    if (method !== "GET") headers["x-pinveil-csrf"] = "1";      // dashboard routes refuse state changes without it
    if (opts.key) headers.authorization = "Bearer " + opts.key;  // the sandbox's one-hour demo key, or the admin token on admin/ (never a business's secret key)
    if (opts.etag) headers["if-none-match"] = opts.etag;
    return g.fetch(BASE + path, {
      method: method, headers: headers, credentials: "same-origin", cache: "no-store",
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined, signal: ctl ? ctl.signal : undefined
    }).then(function (res) {
      if (timer) clearTimeout(timer);
      if (res.status === 204) return null;
      if (opts.onTag && res.headers && res.headers.get) opts.onTag(res.headers.get("etag") || null);
      if (res.status === 304) return { notModified: true };
      return res.text().then(function (txt) {
        var body = null;
        try { body = txt ? JSON.parse(txt) : null; } catch (e) { body = null; }
        if (!res.ok) throw toError(res.status, body);
        return body;
      });
    }, function () {
      if (timer) clearTimeout(timer);
      throw new ApiError(0, "network", PLAIN[0]);
    });
  }

  function request(method, path, opts) {
    opts = opts || {};
    var tries = method === "GET" && opts.retry !== false ? 3 : 1;
    return (function go(n) {
      return once(method, path, opts).catch(function (err) {
        var again = n + 1 < tries && (err.status === 0 || err.status === 502 || err.status === 503 || err.status === 504);
        if (!again) throw err;
        return sleep(400 * Math.pow(2, n) + jitter()).then(function () { return go(n + 1); });
      });
    })(0);
  }
  var get = function (p, o) { return request("GET", p, o); };
  var post = function (p, b, o) { o = o || {}; o.body = b === undefined ? {} : b; return request("POST", p, o); };
  var q = function (o) {
    return Object.keys(o).filter(function (k) { return o[k] != null && o[k] !== ""; })
      .map(function (k) { return encodeURIComponent(k) + "=" + encodeURIComponent(o[k]); }).join("&");
  };
  var enc = encodeURIComponent;

  var api = {
    base: BASE,
    ApiError: ApiError,
    request: request,

    // status page: {ok, version, checks:{store, secret}}; answers 503 with the same body when a check fails
    health: function () { return request("GET", "/health", { timeout: 6000, retry: false }); },
    // the status page's hand-kept incident history: a static file next to the page (status/incidents.json), not the API
    incidents: function () {
      return g.fetch("incidents.json", { cache: "no-store", credentials: "same-origin" }).then(function (res) {
        if (!res.ok) throw new ApiError(res.status, "http_" + res.status, PLAIN[res.status] || "The incident history didn't load.");
        return res.json();
      }, function () { throw new ApiError(0, "network", PLAIN[0]); });
    },

    // the public sandbox on the landing page: a throwaway one-hour site with one user called "demo"
    demo: {
      enrol: function (pin) { return post("/demo/enrol", { pin: pin }); },
      session: function (key, mode) { return post("/sessions", { user: "demo", mode: mode }, { key: key }); },
      verify: function (key, session) { return post("/verify", { session: session }, { key: key }); }
    },

    // browser routes for one PIN entry (session token, never a secret key)
    pad: {
      step: function (s, t) { return get("/step?" + q({ s: s, t: t })); },
      imageUrl: function (s, t, i) { return BASE + "/pad?" + q({ s: s, t: t, i: i }); },
      tap: function (s, t, slot, i) { var b = { s: s, t: t, slot: slot }; if (typeof i === "number") b.i = i; return post("/tap", b, { timeout: 8000 }); },
      confirm: function (s, t, match) { return post("/confirm", { s: s, t: t, match: !!match }); },
      pair: function (s, p) { return post("/pair", { s: s, p: p }); },
      phone: function (s, qq) { return get("/phone?" + q({ s: s, q: qq })); }
    },

    // dashboard (HttpOnly cookie set by the passkey sign-in; spec/API.md "Dashboard routes"). Keys and webhooks are
    // per mode: "test" or "live". Secrets come back once, in the answer to the call that made them.
    dash: {
      me: function () { return get("/dash/me"); },
      plan: function () { return get("/dash/plan"); },
      registerOptions: function (name, recovery) { return post("/dash/register/options", recovery ? { recovery: recovery } : name ? { name: name } : {}); },
      registerVerify: function (response) { return post("/dash/register/verify", { response: response }); },
      loginOptions: function () { return post("/dash/login/options", {}); },
      loginVerify: function (response) { return post("/dash/login/verify", { response: response }); },
      logout: function () { return post("/dash/logout", {}); },
      deleteAccount: function (name) { return request("DELETE", "/dash/account", { body: { confirm: name } }); },
      projects: function () { return get("/dash/projects"); },
      createProject: function (name) { return post("/dash/projects", { name: name }); },
      renameProject: function (id, name) { return request("PATCH", "/dash/projects/" + enc(id), { body: { name: name } }); },
      createKeys: function (id, mode) { return post("/dash/projects/" + enc(id) + "/keys", { mode: mode }); },
      rollKey: function (id, mode) { return post("/dash/projects/" + enc(id) + "/keys/" + enc(mode) + "/roll", {}); },
      revokeKeys: function (id, mode) { return request("DELETE", "/dash/projects/" + enc(id) + "/keys/" + enc(mode)); },
      setOrigins: function (id, origins) { return request("PUT", "/dash/projects/" + enc(id) + "/origins", { body: { origins: origins } }); },
      setWebhook: function (id, mode, url) { return request("PUT", "/dash/projects/" + enc(id) + "/webhook", { body: { mode: mode, url: url } }); },
      rollWebhook: function (id, mode) { return post("/dash/projects/" + enc(id) + "/webhook/" + enc(mode) + "/roll", {}); },
      testWebhook: function (id, mode) { return post("/dash/projects/" + enc(id) + "/webhook/" + enc(mode) + "/test", {}); },
      usage: function (id) { return get("/dash/projects/" + enc(id) + "/usage"); },
      events: function (id, o) { o = o || {}; return get("/dash/projects/" + enc(id) + "/events?" + q({ mode: o.mode || "live", limit: o.limit || 25, starting_after: o.starting_after })); },
      eventsPath: function (id, mode) { return "/dash/projects/" + enc(id) + "/events?" + q({ mode: mode || "live", limit: 25 }); },
      deliveriesPath: function (id, mode) { return "/dash/projects/" + enc(id) + "/deliveries?" + q({ mode: mode || "live", limit: 25 }); },
      usagePath: function (id) { return "/dash/projects/" + enc(id) + "/usage"; },
      resend: function (id, evt, mode) { return post("/dash/projects/" + enc(id) + "/events/" + enc(evt) + "/resend", { mode: mode }); },
      // paid plans: the signed unlock the Kalpa app checkout left in this browser (POST /dash/billing/redeem)
      redeem: function (unlock) { return post("/dash/billing/redeem", { unlock: unlock }); }
    },

    // Owner admin (/admin/*, Kalpa admins only): every call carries the admin token the operator typed into admin/ for this
    // tab (sessionStorage, never sent anywhere else). The server checks it on every call.
    admin: {
      owners: function (k, qq) { return request("GET", "/admin/owners?" + q({ q: qq, limit: 100 }), { key: k, retry: false }); },
      owner: function (k, id) { return request("GET", "/admin/owners/" + enc(id), { key: k, retry: false }); },
      block: function (k, id, blocked, reason) { return post("/admin/owners/" + enc(id) + "/block", { blocked: !!blocked, reason: reason || "" }, { key: k }); },
      setPlan: function (k, id, plan, until) { return post("/admin/owners/" + enc(id) + "/plan", { plan: plan, until: until || null }, { key: k }); },
      recovery: function (k, id) { return post("/admin/owners/" + enc(id) + "/recovery", {}, { key: k }); },
      errors: function (k) { return request("GET", "/admin/errors?limit=50", { key: k, retry: false }); },
      log: function (k) { return request("GET", "/admin/log?limit=50", { key: k, retry: false }); },
      backup: function (k, after) { return request("GET", "/admin/backup?" + q({ after: after }), { key: k, retry: false, timeout: 30000 }); },
      switches: function (k) { return request("GET", "/admin/switches", { key: k, retry: false }); },
      setSwitches: function (k, v) { return request("PUT", "/admin/switches", { key: k, body: v }); }
    },

    // The visitor's region from the company site's GET /api/region ({region:"in"|"intl"}), or null. Same origin, no cookies.
    region: function () {
      if (!g.fetch) return Promise.resolve(null);
      return Promise.resolve().then(function () { return g.fetch("/api/region", { credentials: "omit", headers: { accept: "application/json" } }); })
        .then(function (r) { return r && r.ok ? r.json() : null; }).catch(function () { return null; });
    },
    // A live list: poller(path, every, onData) GETs `path` now and every `every` ms while the tab is visible, with the last
    // ETag; onData(body) runs only when the answer changed. onTrouble(err) gets failures (401 stops it). Returns
    // {stop, now, paused}. Pauses while the tab is hidden; a 429 waits its retry_after_s.
    poller: function (path, every, onData, onTrouble) {
      var tag = null, timer = null, stopped = false, busy = false;
      function next(ms) { clearTimeout(timer); if (!stopped) timer = setTimeout(tick, ms); }
      function tick() {
        if (stopped || busy) return;
        if (g.document && g.document.hidden) return next(every);
        busy = true;
        request("GET", path, { etag: tag, onTag: function (t) { if (t) tag = t; }, retry: false }).then(function (body) {
          busy = false;
          if (!(body && body.notModified)) onData(body);
          next(every);
        }, function (err) {
          busy = false;
          if (onTrouble) onTrouble(err);
          if (err.status === 401) return;
          next(err.status === 429 && err.retryAfter ? err.retryAfter * 1000 : Math.min(every * 3, 60000));
        });
      }
      var vis = function () { if (g.document && !g.document.hidden) { clearTimeout(timer); tick(); } };
      if (g.document) g.document.addEventListener("visibilitychange", vis);
      tick();
      return {
        now: function () { clearTimeout(timer); tick(); },
        stop: function () { stopped = true; clearTimeout(timer); if (g.document) g.document.removeEventListener("visibilitychange", vis); }
      };
    },

    // Put a PIN pad in an element. Uses the PinVeil JS SDK (sdk/pinveil.min.js, window.PinVeil.mount) when the page
    // loaded it; otherwise the site's own pad (src/pad.js). Same options either way:
    // {session, token, apiBase, mode, length, pairUrl, onDone, onError, onTap, onState}
    mount: function (el, opts) {
      opts = Object.assign({ apiBase: BASE }, opts);
      if (g.PinVeil && typeof g.PinVeil.mount === "function") return g.PinVeil.mount(el, opts);
      if (g.PVPad) return g.PVPad.mount(el, opts);
      throw new Error("No PIN pad on this page");
    }
  };
  g.PVApi = api;
})(window);
