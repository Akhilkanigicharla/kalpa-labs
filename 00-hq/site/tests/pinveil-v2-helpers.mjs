// Shared test kit for the PinVeil v2 server tests (pinveil-v2*.test.mjs). No network, no real secrets.
// - memStore(): an in-memory stand-in for a Netlify Blobs store with the parts the server uses: get, getWithMetadata
//   (ETag), setJSON with onlyIfMatch / onlyIfNew (conditional writes), delete and list (prefix + directories).
// - call(): builds a Request and runs it through handle() with a fake clock, IP, secret and fake outside world
//   (webhook fetch and DNS lookup never leave the process).
// - helpers that walk a real PIN entry the way a browser and phone would: read the pad picture, tap key positions.
import { handle, LIMITS } from "../netlify/functions/_pinveil/v2.mjs";
import { newKeys, storeKeys } from "../netlify/functions/_pinveil/projects.mjs";
import { sha, tok } from "../netlify/functions/_pinveil/common.mjs";

// A made-up value used only in tests; the real one is set by the owner in Netlify and never committed.
export const SECRET = "test-only-not-a-real-secret-0123456789abcdef";
export const HOST = "https://kalpalabs.dpdns.org";
export const T0 = Date.UTC(2026, 11, 22, 10, 0, 0);
LIMITS.MIN_REPLY_MS = 0;     // most tests skip the 700 ms floor; one test puts it back and measures it

export function memStore() {
  const m = new Map(); let n = 0;
  const s = {
    m, writes: 0, failNext: 0,
    async get(k, o = {}) { if (!m.has(k)) return null; const { raw } = m.get(k); return o.type === "json" ? JSON.parse(raw) : raw; },
    async getWithMetadata(k, o = {}) { if (!m.has(k)) return null; const { raw, etag } = m.get(k); return { data: o.type === "json" ? JSON.parse(raw) : raw, etag, metadata: {} }; },
    async setJSON(k, v, o = {}) {
      s.writes++;
      if (o.onlyIfNew && m.has(k)) return { modified: false };
      if (o.onlyIfMatch && (!m.has(k) || m.get(k).etag !== o.onlyIfMatch)) return { modified: false };
      m.set(k, { raw: JSON.stringify(v), etag: `"e${++n}"` });
      return { modified: true, etag: `"e${n}"` };
    },
    async delete(k) { m.delete(k); },
    async list({ prefix = "", directories = false } = {}) {
      const blobs = [], dirs = new Set();
      for (const [k, { etag }] of m) {
        if (!k.startsWith(prefix)) continue;
        const rest = k.slice(prefix.length), i = rest.indexOf("/");
        if (directories && i >= 0) dirs.add(prefix + rest.slice(0, i)); else blobs.push({ key: k, etag });
      }
      return { blobs, directories: [...dirs] };
    },
    dump() { return [...m].map(([k, { raw }]) => k + " " + raw).join("\n"); },
  };
  return s;
}

// Fake outside world: every webhook POST is recorded; DNS answers a public address unless the host says "private".
export function world() {
  const sent = [];
  let reply = 200;
  return {
    sent,
    setReply(s) { reply = s; },
    fetch: async (url, init) => { sent.push({ url, headers: init.headers, body: init.body }); if (reply === "throw") throw new Error("down"); return new Response("", { status: reply }); },
    lookup: async (host) => [{ address: host.includes("private") ? "10.0.0.5" : "93.184.216.34", family: 4 }],
  };
}

let ipN = 0;
export const freshIp = () => `203.0.113.${(++ipN % 250) + 1}`;

export async function call(env, method, path, { body, headers = {}, ip = env.ip, now = env.now, secret = SECRET, raw, type = "application/json" } = {}) {
  const h = { ...headers };
  let b;
  if (raw !== undefined) { b = raw; h["content-type"] = type; }
  else if (body !== undefined) { b = JSON.stringify(body); h["content-type"] = type; }
  const req = new Request(HOST + "/pinveil/api/v1/" + path, { method, headers: h, body: b });
  const res = await handle(req, { ip, store: env.store, secret, now, deps: env.deps });
  const text = await res.text();
  let data = null; try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  return { status: res.status, headers: res.headers, data, text };
}

export function makeEnv() {
  const w = world();
  return { store: memStore(), world: w, deps: { fetch: w.fetch, lookup: w.lookup }, now: T0, ip: freshIp() };
}

// A project made the way the dashboard makes one (keys hashed through storeKeys), owned by a fresh owner record.
export async function seedProject(env, { mode = "test", origins = [], plan = "free", webhook = null } = {}) {
  const pid = "prj_" + tok(16), oid = "own_" + tok(16), keys = newKeys(mode);
  const rec = await storeKeys(env.store, pid, mode, keys, env.now);
  await env.store.setJSON("owner/" + oid, { id: oid, name: "Test shop", uid: tok(16), plan, created: new Date(env.now).toISOString(), projects: [pid], creds: [] });
  await env.store.setJSON("proj/" + pid, { id: pid, owner: oid, name: "Test shop", created: new Date(env.now).toISOString(), origins, keys: { [mode]: rec }, webhooks: webhook ? { [mode]: webhook } : {} });
  for (const o of origins) await env.store.setJSON("orig/" + sha(o), { p: [pid] });
  return { pid, oid, sk: keys.sk, pk: keys.pk, mode, auth: { authorization: "Bearer " + keys.sk } };
}

// Reads the pad picture: slot -> digit, from the SVG's text positions (slots 0-8 rows of three, slot 9 bottom middle).
export function readPad(svg) {
  const out = new Array(10);
  for (const [, x, y, d] of svg.matchAll(/<text x="(\d+)" y="(\d+)">(\d)<\/text>/g)) {
    const col = (Number(x) - 50) / 100, row = (Number(y) - 64) / 100;
    out[row === 3 ? 9 : row * 3 + col] = d;
  }
  return out;
}

export async function setPin(env, p, user, pin) {
  return call(env, "POST", "accounts", { headers: p.auth, body: { user, pin } });
}
export async function startSession(env, p, user, mode = "shuffle", extra = {}) {
  return call(env, "POST", "sessions", { headers: p.auth, body: { user, mode, ...extra } });
}

// Enters `pin` on a shuffle or shift pad like a browser: picture first, then the key position holding the right digit.
export async function enterPin(env, ses, pin, { origin } = {}) {
  const hdr = origin ? { origin } : {};
  let last;
  for (let i = 0; i < pin.length; i++) {
    const st = await call(env, "GET", `step?s=${ses.session}&t=${ses.token}`, { headers: hdr });
    if (st.status !== 200) return st;
    const pad = await call(env, "GET", `pad?s=${ses.session}&t=${ses.token}&i=${st.data.i}`, { headers: hdr });
    if (pad.status !== 200) return pad;
    const lay = readPad(pad.text), want = (Number(pin[i]) + (st.data.k || 0)) % 10;
    last = await call(env, "POST", "tap", { headers: hdr, body: { s: ses.session, t: ses.token, slot: lay.indexOf(String(want)) } });
    if (last.status !== 200) return last;
  }
  return last;
}

// Phone Veil: the phone scans the QR (pair), the shared screen confirms the match code, the phone shows each layout.
export async function pairPhone(env, ses) {
  const frag = new URLSearchParams(ses.pair_url.split("#")[1]);
  return call(env, "POST", "pair", { body: { s: frag.get("s"), p: frag.get("p") }, headers: { origin: HOST } });
}
export async function enterVeil(env, ses, phone, pin) {
  let last;
  for (let i = 0; i < pin.length; i++) {
    const ph = await call(env, "GET", `phone?s=${ses.session}&q=${phone}`, { headers: { origin: HOST } });
    if (!ph.data.layout) return ph;
    last = await call(env, "POST", "tap", { body: { s: ses.session, t: ses.token, slot: ph.data.layout.indexOf(pin[i]) } });
    if (last.status !== 200) return last;
  }
  return last;
}

export async function verify(env, p, session) {
  return call(env, "POST", "verify", { headers: p.auth, body: { session } });
}
