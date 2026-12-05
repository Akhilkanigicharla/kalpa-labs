// A313 (ENGINEERING-CHECKS row 64): BotBhai load test, never production. No dependencies (Node 20+).
//   node 01-botbhai/botbhai/tools/load_test.js [--users 50] [--md <report.md>]
// Runs the real chat.js and whatsapp.js handlers against the in-memory Supabase/Meta fake (_fake.js),
// with 20-150 ms added to every fake network call so requests really overlap.
//   A. 50 website visitors x 4 messages in parallel + one fast clicker (40 messages) → the limiter answers 429.
//   B. 50 WhatsApp customers in parallel, signed webhooks, all booking the same slot (capacity 1) → exactly 1 booking.
//   C. 50 forged-signature webhooks in parallel → all 401, nothing saved.
// Pass: no 5xx or crash, p95 < 5 s, fast clicker gets 429, bookings never exceed capacity, every forged call 401.
process.env.NO_DELAY = "1"; process.env.SITE_URL = "https://botbhai.example";
const crypto = require("crypto");
const path = require("path");
const fs = require("fs");
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const USERS = +arg("--users", 50), MD = arg("--md");
const fn = (f) => path.join(__dirname, "..", "core", "functions", f);
const WEB = "11111111-2222-3333-4444-555555555555";
const { store } = require(fn("_fake.js"))({ clients: [
  { id: "c1", name: "Glow Studio", niche: "salon", phone_number_id: "PNID", owner_whatsapp: "919000000000", active: true, config: { capacity: 1 }, dashboard_token: "a".repeat(36) },
  { id: WEB, name: "Web Salon", niche: "salon", phone_number_id: "PN2", active: true, config: { capacity: 1 } },
] });
const fake = global.fetch; // slow every fake call down so the handlers interleave like on a real network
global.fetch = async (u, o) => { await new Promise((r) => setTimeout(r, 20 + Math.random() * 130)); return fake(u, o); };
const wa = require(fn("whatsapp.js")), chat = require(fn("chat.js"));
const quiet = { log: console.log, error: console.error, warn: console.warn };
console.log = console.error = console.warn = () => {}; // handlers log every message; keep the report short

const ms = [], codes = {};
const timed = async (label, p) => {
  const t = performance.now(); let s;
  try { s = (await p()).statusCode; } catch (e) { s = "crash"; }
  ms.push(performance.now() - t); codes[label + " " + s] = (codes[label + " " + s] || 0) + 1; return s;
};
const web = (visitor, ip, text) => timed("chat", () => chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": ip }, body: JSON.stringify({ client: WEB, visitor, text }) }));
const sign = (b) => "sha256=" + crypto.createHmac("sha256", "appsecret").update(b).digest("hex");
let mid = 0;
const hook = (from, msg, forged) => {
  const body = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "PNID" }, contacts: [{ profile: { name: "Load " + from.slice(-3) } }], messages: [Object.assign({ from, id: "wamid.load" + (++mid) }, msg)] } }] }] });
  return timed(forged ? "forged" : "webhook", () => wa.handler({ httpMethod: "POST", headers: { "x-hub-signature-256": forged ? sign(body + "x") : sign(body) }, body }));
};
const tap = (title) => ({ type: "interactive", interactive: { list_reply: { id: "t:" + title, title } } });
const text = (body) => ({ type: "text", text: { body } });

(async () => {
  const t0 = performance.now();
  // A + B + C all at once: the worst minute, not three polite ones.
  const visitor = async (k) => { for (let i = 0; i < 4; i++) await web(`visitor-${k}-load`, `10.0.${k >> 8}.${k & 255}`, i ? `load message ${i}` : "hi"); };
  const clicker = async () => { const out = []; for (let i = 0; i < 40; i++) out.push(await web("fast-clicker", "10.9.9.9", "hi " + i)); return out; };
  const customer = async (k) => {
    const from = "9198" + String(10000000 + k).slice(-8);
    for (const m of [text("hi"), tap("Book a service"), tap("Hair spa"), text("next monday"), tap("7:00 PM"), text("Load Customer " + k)]) await hook(from, m);
  };
  const [, clicks] = await Promise.all([
    Promise.all(Array.from({ length: USERS }, (_, k) => visitor(k))), clicker(),
    Promise.all(Array.from({ length: USERS }, (_, k) => customer(k))),
    Promise.all(Array.from({ length: USERS }, (_, k) => hook("9197" + String(k).padStart(8, "0"), text("hi"), true))),
  ]);
  const wall = performance.now() - t0;
  ms.sort((a, b) => a - b);
  const pct = (p) => Math.round(ms[Math.ceil(ms.length * p) - 1]);
  const at = {}; for (const b of store.bookings.filter((b) => b.client_id === "c1" && b.status === "confirmed")) { const k = b.date_iso + " " + b.slot; at[k] = (at[k] || 0) + 1; }
  const overbooked = Object.entries(at).filter(([, n]) => n > 1);
  const forgedSaved = store.leads.filter((l) => /^9197/.test(String(l.contact))).length;
  const bad = Object.entries(codes).filter(([k]) => / (5\d\d|crash)$/.test(k)).reduce((n, [, v]) => n + v, 0);
  const checks = [
    ["no 5xx or crash", bad === 0, `${bad} bad`],
    ["p95 under 5 s", pct(0.95) < 5000, `p50 ${pct(0.5)} ms, p95 ${pct(0.95)} ms, max ${pct(1)} ms`],
    ["fast clicker gets 429 after 30 messages", clicks.filter((s) => s === 429).length === 10 && clicks.slice(0, 30).every((s) => s === 200), `${clicks.filter((s) => s === 429).length} x 429 of 40`],
    ["same slot, capacity 1: never double booked", overbooked.length === 0 && Object.keys(at).length >= 1, JSON.stringify(at)],
    ["forged signatures: all 401, nothing saved", codes["forged 401"] === USERS && forgedSaved === 0, `${codes["forged 401"] || 0}/${USERS} x 401, ${forgedSaved} leads saved`],
  ];
  Object.assign(console, quiet);
  const pass = checks.every((c) => c[1]);
  const lines = checks.map(([n, ok, d]) => `| ${n} | ${ok ? "PASS" : "FAIL"} | ${d} |`);
  console.log(`BotBhai load test: ${USERS} web visitors x 4 + fast clicker, ${USERS} WhatsApp bookings x 6 signed webhooks, ${USERS} forged; ${ms.length} requests in ${Math.round(wall)} ms`);
  console.log("status counts " + JSON.stringify(codes));
  for (const l of lines) console.log(l);
  if (MD) fs.writeFileSync(MD, [`| Check | Result | Detail |`, `|---|---|---|`, ...lines, "", `Requests: ${ms.length} in ${Math.round(wall)} ms · status counts \`${JSON.stringify(codes)}\``, ""].join("\n"));
  console.log(pass ? "LOAD TEST PASSED" : "LOAD TEST FAILED");
  process.exit(pass ? 0 : 1);
})();
