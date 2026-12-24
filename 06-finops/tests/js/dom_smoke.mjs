// DOM smoke test of the whole page without a browser: the built page in jsdom (MIT), main.js imported as a module,
// the worker run in-process, fetch answered from _dist and fake APIs. Catches runtime errors in main.js that the pure
// tests cannot; the real-browser flows (layout, CSP, taps) are in tests/test_app_ui.py.
//   npm i --prefix /tmp/lp-jsdom jsdom@25.0.1 && python3 06-finops/site/build.py && node 06-finops/tests/js/dom_smoke.mjs
// LP_JSDOM points at another node_modules folder.
import { createRequire } from "node:module";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const require = createRequire(process.env.LP_JSDOM || "/tmp/lp-jsdom/node_modules/");
const { JSDOM } = require("jsdom");
const DIST = fileURLToPath(new URL("../../site/_dist/", import.meta.url));
const FIX = fileURLToPath(new URL("../fixtures/usage/", import.meta.url));
if (!existsSync(`${DIST}ledger-peaks/index.html`)) throw new Error("run python3 06-finops/site/build.py first");

const dom = new JSDOM(readFileSync(`${DIST}ledger-peaks/index.html`, "utf8"), { url: "https://kalpalabs.dpdns.org/ledger-peaks/#pack", pretendToBeVisual: true });
const w = dom.window;
const sent = [];
const errors = [];
w.addEventListener("error", (e) => errors.push(e.message));
for (const k of ["document", "localStorage", "location", "navigator", "Node", "HTMLElement", "Event", "getComputedStyle", "matchMedia"]) {
  Object.defineProperty(globalThis, k, { value: w[k] ?? (() => ({ matches: false, addEventListener() {} })), configurable: true, writable: true });
}
globalThis.window = w;
w.matchMedia = () => ({ matches: false, addEventListener() {} });
globalThis.matchMedia = w.matchMedia;
w.HTMLElement.prototype.scrollIntoView = () => {};
w.print = () => { globalThis.printed = true; };
const api = { pack: null, restore: null, prices: null };
const reply = (o) => new Response(JSON.stringify(o.body), { status: o.status, headers: { "content-type": "application/json" } });
globalThis.fetch = async (url, init = {}) => {
  const u = new URL(url, w.location.href);
  sent.push({ url: u.href, body: init.body || "" });
  if (u.pathname === "/ledger-peaks/api/prices") return api.prices ? reply(api.prices) : new Response("{}", { status: 503 });
  if (u.pathname === "/ledger-peaks/api/pack") return api.pack ? reply(api.pack) : new Response('{"ok":false}', { status: 403 });
  if (u.pathname === "/apps/api/restore") return api.restore ? reply(api.restore) : new Response('{"error":"not found"}', { status: 404 });
  const f = `${DIST}${u.pathname.replace(/^\//, "")}`;
  return existsSync(f) ? new Response(readFileSync(f)) : new Response("missing", { status: 404 });
};
URL.createObjectURL = () => "blob:x"; URL.revokeObjectURL = () => {};
w.HTMLAnchorElement.prototype.click = function () { globalThis.downloaded = this.getAttribute("download"); };

// the worker, in-process
const WORKER = new URL("../../app/js/worker.js", import.meta.url).href;
globalThis.Worker = class {
  constructor() {
    const me = this;
    globalThis.self = { postMessage: (m) => setTimeout(() => me.onmessage && me.onmessage({ data: structuredClone(m) }), 0) };
    this.ready = import(WORKER).then(() => globalThis.self);
  }
  postMessage(m) { this.ready.then((s) => s.onmessage({ data: m })); }
};

const $ = (s) => w.document.querySelector(s);
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));
async function until(fn, what, ms = 8000) {
  const t = Date.now();
  while (Date.now() - t < ms) { if (fn()) return; await tick(20); }
  throw new Error(`timed out: ${what}`);
}
const fire = (el, type, props = {}) => { const e = new w.Event(type, { bubbles: true, cancelable: true }); Object.assign(e, props); el.dispatchEvent(e); };
const file = (name) => new File([readFileSync(`${FIX}${name}`)], name);

await import("../../app/js/main.js");
await until(() => $("#asof .dot"), "prices");
assert.match($("#asof").textContent, /^Dated prices for/);
assert.ok(!$("#pack-buy").hidden && $("#pack-open").hidden, "pack locked without an unlock");

// sample flow
$("[data-sample]").click();
await until(() => !$("#dash").hidden && $(".kpi"), "dashboard");
await until(() => $("#anom").textContent.includes("3 Dec 2026"), "spike flagged");
assert.equal(w.document.querySelectorAll(".kpi").length, 4);
assert.ok($("#chart svg path.line"));
assert.ok(w.document.querySelectorAll("#t-model tbody tr").length >= 4);
assert.ok(w.document.querySelectorAll("#wi-sw li").length >= 3);
assert.match($("#pii").textContent, /No personal-data/);
assert.match($("#t-customer").textContent, /c_[0-9a-f]{10}/, "customers masked by default");

// filters, currency, sliders, chart keys
const before = $(".kpi").textContent;
$("#f-prov").value = "openai"; fire($("#f-prov"), "change");
await until(() => $(".kpi").textContent !== before, "provider filter");
$("#f-cur").value = "INR"; fire($("#f-cur"), "change");
await until(() => $(".kpi").textContent.includes("₹"), "rupees");
assert.equal(JSON.parse(w.localStorage.getItem("lp-settings")).currency, "INR");
$("#wi-hit").value = "80"; fire($("#wi-hit"), "input");
await until(() => $("#wi-hit-l").textContent.includes("80%"), "hit slider");
fire($("#chart svg"), "keydown", { key: "End" });
assert.match($("#chart-read").textContent, /2026/);
$("#f-mask").checked = false; fire($("#f-mask"), "change");
await until(() => $("#t-customer").textContent.includes("cust_0"), "unmask");
$("#f-prov").value = ""; fire($("#f-prov"), "change");

// every export format by drop, then remove + undo
const names = ["openai_usage.json", "anthropic_usage.json", "anthropic_console.csv", "azure_cost_export.csv", "bedrock_cur.csv", "bedrock_invocations.jsonl",
  "vertex_billing.csv", "openrouter_activity.csv", "openrouter_generation.json", "litellm_spendlogs.csv", "langfuse_observations.jsonl", "generic.csv"];
fire($("#drop"), "drop", { dataTransfer: { files: names.map(file) } });
await until(() => w.document.querySelectorAll("#file-list .file.done").length === names.length + 1, "all formats read");
await until(() => $("#dq").textContent.includes("Unpriced models"), "result with all formats");
assert.match($("#pii").textContent, /E-mail/);
assert.match($("#dq").textContent, /Your bill vs list prices on \d+ rows/, "bill vs list reconciliation from billing exports");
w.document.querySelector("#file-list .file button").click();
assert.equal(w.document.querySelectorAll("#file-list .file").length, names.length);
$("#toast button").click();
assert.equal(w.document.querySelectorAll("#file-list .file").length, names.length + 1);

// a bad file
fire($("#drop"), "drop", { dataTransfer: { files: [new File(["x"], "doc.pdf")] } });
await until(() => $("#file-list .file.error"), "bad file");
assert.match($("#file-list .file.error").textContent, /CSV, JSON or JSON Lines/);

// export
$("#ex-h").parentElement.querySelector("button").click();
await until(() => globalThis.downloaded, "csv download");
assert.match(globalThis.downloaded, /ledger-peaks-usage-.*\.csv/);

// restore: bad id, then a good one opens the pack
const pack = await import("../../src/pack/content.mjs");
api.restore = { status: 200, body: { paid: true, unlock: { item: "ledgerpeaks", pid: "pay_TEST123456", exp: 0, sig: "a".repeat(64) } } };
api.pack = { status: 200, body: { ok: true, pack: pack.pack() } };
$("#pid").value = "nope"; fire($("#restore"), "submit");
assert.match($("#pid-err").textContent, /starts with pay_/);
$("#pid").value = "pay_TEST123456"; fire($("#restore"), "submit");
await until(() => $("#pack-doc .notice"), "pack open");
assert.ok($("#pack-buy").hidden);
const comp = w.document.querySelector(".pack-form input");
comp.value = "Acme AI"; fire(comp, "input");
await until(() => $("#pack-doc").textContent.includes("Acme AI"), "pack filled");
assert.ok(!$("#pack-doc").textContent.includes("{{"));
assert.match($("#pack-doc").textContent, /models across/);

// refunded
api.pack = { status: 403, body: { ok: false, refunded: true, error: "This payment was refunded." } };
w.document.querySelector("#pack-open").replaceChildren();
fire(w, "storage", { key: "kalpa-unlock:ledgerpeaks" });
await until(() => $("#pack-open .alert"), "refunded");

// theme
$("#theme").click();
assert.equal(w.document.documentElement.dataset.theme, "dark");

// nothing from a file ever left the page
for (const s of sent) {
  assert.ok(s.url.startsWith("https://kalpalabs.dpdns.org/"), s.url);
  assert.ok(!String(s.body).includes("SECRET PROMPT TEXT") && !String(s.body).includes("cust_0"), `file data sent to ${s.url}`);
}
assert.ok(!w.document.body.textContent.includes("null") && !w.document.body.textContent.includes("[object"), "no stray null or [object] text");
assert.deepEqual(errors, []);
console.log(`dom smoke: OK (${sent.length} requests, all same-site, no file data)`);
process.exit(0);
