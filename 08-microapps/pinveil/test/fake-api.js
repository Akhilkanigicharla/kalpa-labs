// An in-memory stand-in for the PinVeil API (spec/API.md), for the site's tests only. It follows the contract's shapes,
// status codes and rules closely enough to drive the real pages: demo sandbox, sessions in all three modes, pairing,
// verify-once, lockout counting, health and the dashboard routes. Test-only extras live under /__test/.
"use strict";
const crypto = require("node:crypto");

const PLANS = {
  free: { name: "Free", price_usd: 0, monthly: 1000, projects: 1, modes: ["shuffle", "shift"], webhooks: false, badge: true },
  starter: { name: "Starter", price_usd: 19, monthly: 50000, projects: 1, modes: ["shuffle", "shift", "veil"], webhooks: true, badge: false },
  pro: { name: "Pro", price_usd: 49, monthly: 250000, projects: 5, modes: ["shuffle", "shift", "veil"], webhooks: true, badge: false },
};
const tok = (n = 18) => crypto.randomBytes(n).toString("base64url");
const layout = () => { const a = [..."0123456789"]; for (let i = 9; i > 0; i--) { const j = crypto.randomInt(i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const iso = (t) => new Date(t).toISOString();

function createFake(opts = {}) {
  const st = {
    health: opts.health || { status: 200, body: { ok: true, status: "operational", version: "2.1.0", checked_at: iso(Date.now()), store_ms: 12, checks: { store: "ok", secret: "ok", webhooks: "ok" } } },
    deliveries: opts.deliveries || [], resendLimited: !!opts.resendLimited,
    demoDown: !!opts.demoDown, signedIn: !!opts.signedIn, plan: opts.plan || "free",
    keys: new Map(), accounts: new Map(), sessions: new Map(), results: new Map(),
    owner: { id: "own_test", name: opts.ownerName || "Test Shop", plan: opts.plan || "free", created: iso(Date.now()), projects: 0,
      passkeys: [{ id: "abcdefgh…wxyz", created: iso(Date.now()), last_used: null }] },
    projects: [], calls: [], events: opts.events || [],
  };
  const out = (status, body, headers = {}) => ({ status, body: body === null ? "" : JSON.stringify(body), headers: { "content-type": "application/json", "cache-control": "no-store", ...headers } });
  const err = (status, code, message, extra) => out(status, { error: { code, message }, ...(extra || {}) });
  const pub = (p) => ({ id: p.id, name: p.name, created: p.created, origins: p.origins,
    keys: { test: p.keys.test ? { secret_key: "pv_secret_test_…" + p.keys.test.slice(-4), publishable_key: "pv_pub_test_…abcd", created: p.created } : null,
            live: p.keys.live ? { secret_key: "pv_secret_live_…" + p.keys.live.slice(-4), publishable_key: "pv_pub_live_…abcd", created: p.created } : null },
    webhooks: { test: p.hooks.test ? { url: p.hooks.test } : null, live: p.hooks.live ? { url: p.hooks.live } : null } });

  function padSvg(lay) {
    const cells = lay.map((dgt, slot) => { const c = slot === 9 ? 10 : slot, x = (c % 3) * 100 + 50, y = Math.floor(c / 3) * 100 + 62;
      return `<text x="${x}" y="${y}" font-size="44" text-anchor="middle" font-family="monospace">${dgt}</text>`; }).join("");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400" width="300" height="400">${cells}</svg>`;
  }
  function finish(ses) {
    const a = st.accounts.get(ses.user);
    const typed = ses.taps.map((slot, i) => { const dgt = Number(ses.lays[i][slot]); return ses.shifts ? String((dgt - ses.shifts[i] + 10) % 10) : String(dgt); }).join("");
    let result;
    if (a.fails >= 10) result = "locked";
    else if (typed === a.pin) { a.fails = 0; result = "match"; } else { a.fails += 1; result = a.fails >= 10 ? "locked" : "no_match"; }
    st.results.set(ses.id, { session: ses.id, user: ses.user, result, attempts_left: 10 - a.fails, retry_after_s: a.fails > 5 && a.fails < 10 ? 30 : 0, mode: ses.mode, completed_at: iso(Date.now()) });
  }

  function handle(method, url, headers = {}, raw = "") {
    const u = new URL(url, "https://pinveil.test");
    const route = u.pathname.replace(/^.*?\/pinveil\/api\/v1\//, "").replace(/\/+$/, "");
    const qp = (n) => u.searchParams.get(n) || "";
    let b = {}; try { b = raw ? JSON.parse(raw) : {}; } catch (e) { return err(400, "bad_json", "That isn't JSON."); }
    st.calls.push({ method, route, headers, body: b });
    const auth = String(headers.authorization || headers.Authorization || "").replace(/^Bearer /, "");

    if (u.pathname === "/api/region") return out(200, { country: st.country || "US", region: st.region || "intl", hold: false });
    if (u.pathname.startsWith("/__test/last")) { const s = [...st.sessions.values()].pop(); return out(200, s ? { session: s.id, p: s.pair && s.pair.p } : null); }
    if (u.pathname.startsWith("/__test/layout")) { const s = st.sessions.get(qp("s")); return out(200, s ? { layout: s.lays[s.taps.length], k: s.shifts && s.shifts[s.taps.length] } : null); }
    if (route === "health") return out(st.health.status, st.health.body);
    if (route.startsWith("dash/")) return dash(method, route.slice(5), b, headers);
    if (route.startsWith("admin/")) return admin(method, route.slice(6), b, auth, qp);
    if (st.demoDown) return err(503, "not_configured", "PinVeil server checking isn't switched on yet.");

    if (method === "POST" && route === "demo/enrol") {
      if (!/^\d{4,8}$/.test(b.pin || "")) return err(400, "invalid_pin", "Use 4 to 8 digits.");
      if (/^(\d)\1+$/.test(b.pin) || "0123456789012".includes(b.pin)) return err(400, "weak_pin", "That PIN is too easy to guess.");
      const key = "pv_secret_test_" + tok(); st.keys.set(key, { demo: true }); st.accounts.set("demo", { pin: b.pin, fails: 0 });
      return out(200, { secret_key: key, user: "demo", mode: "test", expires_at: iso(Date.now() + 3600e3) });
    }
    if (method === "POST" && route === "sessions") {
      if (!st.keys.has(auth)) return err(401, "unauthorized", "Missing or wrong secret key.");
      const a = st.accounts.get(b.user); if (!a) return err(404, "not_found", "No PIN is set for this user.");
      if (a.fails >= 10) return err(423, "locked", "This PIN is locked.", { retry_after_s: null });
      const id = "ses_" + tok(24), t = tok(24), len = a.pin.length;
      const ses = { id, t, user: b.user, mode: b.mode, len, lays: Array.from({ length: len }, layout), taps: [], shifts: b.mode === "shift" ? Array.from({ length: len }, () => crypto.randomInt(1, 10)) : null,
        pair: b.mode === "veil" ? { p: tok(24), state: "waiting", sas: String(crypto.randomInt(10000)).padStart(4, "0"), phone: null } : null, exp: Date.now() + 180e3 };
      st.sessions.set(id, ses);
      return out(200, { session: id, token: t, length: len, mode: b.mode, expires_at: iso(ses.exp), ...(ses.pair ? { pair_url: "https://pinveil.test/pinveil/phone#s=" + id + "&p=" + ses.pair.p } : {}) });
    }
    if (method === "POST" && route === "verify") {
      if (!st.keys.has(auth)) return err(401, "unauthorized", "Missing or wrong secret key.");
      const r = st.results.get(b.session); if (!r) return err(404, "not_found", "No finished session with that id.");
      st.results.delete(b.session); return out(200, r);
    }
    const s = st.sessions.get(qp("s") || b.s);
    if (["step", "pad", "tap", "confirm", "pair", "phone"].includes(route)) {
      if (!s) return err(404, "not_found", "No such session.");
      if (route !== "pair" && route !== "phone" && (qp("t") || b.t) !== s.t) return err(404, "not_found", "No such session.");
    }
    if (method === "GET" && route === "step") {
      const r = { i: s.taps.length, length: s.len, mode: s.mode };
      if (s.shifts && s.taps.length < s.len) r.k = s.shifts[s.taps.length];
      if (s.pair) { r.pairing = s.pair.state; if (s.pair.state === "claimed") r.sas = s.pair.sas; }
      return out(200, r);
    }
    if (method === "GET" && route === "pad") {
      if (s.mode === "veil") return err(409, "veil_mode", "Phone Veil has no picture.");
      return { status: 200, body: padSvg(s.lays[Number(qp("i"))] || s.lays[0]), headers: { "content-type": "image/svg+xml", "cache-control": "no-store" } };
    }
    if (method === "POST" && route === "tap") {
      if (s.taps.length >= s.len) return err(409, "already_done", "This entry is finished.");
      if (!(b.slot >= 0 && b.slot <= 9)) return err(400, "invalid_slot", "slot must be 0 to 9.");
      if (s.pair && s.pair.state !== "confirmed") return err(409, "pair_first", "Pair the phone first.");
      s.taps.push(b.slot);
      const done = s.taps.length === s.len; if (done) finish(s);
      return out(200, { i: s.taps.length, done });
    }
    if (method === "POST" && route === "pair") {
      if (!s.pair || b.p !== s.pair.p) return err(404, "not_found", "No such pairing.");
      if (s.pair.phone) { st.sessions.delete(s.id); return err(409, "pair_reused", "This code was already used."); }
      s.pair.phone = tok(16); s.pair.state = "claimed";
      return out(200, { phone: s.pair.phone, sas: s.pair.sas, merchant: opts.merchant || "Test Shop", length: s.len });
    }
    if (method === "POST" && route === "confirm") {
      if (!s.pair || s.pair.state !== "claimed") return err(409, "nothing_to_confirm", "Nothing to confirm.");
      if (!b.match) { st.sessions.delete(s.id); return out(200, { ok: false }); }
      s.pair.state = "confirmed"; return out(200, { ok: true });
    }
    if (method === "GET" && route === "phone") {
      if (!s.pair || qp("q") !== s.pair.phone) return err(404, "not_found", "No such pairing.");
      const done = s.taps.length >= s.len;
      return out(200, { confirmed: s.pair.state === "confirmed", i: s.taps.length, length: s.len, done, ...(s.pair.state === "confirmed" && !done ? { layout: s.lays[s.taps.length] } : {}) });
    }
    return err(404, "not_found", "Unknown route.");
  }

  function dash(method, r, b, headers) {
    if (method !== "GET" && String(headers["x-pinveil-csrf"] || "") !== "1") return err(403, "csrf_failed", "This request was refused for safety.");
    const parts = r.split("/");
    if (r === "logout") { st.signedIn = false; return out(204, null); }
    if (r === "login/options") return out(200, { challenge: tok(32), rpId: "pinveil.test", userVerification: "required", timeout: 300000 });
    if (r === "register/options") return out(200, { challenge: tok(32), rp: { id: "pinveil.test", name: "PinVeil" }, user: { id: tok(16), name: b.name || st.owner.name, displayName: b.name || "" }, pubKeyCredParams: [{ type: "public-key", alg: -7 }], timeout: 300000, attestation: "none", excludeCredentials: [], authenticatorSelection: { residentKey: "required", userVerification: "required" } });
    if (r === "register/verify" || r === "login/verify") { st.signedIn = true; if (b.response && opts.onPasskey) opts.onPasskey(b.response); return out(200, { owner: st.owner }); }
    if (!st.signedIn) return err(401, "signed_out", "Please sign in.");
    if (r === "me") return out(200, { ...st.owner, projects: st.projects.length });
    if (r === "plan") return out(200, { plan: st.plan, ...PLANS[st.plan], plan_until: st.planUntil || null, billing: "app-checkout", plans: PLANS,
      offers: { starter: { in: { month: "pinveil-starter-in" }, intl: { month: "pinveil-starter-intl", year: "pinveil-starter-year-intl" } },
                pro: { in: { month: "pinveil-pro-in" }, intl: { month: "pinveil-pro-intl", year: "pinveil-pro-year-intl" } } } });
    if (r === "account" && method === "DELETE") {
      if (b.confirm !== st.owner.name) return err(400, "confirm_name", "Type the account name exactly to delete it.");
      st.deleted = true; st.signedIn = false; st.projects = [];
      return out(200, { deleted: true, projects: 0 });
    }
    if (r === "billing/redeem" && method === "POST") {
      const u = b.unlock || {}, plan = { "pinveil-starter": "starter", "pinveil-pro": "pro" }[u.item];
      if (st.billingOff) return err(503, "billing_off", "Online payments aren't switched on yet. Nothing was charged.");
      if (!plan || u.sig !== "good") return err(400, "invalid_unlock", "That payment couldn't be checked.");
      if (st.usedElsewhere) return err(409, "unlock_used", "This payment already upgraded another PinVeil account.");
      const changed = st.plan !== plan; st.plan = plan; st.planUntil = new Date(u.exp).toISOString(); st.redeemed = (st.redeemed || 0) + 1;
      return out(200, { changed, plan, plan_until: st.planUntil, name: PLANS[plan].name });
    }
    if (r === "projects" && method === "GET") return out(200, { data: st.projects.map(pub) });
    if (r === "projects" && method === "POST") {
      if (!b.name || b.name.length > 60) return err(400, "invalid_name", "Give the project a name of 1 to 60 characters.");
      if (st.projects.length >= PLANS[st.plan].projects) return err(402, "plan_limit", "The Free plan allows 1 project.");
      const p = { id: "prj_" + tok(16), name: b.name, created: iso(Date.now()), origins: [], keys: {}, hooks: {} };
      st.projects.push(p); return out(201, pub(p));
    }
    const p = st.projects.find((x) => x.id === parts[1]);
    if (!p) return err(404, "not_found", "No such project.");
    const rest = parts.slice(2).join("/");
    if (rest === "" && method === "PATCH") { p.name = b.name; return out(200, pub(p)); }
    if (rest === "keys" && method === "POST") {
      if (p.keys[b.mode]) return err(409, "keys_exist", "This project already has keys.");
      p.keys[b.mode] = "pv_secret_" + b.mode + "_" + tok(32);
      return out(201, { mode: b.mode, secret_key: p.keys[b.mode], publishable_key: "pv_pub_" + b.mode + "_" + tok(24), created: p.created, note: "Copy the secret key now. It won't be shown again." });
    }
    if (/^keys\/(test|live)\/roll$/.test(rest)) { const m = parts[3]; p.keys[m] = "pv_secret_" + m + "_" + tok(32); return out(200, { mode: m, secret_key: p.keys[m], note: "The old secret key no longer works. Copy this one now." }); }
    if (/^keys\/(test|live)$/.test(rest) && method === "DELETE") { delete p.keys[parts[3]]; return out(204, null); }
    if (rest === "origins" && method === "PUT") {
      if (!Array.isArray(b.origins) || b.origins.some((o) => { try { return new URL(o).origin !== o || !o.startsWith("https://"); } catch (e) { return true; } }))
        return err(400, "invalid_origins", "Each origin must be exactly https://host or https://host:port.");
      p.origins = [...new Set(b.origins)]; return out(200, { origins: p.origins });
    }
    if (rest === "webhook" && method === "PUT") {
      if (b.url !== null && b.mode === "live" && !PLANS[st.plan].webhooks) return err(402, "plan_feature", "The Free plan doesn't include webhooks.");
      const fresh = b.url && !p.hooks[b.mode]; if (b.url === null) delete p.hooks[b.mode]; else p.hooks[b.mode] = b.url;
      return out(200, { mode: b.mode, url: b.url, ...(fresh ? { secret: "pv_hook_" + tok(32), note: "Copy the signing secret now. It won't be shown again." } : {}) });
    }
    if (/^webhook\/(test|live)\/test$/.test(rest)) return out(200, { delivered: true, status: 200, event: "evt_test" });
    if (/^webhook\/(test|live)\/roll$/.test(rest)) return out(200, { mode: parts[3], secret: "pv_hook_" + tok(32), note: "The old signing secret no longer works." });
    if (rest === "usage") return tagged(headers, 200, { months: [{ month: "2026-12", live: 12, test: 40 }, { month: "2026-11", live: 0, test: 3 }], plan: st.plan, limit: PLANS[st.plan].monthly, used_this_month_all_projects: 12 });
    if (rest === "events") return tagged(headers, 200, { data: st.events, has_more: false });
    if (rest === "deliveries") return tagged(headers, 200, { data: st.deliveries, has_more: false });
    if (/^events\/evt_[A-Za-z0-9_-]+\/resend$/.test(rest) && method === "POST") {
      if (st.resendLimited) return err(429, "rate_limited", "Too many test or resent webhooks this minute.", { retry_after_s: 60 });
      const row = { id: "dlv_" + Date.now().toString(36).padStart(9, "0") + tok(9).slice(0, 12), event: parts[3], type: "pin.verified", attempt: 1, ok: true, status: 200, at: iso(Date.now()), ms: 41, next_retry_at: null, gave_up: false, how: "resend" };
      st.deliveries.unshift(row);
      return out(200, { delivered: true, status: 200, event: parts[3], delivery: row });
    }
    return err(404, "not_found", "Unknown dashboard route.");
  }

  // the polled dashboard routes answer with a weak ETag, and 304 (no body) when If-None-Match matches (spec/API.md)
  function tagged(headers, status, obj) {
    const body = JSON.stringify(obj), tag = 'W/"' + crypto.createHash("sha256").update(body).digest("base64url").slice(0, 27) + '"';
    if (String(headers["if-none-match"] || "") === tag) return { status: 304, body: "", headers: { etag: tag, "cache-control": "no-store" } };
    return { status, body, headers: { "content-type": "application/json", "cache-control": "no-store", etag: tag } };
  }

  // owner admin (/admin/*): token-locked, in memory
  function admin(method, r, b, auth, qp) {
    if (!opts.adminToken) return err(404, "not_found", "No such route.");
    if (auth !== opts.adminToken) return err(401, "admin_only", "Admin token needed.");
    st.adminLog = st.adminLog || []; st.switches = st.switches || { sessions: true, demo: true, signups: true, webhooks: true };
    st.customers = st.customers || [{ id: "own_aaaaaaaaaaaaaaaa", name: "Corner Gym", created: iso(Date.now() - 864e5), last_seen: iso(Date.now()), plan: "starter", plan_until: null, projects: 1, passkeys: 1, blocked: false, blocked_reason: null },
      { id: "own_bbbbbbbbbbbbbbbb", name: "Asha's Café", created: iso(Date.now() - 2 * 864e5), last_seen: null, plan: "free", plan_until: null, projects: 0, passkeys: 1, blocked: false, blocked_reason: null }];
    const log = (action, more) => st.adminLog.unshift({ id: "adm_" + tok(8), at: iso(Date.now()), action, ...more });
    const parts = r.split("/"), who = st.customers.find((c) => c.id === parts[1]);
    if (r.startsWith("owners?") || r === "owners") {
      const q = qp("q").toLowerCase();
      const data = st.customers.filter((c) => !q || c.name.toLowerCase().includes(q) || c.id.includes(q));
      return out(200, { data, total: data.length });
    }
    if (parts[0] === "owners" && !who) return err(404, "not_found", "No such customer.");
    if (parts[0] === "owners" && parts.length === 2) { log("viewed_as_customer", { owner: who.id }); return out(200, { owner: who, limits: PLANS[who.plan], projects: who.projects ? [{ id: "prj_x", name: "Front desk", created: iso(Date.now()), origins: ["https://gym.example"], keys: { test: true, live: true }, webhooks: { test: false, live: true }, usage_this_month: { month: "2026-12", live: 12, test: 40 } }] : [] }); }
    if (parts[2] === "block") { log(b.blocked ? "blocked" : "unblocked", { owner: who.id, reason: b.reason }); who.blocked = !!b.blocked; who.blocked_reason = b.blocked ? b.reason : null; return out(200, who); }
    if (parts[2] === "plan") { log("plan_set", { owner: who.id, plan: b.plan }); who.plan = b.plan; who.plan_until = b.until; return out(200, who); }
    if (parts[2] === "recovery") { log("signin_help", { owner: who.id }); return out(200, { link: "https://pinveil.test/pinveil/dashboard/#recover=pvr_" + "x".repeat(32), expires_at: iso(Date.now() + 18e5), note: "Send this link to the customer yourself." }); }
    if (r.startsWith("backup")) { log("backup", {}); return out(200, { at: iso(Date.now()), format: "pinveil-backup-1", total: 2, items: { "owner/own_aaaaaaaaaaaaaaaa": { id: "own_aaaaaaaaaaaaaaaa" }, "proj/prj_x": { id: "prj_x" } }, next: null }); }
    if (r.startsWith("errors")) return out(200, { data: st.adminErrors || [{ at: iso(Date.now()), route: "dash/projects/:id/usage", message: "blob read failed", owner: "own_aaaaaaaaaaaaaaaa" }], next: null });
    if (r.startsWith("log")) return out(200, { data: st.adminLog, next: null });
    if (r === "switches" && method === "GET") return out(200, st.switches);
    if (r === "switches" && method === "PUT") { log("switches", b); Object.assign(st.switches, b); return out(200, st.switches); }
    return err(404, "not_found", "No such admin route.");
  }

  // window.fetch for jsdom: same answers, as a minimal Response
  function fetch(url, init = {}) {
    if (/\/status\/incidents\.json$|^incidents\.json$/.test(String(url))) {   // the status page's static history file
      const body = opts.incidents !== undefined ? JSON.stringify(opts.incidents) : require("node:fs").readFileSync(require("node:path").join(__dirname, "../status/incidents.json"), "utf8");
      return Promise.resolve({ status: 200, ok: true, headers: { get: () => null }, json: () => Promise.resolve(JSON.parse(body)), text: () => Promise.resolve(body) });
    }
    const hdr = {}; Object.entries(init.headers || {}).forEach(([k, v]) => { hdr[k.toLowerCase()] = v; });
    const r = handle(init.method || "GET", String(url), hdr, init.body || "");
    return Promise.resolve({ status: r.status, ok: r.status >= 200 && r.status < 300, headers: { get: (k) => r.headers[k.toLowerCase()] || null }, text: () => Promise.resolve(r.body), json: () => Promise.resolve(JSON.parse(r.body || "null")) });
  }
  return { state: st, handle, fetch };
}

module.exports = { createFake, PLANS };
