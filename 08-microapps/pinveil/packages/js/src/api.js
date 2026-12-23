// Browser-side client for the PinVeil session-token routes (spec/API.md, "Browser routes").
// Only the session id and token travel; never a PIN. POST /tap is never retried: a lost tap means the
// entry starts over (a retry could count one tap twice). GETs retry with backoff on network errors and 429/5xx.

export const DEFAULT_API_BASE = "https://kalpalabs.dpdns.org/pinveil/api/v1";

export class PinVeilError extends Error {
  constructor(code, message, status, extra) {
    super(message);
    this.name = "PinVeilError";
    this.code = code;
    this.status = status || 0;
    if (extra) Object.assign(this, extra);
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function cleanBase(base) {
  const b = String(base || DEFAULT_API_BASE).replace(/\/+$/, "");
  let u;
  try { u = new URL(b); } catch (e) { throw new PinVeilError("bad_api_base", "apiBase must be a full https URL.", 0); }
  const local = u.hostname === "localhost" || u.hostname === "127.0.0.1" || u.hostname === "[::1]";
  if (u.protocol !== "https:" && !(local && u.protocol === "http:")) throw new PinVeilError("bad_api_base", "apiBase must use https (http only for localhost).", 0);
  return b;
}

export function createApi(opts) {
  const base = cleanBase(opts.apiBase);
  const doFetch = opts.fetch || ((...a) => globalThis.fetch(...a));
  const timeoutMs = opts.timeoutMs || 10000;
  let session = opts.session, token = opts.token;

  async function call(method, path, body, { retries = 0, raw = false } = {}) {
    for (let attempt = 0; ; attempt++) {
      const ctl = typeof AbortController === "function" ? new AbortController() : null;
      const timer = ctl ? setTimeout(() => ctl.abort(), timeoutMs) : null;
      let res;
      try {
        res = await doFetch(base + path, {
          method,
          headers: body ? { "content-type": "application/json" } : undefined,
          body: body ? JSON.stringify(body) : undefined,
          signal: ctl ? ctl.signal : undefined,
          credentials: "omit",
          cache: "no-store",
          referrerPolicy: "no-referrer",
        });
      } catch (e) {
        if (timer) clearTimeout(timer);
        if (attempt < retries) { await sleep(300 * 2 ** attempt); continue; }
        throw new PinVeilError("network", "Can't reach PinVeil. Check the connection and try again.", 0);
      }
      if (timer) clearTimeout(timer);
      if ((res.status === 429 || res.status >= 500) && attempt < retries) {
        const ra = Number(res.headers && res.headers.get && res.headers.get("retry-after"));
        await sleep(ra > 0 && ra < 30 ? ra * 1000 : 300 * 2 ** attempt);
        continue;
      }
      if (!res.ok) {
        let err = {};
        try { err = (await res.json()).error || {}; } catch (e) { /* not JSON */ }
        throw new PinVeilError(err.code || "http_" + res.status, err.message || "PinVeil answered " + res.status + ".", res.status,
          err.retry_after_s != null ? { retryAfterS: err.retry_after_s } : undefined);
      }
      if (raw) return res;
      return res.status === 204 ? null : res.json();
    }
  }

  const q = (extra) => "s=" + encodeURIComponent(session) + "&t=" + encodeURIComponent(token) + (extra || "");

  return {
    base,
    get session() { return session; },
    use(s, t) { session = s; token = t; },
    step: () => call("GET", "/step?" + q(), null, { retries: 2 }),
    padUrl: (i) => base + "/pad?" + q("&i=" + (i | 0)),
    tap: (slot, i) => call("POST", "/tap", i === undefined ? { s: session, t: token, slot } : { s: session, t: token, slot, i }),
    confirm: (match) => call("POST", "/confirm", { s: session, t: token, match: !!match }),
    pair: (s, p) => call("POST", "/pair", { s, p }),
    phone: (s, phone) => call("GET", "/phone?s=" + encodeURIComponent(s) + "&q=" + encodeURIComponent(phone), null, { retries: 2 }),
  };
}
