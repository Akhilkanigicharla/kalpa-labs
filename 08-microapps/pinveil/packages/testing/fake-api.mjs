// In-memory fake of the PinVeil API v1, built from spec/API.md, for SDK and MCP tests only (never shipped).
// It is deliberately small: it follows the contract's routes, status codes and shapes, not the real server's code.
import { randomBytes, createHmac } from "node:crypto";
import { createServer } from "node:http";

const rid = (n = 16) => randomBytes(n).toString("base64url");
const USER = /^[A-Za-z0-9._@-]{1,64}$/;
const shuffle = () => { const a = [..."0123456789"]; for (let i = 9; i > 0; i--) { const j = randomBytes(1)[0] % (i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const weak = (pin) => /^(\d)\1+$/.test(pin) || "01234567890".includes(pin) || "98765432109".includes(pin);

export function createFakeApi({ secretKey = "pv_secret_test_fakekey_0123456789abcdef", merchant = "Test Shop", doneDelayMs = 0, origin = "https://api.test" } = {}) {
  const accounts = new Map(), sessions = new Map(), events = [];
  const calls = [];
  let evtN = 0;

  const err = (status, code, message, extra) => ({ status, body: { error: Object.assign({ code, message: message || code }, extra || {}) } });
  const ok = (body, status = 200) => ({ status, body });
  const event = (type, s) => events.push({ id: "evt_" + String(++evtN).padStart(22, "0"), type, created: new Date().toISOString(), data: { session: s.id, user: s.user, mode: s.mode, attempts_left: Math.max(0, 5 - (accounts.get(s.user)?.fails || 0)) } });

  function newStep(s) { s.layout = shuffle(); s.k = s.mode === "shift" ? randomBytes(1)[0] % 10 : null; }

  function browserSession(q) {
    const s = sessions.get(q.s);
    if (!s || s.token !== q.t) return { e: err(401, "bad_token", "This keypad link isn't valid.") };
    if (s.dead) return { e: err(410, "expired", "This keypad has expired.") };
    return { s };
  }

  async function handle(method, rawUrl, headers = {}, bodyText = "") {
    const u = new URL(rawUrl, origin);
    const path = u.pathname.replace(/^.*\/api\/v1/, "");
    const q = Object.fromEntries(u.searchParams);
    let body = {};
    if (bodyText) { if (bodyText.length > 2048) return err(413, "too_large"); try { body = JSON.parse(bodyText); } catch { return err(400, "bad_json", "Body must be JSON."); } }
    calls.push({ method, path, q, body });
    const auth = headers.authorization || headers.Authorization || "";
    const business = () => auth === "Bearer " + secretKey;

    // ---- business routes ----
    if (method === "POST" && path === "/accounts") {
      if (!business()) return err(401, "unauthorized", "Bad secret key.");
      if (!USER.test(body.user || "")) return err(400, "bad_user");
      if (!/^\d{4,8}$/.test(body.pin || "")) return err(400, "bad_pin");
      if (weak(body.pin)) return err(400, "weak_pin", "Pick a less common PIN.");
      accounts.set(body.user, { pin: body.pin, fails: 0 });
      return ok({ user: body.user, length: body.pin.length });
    }
    let m;
    if ((m = /^\/accounts\/([^/]+)(\/unlock)?$/.exec(path))) {
      if (!business()) return err(401, "unauthorized");
      const user = decodeURIComponent(m[1]);
      if (!accounts.has(user)) return err(404, "not_found");
      if (method === "DELETE" && !m[2]) { accounts.delete(user); return { status: 204, body: null }; }
      if (method === "POST" && m[2]) { accounts.get(user).fails = 0; event("account.unlocked", { id: null, user, mode: null }); return ok({ user, fails: 0 }); }
    }
    if (method === "POST" && path === "/sessions") {
      if (!business()) return err(401, "unauthorized");
      const a = accounts.get(body.user);
      if (!a) return err(404, "not_found", "No PIN set for this user.");
      if (!["shuffle", "shift", "veil"].includes(body.mode)) return err(400, "bad_mode");
      if (body.metadata && (typeof body.metadata !== "object" || Object.keys(body.metadata).length > 10)) return err(400, "bad_metadata");
      if (a.fails >= 10) return err(423, "locked", "Locked.", { retry_after_s: 0 });
      const s = { id: "ses_" + rid(), token: rid(24), user: body.user, mode: body.mode, length: a.pin.length, i: 0, digits: [], pairing: body.mode === "veil" ? "waiting" : null, pair: rid(), phone: null, sas: null, done: false, read: false, dead: false };
      newStep(s);
      sessions.set(s.id, s);
      const out = { session: s.id, token: s.token, length: s.length, mode: s.mode, expires_at: new Date(Date.now() + 180000).toISOString() };
      if (s.mode === "veil") out.pair_url = "https://kalpalabs.test/pinveil/phone#s=" + s.id + "&p=" + s.pair;
      return ok(out);
    }
    if (method === "POST" && path === "/verify") {
      if (!business()) return err(401, "unauthorized");
      const s = sessions.get(body.session);
      if (!s || !s.done || s.read) return err(404, "not_found", "Not finished or already read.");
      s.read = true;
      const a = accounts.get(s.user);
      return ok({ session: s.id, user: s.user, result: s.result, attempts_left: Math.max(0, 5 - a.fails), retry_after_s: 0, mode: s.mode, completed_at: s.completedAt });
    }
    if (method === "GET" && path === "/events") {
      if (!business()) return err(401, "unauthorized");
      const limit = Math.min(100, Math.max(1, +q.limit || 50));
      let start = 0;
      if (q.starting_after) start = events.findIndex((e) => e.id === q.starting_after) + 1;
      const data = events.slice(start, start + limit);
      return ok({ data, has_more: start + limit < events.length });
    }

    // ---- browser routes ----
    if (method === "GET" && path === "/step") {
      const { s, e } = browserSession(q); if (e) return e;
      const out = { i: s.i, length: s.length, mode: s.mode };
      if (s.mode === "shift") out.k = s.k;
      if (s.mode === "veil") { out.pairing = s.pairing; if (s.pairing === "claimed") out.sas = s.sas; }
      return ok(out);
    }
    if (method === "GET" && path === "/pad") {
      const { s, e } = browserSession(q); if (e) return e;
      if (s.mode === "veil") return err(409, "veil_mode");
      if (+q.i !== s.i) return err(409, "old_step");
      const cells = s.layout.map((d, slot) => { const pos = slot < 9 ? slot : 10; return `<text x="${(pos % 3) * 100 + 50}" y="${Math.floor(pos / 3) * 100 + 60}">${d}</text>`; }).join("");
      return { status: 200, type: "image/svg+xml", body: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400">${cells}</svg>` };
    }
    if (method === "POST" && path === "/tap") {
      const { s, e } = browserSession(body); if (e) return e;
      if (s.done) return err(409, "done");
      if (s.mode === "veil" && s.pairing !== "confirmed") return err(409, "not_paired");
      if (!Number.isInteger(body.slot) || body.slot < 0 || body.slot > 9) return err(400, "bad_slot");
      if (body.i !== undefined && body.i !== s.i) return err(409, "wrong_step");
      let d = +s.layout[body.slot];
      if (s.mode === "shift") d = (d - s.k + 10) % 10;
      s.digits.push(d); s.i++;
      if (s.i < s.length) { newStep(s); return ok({ i: s.i, done: false }); }
      if (doneDelayMs) await new Promise((r) => setTimeout(r, doneDelayMs));
      const a = accounts.get(s.user);
      s.done = true; s.completedAt = new Date().toISOString(); s.layout = null;
      s.result = s.digits.join("") === a.pin ? "match" : "no_match";
      s.digits = [];
      if (s.result === "match") { a.fails = 0; event("pin.verified", s); } else { a.fails++; event("pin.failed", s); }
      return ok({ i: s.i, done: true });
    }
    if (method === "POST" && path === "/confirm") {
      const { s, e } = browserSession(body); if (e) return e;
      if (s.mode !== "veil" || s.pairing !== "claimed") return err(409, "not_claimed");
      if (body.match === true) { s.pairing = "confirmed"; return ok({ ok: true }); }
      s.dead = true; event("pairing.rejected", s); return ok({ ok: true });
    }
    if (method === "POST" && path === "/pair") {
      const s = sessions.get(body.s);
      if (!s || s.mode !== "veil" || s.pair !== body.p) return err(404, "not_found");
      if (s.dead) return err(410, "expired");
      if (s.phone) { s.dead = true; event("pairing.rejected", s); return err(409, "pair_reused", "This pairing code was already used."); }
      s.phone = rid(); s.sas = String(randomBytes(2).readUInt16BE() % 10000).padStart(4, "0"); s.pairing = "claimed";
      return ok({ phone: s.phone, sas: s.sas, merchant, length: s.length });
    }
    if (method === "GET" && path === "/phone") {
      const s = sessions.get(q.s);
      if (!s || !s.phone || s.phone !== q.q) return err(404, "not_found");
      if (s.dead) return err(410, "expired");
      const out = { confirmed: s.pairing === "confirmed", i: s.i, length: s.length, done: s.done };
      if (out.confirmed && !s.done) out.layout = s.layout.slice();
      return ok(out);
    }
    return err(404, "no_route", method + " " + path);
  }

  async function fetchImpl(url, init = {}) {
    const h = {};
    if (init.headers) for (const [k, v] of Object.entries(init.headers)) h[k.toLowerCase()] = v;
    const r = await handle(init.method || "GET", String(url), h, init.body || "");
    const headers = { "cache-control": "no-store", "content-type": r.type || "application/json" };
    const payload = r.body == null ? null : r.type ? r.body : JSON.stringify(r.body);
    return new Response(payload, { status: r.status, headers });
  }

  function listen() {
    const server = createServer((req, res) => {
      let data = "";
      req.on("data", (c) => { data += c; });
      req.on("end", async () => {
        const r = await handle(req.method, req.url, req.headers, data);
        res.writeHead(r.status, { "content-type": r.type || "application/json", "cache-control": "no-store" });
        res.end(r.body == null ? undefined : r.type ? r.body : JSON.stringify(r.body));
      });
    });
    return new Promise((resolve) => server.listen(0, "127.0.0.1", () => resolve({
      url: "http://127.0.0.1:" + server.address().port + "/pinveil/api/v1",
      close: () => new Promise((r) => { server.closeAllConnections?.(); server.close(r); }),
    })));
  }

  return {
    secretKey, accounts, sessions, events, calls, handle, fetch: fetchImpl, listen,
    setPin(user, pin) { accounts.set(user, { pin, fails: 0 }); },
    async createSession(user, mode = "shuffle") { const r = await handle("POST", "/sessions", { authorization: "Bearer " + secretKey }, JSON.stringify({ user, mode })); if (r.status !== 200) throw new Error(JSON.stringify(r.body)); return r.body; },
    session: (id) => sessions.get(id),
    expire(id) { sessions.get(id).dead = true; },
  };
}

// Reference signer for webhook tests: t=<unix>,v1=<hex HMAC-SHA256(whsec, t + "." + body)>
export function signWebhook(body, whsec, t) {
  return "t=" + t + ",v1=" + createHmac("sha256", whsec).update(t + "." + body).digest("hex");
}
