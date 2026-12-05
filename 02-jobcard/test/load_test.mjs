// A313 (ENGINEERING-CHECKS row 64): JobCard load test, never production. No dependencies (Node 20+).
//   node 02-jobcard/test/load_test.mjs [--users 50] [--md <report.md>]
// Real webhook handler (bot/functions/jobcard.js) against the in-memory fake, 20-150 ms added to every fake call.
//   A. 50 technicians in parallel, each: note → ✅, note → ✅ (signed webhooks) → 100 bills, numbers 0001/0002 per technician.
//   B. 10 of them double-tap ✅ three times at once on a third card → at most one extra bill each.
//   C. 50 forged-signature webhooks → all 401.
// Pass: no 5xx or crash, p95 < 5 s, bill numbers unique per technician and per financial year, no double bill, forged 401.
import fs from "node:fs";
import { installFake, sign } from "./fake.mjs";
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const USERS = +arg("--users", 50), MD = arg("--md");
process.env.NO_DELAY = "1";
const phone = (k) => "90011" + String(k).padStart(5, "0");
const fx = installFake({ technicians: Array.from({ length: USERS }, (_, k) => ({ id: "t" + k, name: "Tech " + k, phone: phone(k), business_name: "Load Cooling " + k, address: "Hyderabad", gst_kind: "unregistered", state: "Telangana", language: "en", plan: "pro", upi_vpa: "load@okaxis" })) });
const fake = globalThis.fetch;
globalThis.fetch = async (u, o) => { await new Promise((r) => setTimeout(r, 20 + Math.random() * 130)); return fake(u, o); };
const { handler } = await import("../bot/functions/jobcard.js");
const quiet = { log: console.log, error: console.error, warn: console.warn };
console.log = console.error = console.warn = () => {};

const ms = [], codes = {};
let mid = 0;
const hook = async (from, msg, forged) => {
  const body = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "PNID" }, messages: [{ from, id: "wamid.load" + (++mid), ...msg }] } }] }] });
  const t = performance.now(); let s;
  try { s = (await handler({ httpMethod: "POST", headers: { "x-hub-signature-256": forged ? sign(body + "x") : sign(body) }, body })).statusCode; } catch { s = "crash"; }
  ms.push(performance.now() - t); const k = (forged ? "forged " : "webhook ") + s; codes[k] = (codes[k] || 0) + 1; return s;
};
const text = (b) => ({ type: "text", text: { body: b } });
const okBtn = { type: "interactive", interactive: { type: "button_reply", button_reply: { id: "jc:ok", title: "✅" } } };

const t0 = performance.now();
const tech = async (k) => {
  const from = "91" + phone(k);
  await hook(from, text(`Customer Sita 90000${String(k).padStart(5, "0")}, gas refill 2500, capacitor 450`)); await hook(from, okBtn);
  await hook(from, text(`Customer Ravi 98765${String(k).padStart(5, "0")} Ameerpet, service charge 300`)); await hook(from, okBtn);
  if (k < 10) { await hook(from, text("Customer Gita, fan motor 900")); await Promise.all([hook(from, okBtn), hook(from, okBtn), hook(from, okBtn)]); }
};
await Promise.all([
  Promise.all(Array.from({ length: USERS }, (_, k) => tech(k))),
  Promise.all(Array.from({ length: USERS }, (_, k) => hook("91" + phone(k), text("hi"), true))),
]);
const wall = performance.now() - t0;
ms.sort((a, b) => a - b);
const pct = (p) => Math.round(ms[Math.ceil(ms.length * p) - 1]);
const per = {}; for (const i of fx.store.invoices) (per[i.technician_id] ||= []).push(i.number);
const dupes = Object.values(per).filter((n) => new Set(n).size !== n.length).length;
const counts = Object.entries(per).map(([t, n]) => n.length - (+t.slice(1) < 10 ? 3 : 2));
const bad = Object.entries(codes).filter(([k]) => / (5\d\d|crash)$/.test(k)).reduce((n, [, v]) => n + v, 0);
const checks = [
  ["no 5xx or crash", bad === 0, `${bad} bad`],
  ["p95 under 5 s", pct(0.95) < 5000, `p50 ${pct(0.5)} ms, p95 ${pct(0.95)} ms, max ${pct(1)} ms`],
  ["every technician billed, numbers unique per FY", Object.keys(per).length === USERS && dupes === 0, `${fx.store.invoices.length} bills, ${Object.keys(per).length} technicians, ${dupes} with a repeated number`],
  ["triple ✅ at once: no double bill", counts.every((d) => d === 0), `${counts.filter((d) => d > 0).length} technicians with extra bills, ${counts.filter((d) => d < 0).length} missing`],
  ["forged signatures: all 401", codes["forged 401"] === USERS, `${codes["forged 401"] || 0}/${USERS}`],
];
Object.assign(console, quiet);
const pass = checks.every((c) => c[1]);
const lines = checks.map(([n, ok, d]) => `| ${n} | ${ok ? "PASS" : "FAIL"} | ${d} |`);
console.log(`JobCard load test: ${USERS} technicians x 2 bills (+10 triple taps), ${USERS} forged; ${ms.length} requests in ${Math.round(wall)} ms`);
console.log("status counts " + JSON.stringify(codes));
for (const l of lines) console.log(l);
if (MD) fs.writeFileSync(MD, ["| Check | Result | Detail |", "|---|---|---|", ...lines, "", `Requests: ${ms.length} in ${Math.round(wall)} ms · status counts \`${JSON.stringify(codes)}\``, ""].join("\n"));
console.log(pass ? "LOAD TEST PASSED" : "LOAD TEST FAILED");
process.exit(pass ? 0 : 1);
