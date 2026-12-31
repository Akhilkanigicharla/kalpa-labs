// Shared test setup: a fresh in-memory D1, the Worker's env, and call() that sends one request through worker.fetch.
import worker from "../src/index.js";
import { D1 } from "./d1.js";
import { sha256 } from "../src/ids.js";

export const ADMIN = "t".repeat(40);
export const APP = "https://app.example";
export const SHORT = "https://q.example";

export function setup(over = {}) {
  const db = new D1();
  const env = {
    DB: db, APP_ORIGIN: APP, SHORT_ORIGIN: SHORT, UNLOCK_URL: `${APP}/apps/api/unlock`, PRO_ITEM: "qr-pro",
    FREE_CODES: "3", BLOCKED_HOSTS: "evil.example, phish.test", ADMIN_TOKEN: ADMIN, ...over,
  };
  let n = 0;
  async function call(method, path, { body, key, headers = {}, ip, cf, ua } = {}) {
    const h = new Headers(headers);
    h.set("CF-Connecting-IP", ip || `10.0.${Math.floor(n / 250)}.${(n++ % 250) + 1}`); // a new visitor each call unless given
    if (key) h.set("Authorization", `Bearer ${key}`);
    if (ua) h.set("User-Agent", ua);
    let b;
    if (body !== undefined) {
      b = typeof body === "string" || body instanceof URLSearchParams ? body : JSON.stringify(body);
      if (!h.has("Content-Type") && !(body instanceof URLSearchParams)) h.set("Content-Type", "application/json");
    }
    const req = new Request(SHORT + path, { method, headers: h, body: b });
    if (cf) Object.defineProperty(req, "cf", { value: cf });
    const waits = [];
    const res = await worker.fetch(req, env, { waitUntil: (p) => waits.push(p) });
    await Promise.all(waits);
    return res;
  }
  async function signup(opts) {
    const r = await call("POST", "/api/accounts", opts);
    const j = await r.json();
    return j.key;
  }
  const accountId = async (key) => db.row("SELECT id FROM accounts WHERE key_hash = ?", await sha256(key)).id;
  async function makePro(key, until = Date.now() + 30 * 86_400_000) {
    db.raw.prepare("UPDATE accounts SET pro_until = ? WHERE id = ?").run(until, await accountId(key));
  }
  async function code(key, body) {
    const r = await call("POST", "/api/codes", { key, body });
    return { status: r.status, json: await r.json() };
  }
  return { db, env, call, signup, makePro, code, accountId, worker };
}

export const PHONE = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36";
export const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1";
export const IPAD = "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1";
export const DESK = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36";
