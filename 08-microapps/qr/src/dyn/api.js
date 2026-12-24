/* Kalpa QR Pro dashboard: talks to the Worker. Every call has a time limit; reads are retried twice on a lost
   connection or a server hiccup (with growing waits), writes never retried by themselves so nothing is made twice. */
(function (root) {
  "use strict";
  var C = typeof module === "object" && module.exports ? require("./config.js") : root.KQConfig;

  function ApiError(status, code, message) { this.status = status; this.code = code; this.message = message || code; }
  ApiError.prototype = Object.create(Error.prototype);

  var sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

  function once(method, path, opt, fetchImpl) {
    var ctl = new AbortController();
    var timer = setTimeout(function () { ctl.abort(); }, C.TIMEOUT);
    var headers = {};
    if (opt.key) headers.Authorization = "Bearer " + opt.key;
    if (opt.body !== undefined) headers["Content-Type"] = "application/json";
    return fetchImpl(C.API + path, {
      method: method, headers: headers, body: opt.body !== undefined ? JSON.stringify(opt.body) : undefined,
      signal: ctl.signal, credentials: "omit", cache: "no-store", referrerPolicy: "no-referrer", mode: "cors"
    }).then(function (res) {
      clearTimeout(timer);
      if (res.ok) return opt.raw ? res.blob() : res.json();
      return res.json().catch(function () { return {}; }).then(function (j) {
        throw new ApiError(res.status, j.error || (res.status >= 500 ? "server" : "http_" + res.status), j.message);
      });
    }, function () {
      clearTimeout(timer);
      throw new ApiError(0, "offline", "");
    });
  }

  // call("GET", "/api/codes", {key}) -> Promise of the JSON answer (or a Blob with raw:true). Throws ApiError.
  function call(method, path, opt, fetchImpl) {
    opt = opt || {};
    fetchImpl = fetchImpl || (typeof fetch === "function" ? fetch.bind(root) : null);
    var tries = method === "GET" ? 3 : 1;
    function go(i) {
      return once(method, path, opt, fetchImpl).catch(function (e) {
        var again = e instanceof ApiError && (e.status === 0 || e.status >= 500) && i + 1 < tries;
        if (!again) throw e;
        return sleep(400 * Math.pow(2, i)).then(function () { return go(i + 1); });
      });
    }
    return go(0);
  }

  // The words to show for an error: our own translation when we have one, else the server's plain English message.
  function says(e, t) {
    if (!(e instanceof ApiError)) return t.e.server;
    if (t.e[e.code]) return t.e[e.code];
    if (e.status >= 500) return t.e.server;
    return e.message && e.message !== e.code ? e.message : t.e.server;
  }

  var api = { call: call, says: says, ApiError: ApiError };
  if (typeof module === "object" && module.exports) module.exports = api; else root.KQApi = api;
})(this);
