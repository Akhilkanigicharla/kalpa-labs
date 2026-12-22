"use strict";
// @kalpalabs/pinveil-node: server library for the PinVeil API v1 (spec/API.md, "Business server routes" and
// "Webhooks"). Zero runtime dependencies: Node's own fetch and crypto. The secret key stays on your server.
const crypto = require("node:crypto");

const VERSION = "0.2.0";
const DEFAULT_API_BASE = "https://kalpalabs.dpdns.org/pinveil/api/v1";
const USER = /^[A-Za-z0-9._@-]{1,64}$/;
const MODES = ["shuffle", "shift", "veil"];

class PinVeilError extends Error {
  constructor(message, { code = "error", status = 0, retryAfterS, requestId } = {}) {
    super(message);
    this.name = this.constructor.name;
    this.code = code;
    this.status = status;
    if (retryAfterS != null) this.retryAfterS = retryAfterS;
    if (requestId) this.requestId = requestId;
  }
}
class InvalidRequestError extends PinVeilError {}      // 400, 409, 413, 422 and bad arguments
class AuthenticationError extends PinVeilError {}      // 401, 403
class NotFoundError extends PinVeilError {}            // 404
class LockedError extends PinVeilError {}              // 423 (see retryAfterS)
class RateLimitError extends PinVeilError {}           // 429
class PlanLimitError extends PinVeilError {}           // 402
class ApiError extends PinVeilError {}                 // 5xx and anything unexpected
class ConnectionError extends PinVeilError {}          // network failure or timeout
class SignatureVerificationError extends PinVeilError {}

function errorFor(status, body, headers) {
  const e = (body && body.error) || {};
  const opts = { code: e.code || "http_" + status, status, retryAfterS: e.retry_after_s, requestId: headers && headers.get && headers.get("x-request-id") };
  const msg = e.message || "PinVeil answered " + status + ".";
  if (status === 401 || status === 403) return new AuthenticationError(msg, opts);
  if (status === 402) return new PlanLimitError(msg, opts);
  if (status === 404) return new NotFoundError(msg, opts);
  if (status === 423) return new LockedError(msg, opts);
  if (status === 429) return new RateLimitError(msg, opts);
  if (status >= 400 && status < 500) return new InvalidRequestError(msg, opts);
  return new ApiError(msg, opts);
}

const bad = (message, code = "invalid_argument") => new InvalidRequestError(message, { code });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function checkUser(user) {
  if (typeof user !== "string" || !USER.test(user)) throw bad("user must be 1-64 characters of A-Z a-z 0-9 . _ @ -", "bad_user");
  return user;
}

class PinVeil {
  /**
   * @param {string} secretKey pv_secret_test_… or pv_secret_live_…, from your server's environment
   * @param {{apiBase?: string, timeoutMs?: number, maxRetries?: number, fetch?: typeof fetch}} [options]
   */
  constructor(secretKey, options = {}) {
    if (typeof secretKey !== "string" || !/^pv_secret_(test|live)_[A-Za-z0-9_-]{8,}$/.test(secretKey)) {
      throw bad(/^pv_pub_/.test(String(secretKey)) ? "That is a publishable key. Use the secret key (pv_secret_…) on your server." : "Pass your secret key (pv_secret_test_… or pv_secret_live_…).", "bad_key");
    }
    if (typeof window !== "undefined" && typeof window.document !== "undefined") {
      throw bad("@kalpalabs/pinveil-node runs on your server only. A secret key must never reach a browser.", "browser_not_allowed");
    }
    const base = String(options.apiBase || DEFAULT_API_BASE).replace(/\/+$/, "");
    let u;
    try { u = new URL(base); } catch { throw bad("apiBase must be a full URL.", "bad_api_base"); }
    const local = ["localhost", "127.0.0.1", "[::1]"].includes(u.hostname);
    if (u.protocol !== "https:" && !(local && u.protocol === "http:")) throw bad("apiBase must use https (http only for localhost).", "bad_api_base");
    // keep the key off enumerable properties so it doesn't show up in logs or JSON.stringify
    Object.defineProperty(this, "_key", { value: secretKey, enumerable: false });
    this.apiBase = base;
    this.livemode = secretKey.startsWith("pv_secret_live_");
    this.timeoutMs = options.timeoutMs || 10000;
    this.maxRetries = options.maxRetries == null ? 2 : options.maxRetries;
    this._fetch = options.fetch || globalThis.fetch;
    if (typeof this._fetch !== "function") throw bad("No fetch available: use Node 18.17 or newer, or pass options.fetch.", "no_fetch");

    const self = this;
    this.accounts = {
      /** Set or replace a user's PIN (4-8 digits). Weak PINs are refused by the server with code weak_pin. */
      set(user, pin) {
        checkUser(user);
        if (typeof pin !== "string" || !/^[0-9]{4,8}$/.test(pin)) throw bad("pin must be a string of 4-8 digits.", "bad_pin");
        return self._request("POST", "/accounts", { user, pin }, { idempotent: true });
      },
      delete(user) { return self._request("DELETE", "/accounts/" + encodeURIComponent(checkUser(user)), null, { idempotent: true }); },
      unlock(user) { return self._request("POST", "/accounts/" + encodeURIComponent(checkUser(user)) + "/unlock", null, { idempotent: true }); },
    };
    this.sessions = {
      /** Start one PIN entry. Send `session`, `token` (and `pair_url` for veil) to the browser; nothing else. */
      create({ user, mode = "shuffle", metadata } = {}) {
        checkUser(user);
        if (!MODES.includes(mode)) throw bad("mode must be shuffle, shift or veil.", "bad_mode");
        const body = { user, mode };
        if (metadata != null) {
          if (typeof metadata !== "object" || Array.isArray(metadata)) throw bad("metadata must be an object of strings.", "bad_metadata");
          const entries = Object.entries(metadata);
          if (entries.length > 10 || entries.some(([k, v]) => typeof v !== "string" || k.length > 40 || v.length > 500)) throw bad("metadata: at most 10 string pairs.", "bad_metadata");
          body.metadata = metadata;
        }
        return self._request("POST", "/sessions", body);
      },
    };
    this.events = {
      list({ limit, startingAfter } = {}) {
        const q = new URLSearchParams();
        if (limit != null) q.set("limit", String(Math.max(1, Math.min(100, limit | 0))));
        if (startingAfter) q.set("starting_after", String(startingAfter));
        const qs = q.toString();
        return self._request("GET", "/events" + (qs ? "?" + qs : ""), null, { idempotent: true });
      },
      /** Every event, page by page. */
      async *all({ limit = 100 } = {}) {
        let after;
        for (;;) {
          const page = await self.events.list({ limit, startingAfter: after });
          for (const e of page.data) yield e;
          if (!page.has_more || !page.data.length) return;
          after = page.data[page.data.length - 1].id;
        }
      },
    };
    this.webhooks = { verify: verifyWebhook };
  }

  /**
   * Read the result of a finished session, once. Trust this, never the browser's "done" event.
   * Resolves { session, user, result: "match"|"no_match"|"locked", attempts_left, retry_after_s, mode, completed_at }.
   */
  verify(session) {
    if (typeof session !== "string" || !/^ses_[A-Za-z0-9_-]{8,64}$/.test(session)) throw bad("session must be the ses_… id from sessions.create.", "bad_session");
    // read-once: never retried after a network failure (the first try may have consumed it)
    return this._request("POST", "/verify", { session });
  }

  async _request(method, path, body, { idempotent = false } = {}) {
    const payload = body == null ? undefined : JSON.stringify(body);
    if (payload && Buffer.byteLength(payload) > 2048) throw bad("Request body is over 2 KB.", "too_large");
    for (let attempt = 0; ; attempt++) {
      let res;
      try {
        res = await this._fetch(this.apiBase + path, {
          method,
          headers: Object.assign({ authorization: "Bearer " + this._key, accept: "application/json", "user-agent": "pinveil-node/" + VERSION }, payload ? { "content-type": "application/json" } : {}),
          body: payload,
          signal: AbortSignal.timeout(this.timeoutMs),
          redirect: "manual",          // never follow: a redirect would carry the secret key to another address (pen test F10)
        });
      } catch (e) {
        // a request that may have reached the server is only repeated when repeating is harmless
        if (idempotent && attempt < this.maxRetries) { await sleep(backoff(attempt)); continue; }
        throw new ConnectionError(e && e.name === "TimeoutError" ? "PinVeil did not answer in time." : "Can't reach PinVeil.", { code: e && e.name === "TimeoutError" ? "timeout" : "network" });
      }
      let data = null;
      const text = res.status === 204 ? "" : await res.text();
      if (text) { try { data = JSON.parse(text); } catch { data = null; } }
      if (res.status >= 300 && res.status < 400) throw new ApiError("PinVeil answered with a redirect. The SDK never follows one, so your secret key isn't sent anywhere else. Check apiBase.", { code: "redirect_refused", status: res.status });
      if (res.ok) {
        if (res.status !== 204 && data === null) throw new ApiError("PinVeil sent an answer that isn't JSON.", { code: "bad_response", status: res.status });
        return data;
      }
      // 429 and 503 mean "not processed": safe to repeat any call
      if ((res.status === 429 || res.status === 503 || (idempotent && res.status >= 500)) && attempt < this.maxRetries) {
        const ra = Number(res.headers.get("retry-after"));
        await sleep(ra > 0 && ra <= 30 ? ra * 1000 : backoff(attempt));
        continue;
      }
      throw errorFor(res.status, data, res.headers);
    }
  }

  toJSON() { return { apiBase: this.apiBase, livemode: this.livemode }; }
}

function backoff(attempt) { return Math.min(4000, 250 * 2 ** attempt) * (0.75 + Math.random() * 0.5); }

/**
 * Check a webhook's PinVeil-Signature header and return the parsed event.
 * @param {string|Buffer|Uint8Array} rawBody the exact bytes you received (not re-serialised JSON)
 * @param {string} header the PinVeil-Signature header: t=<unix>,v1=<hex>
 * @param {string} secret your pv_hook_… webhook secret
 * @param {number} [tolerance=300] seconds of clock difference allowed
 */
function verifyWebhook(rawBody, header, secret, tolerance = 300, now = Math.floor(Date.now() / 1000)) {
  const fail = (m, code) => new SignatureVerificationError(m, { code });
  if (typeof secret !== "string" || !secret.startsWith("pv_hook_")) throw fail("Pass your pv_hook_… webhook secret.", "bad_secret");
  if (typeof header !== "string" || header.length > 1024) throw fail("Missing PinVeil-Signature header.", "no_signature");
  let body;
  if (typeof rawBody === "string") body = Buffer.from(rawBody, "utf8");
  else if (rawBody instanceof Uint8Array) body = Buffer.from(rawBody.buffer, rawBody.byteOffset, rawBody.byteLength);
  else throw fail("rawBody must be the raw request body (string or Buffer), not parsed JSON.", "bad_body");
  let t = null, tRaw = "";
  const sigs = [];
  for (const part of header.split(",")) {
    const i = part.indexOf("=");
    if (i < 0) continue;
    const k = part.slice(0, i).trim(), v = part.slice(i + 1).trim();
    if (k === "t" && /^[0-9]{1,12}$/.test(v)) { t = Number(v); tRaw = v; }
    else if (k === "v1" && /^[0-9a-f]{64}$/i.test(v)) sigs.push(Buffer.from(v, "hex"));
  }
  if (t === null || !sigs.length) throw fail("The PinVeil-Signature header is malformed.", "bad_signature_header");
  if (!(tolerance > 0) || Math.abs(now - t) > tolerance) throw fail("The webhook is too old (or the clock is off).", "timestamp_out_of_range");
  const expected = crypto.createHmac("sha256", secret).update(tRaw + ".").update(body).digest();
  let ok = false;
  for (const s of sigs) if (s.length === expected.length && crypto.timingSafeEqual(s, expected)) ok = true;
  if (!ok) throw fail("The webhook signature doesn't match.", "signature_mismatch");
  let event;
  try { event = JSON.parse(body.toString("utf8")); } catch { throw fail("The webhook body isn't JSON.", "bad_body"); }
  return event;
}

module.exports = {
  PinVeil, verifyWebhook, VERSION, DEFAULT_API_BASE,
  PinVeilError, InvalidRequestError, AuthenticationError, NotFoundError, LockedError, RateLimitError, PlanLimitError, ApiError, ConnectionError, SignatureVerificationError,
};
module.exports.default = PinVeil;
