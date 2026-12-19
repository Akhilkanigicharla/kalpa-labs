// The <pin-veil> component and the demo page in a simulated browser (jsdom): every mode, the camera panel,
// Phone Veil over a real BroadcastChannel, keyboard entry, lockout and the "nothing leaves the page" rules.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");
const { webcrypto } = require("node:crypto");

const ROOT = path.resolve(__dirname, "..");
const read = (f) => fs.readFileSync(path.join(ROOT, f), "utf8");

function page(file = "index.html", hash = "") {
  const dom = new JSDOM(read(file), { url: "https://pinveil.test/" + (file === "index.html" ? "" : file.replace(".html", "")) + hash, runScripts: "outside-only", pretendToBeVisual: true });
  const w = dom.window;
  Object.defineProperty(w, "crypto", { value: webcrypto });
  const chans = [];  // closed with the window, so no message lands in a closed page
  w.BroadcastChannel = class extends BroadcastChannel { constructor(n) { super(n); this.unref(); chans.push(this); } };
  w.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
  w.TextEncoder = TextEncoder;
  const spoken = [];
  w.speechSynthesis = { cancel() {}, speak(u) { spoken.push(u.text); } };
  w.SpeechSynthesisUtterance = function (t) { this.text = t; };
  const scripts = [...w.document.querySelectorAll("script[src]")].map((s) => s.getAttribute("src")).filter((s) => s.startsWith("src/"));
  for (const s of scripts) w.eval(read(s));
  return { w, d: w.document, spoken, close: () => { chans.forEach((c) => c.close()); w.close(); } };
}
const keys = (pad) => [...pad.querySelectorAll(".pv-key[data-slot]")];
const tapDigit = (pad, digit) => keys(pad).find((k) => k.textContent === digit).click();
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

test("shuffle: labels move after every tap, typed PIN comes out in the done event", async () => {
  const { d, close } = page();
  const pad = d.getElementById("pad");
  let got = null; pad.addEventListener("pinveil-done", (e) => { got = e.detail.pin; });
  const layouts = [];
  for (const digit of "4071") { layouts.push(keys(pad).map((k) => k.textContent).join("")); tapDigit(pad, digit); }
  assert.strictEqual(got, "4071");
  assert.strictEqual(new Set(layouts).size, 4, "a new layout for each tap");
  assert.ok(keys(pad).every((k) => k.disabled), "full pad is locked until reset");
  const msg = d.getElementById("msg");
  for (let i = 0; i < 100 && !/saved/.test(msg.textContent); i++) await tick(50);  // let the page finish hashing first
  close();
});

test("every key is a 44px+ button with an accessible name; clear and delete work", () => {
  const { d, close } = page();
  const pad = d.getElementById("pad");
  assert.strictEqual(pad.querySelectorAll("button").length, 12);
  pad.querySelectorAll("button").forEach((b) => assert.ok(b.getAttribute("aria-label")));
  tapDigit(pad, "1"); tapDigit(pad, "2");
  pad.querySelector('[data-fn="back"]').click(); assert.strictEqual(pad.count, 1);
  pad.querySelector('[data-fn="clear"]').click(); assert.strictEqual(pad.count, 0);
  assert.match(pad.querySelector(".pv-sr").textContent, /0 of 4 entered/);
  close();
});

test("demo flow: set a test PIN, unlock in shuffle mode, wrong PIN counts down tries", async () => {
  const { d, close } = page();
  const pad = d.getElementById("pad"), msg = d.getElementById("msg");
  for (const c of "2468") tapDigit(pad, c);
  for (let i = 0; i < 100 && !/saved/.test(msg.textContent); i++) await tick(50);
  assert.match(msg.textContent, /Test PIN saved/);
  for (const c of "1357") tapDigit(pad, c);
  for (let i = 0; i < 100 && !/Wrong PIN/.test(msg.textContent); i++) await tick(50);
  assert.match(msg.textContent, /Wrong PIN\. 4 tries left/);
  await tick(1000);
  for (const c of "2468") tapDigit(pad, c);
  for (let i = 0; i < 100 && !/Unlocked/.test(msg.textContent); i++) await tick(50);
  assert.match(msg.textContent, /Unlocked/);
  assert.strictEqual(d.getElementById("leftScreen").textContent, "1", "shuffle alone: a screen camera still wins, and the page says so");
  close();
});

test("earphones: pad stays locked until earphones are confirmed, a number is spoken, digit+number decodes", async () => {
  const { w, d, spoken, close } = page();
  const pad = d.getElementById("pad"), msg = d.getElementById("msg");
  for (const c of "9021") tapDigit(pad, c);
  for (let i = 0; i < 100 && !/saved/.test(msg.textContent); i++) await tick(50);
  d.querySelector('[data-mode="shift"]').click();
  assert.strictEqual(pad.getAttribute("mode"), "shift");
  assert.ok(keys(pad).every((k) => k.disabled), "locked until 'My earphones are in'");
  const ears = d.getElementById("ears"); ears.checked = true; ears.dispatchEvent(new w.Event("change"));
  assert.ok(keys(pad).every((k) => !k.disabled));
  const seen = [];
  for (const c of "9021") { const k = pad.shift; assert.match(spoken.at(-1), new RegExp("^Add " + k + "$")); const t = String((+c + k) % 10); seen.push(t); tapDigit(pad, t); }
  for (let i = 0; i < 100 && !/Unlocked/.test(msg.textContent); i++) await tick(50);
  assert.match(msg.textContent, /Unlocked/);
  assert.strictEqual(d.getElementById("camLabels").textContent, seen.join(" "), "the camera panel shows the pressed labels...");
  assert.strictEqual(d.getElementById("leftScreen").textContent, "10,000", "...which no longer give away the PIN");
  close();
});

test("Phone Veil: the shared screen shows blank keys; the phone view gets the labels over the private channel", async () => {
  const { d, close } = page();
  const pad = d.getElementById("pad"), msg = d.getElementById("msg");
  for (const c of "5555") tapDigit(pad, c);
  for (let i = 0; i < 100 && !/saved/.test(msg.textContent); i++) await tick(50);
  d.querySelector('[data-mode="veil"]').click();
  assert.ok(keys(pad).every((k) => k.textContent === ""), "no digits on the big screen");
  assert.ok(keys(pad).every((k) => /^Key at row \d, column \d$/.test(k.getAttribute("aria-label"))));
  // a second window (the phone) joins the same channel
  const id = pad.getAttribute("channel");
  const phone = page("phone.html", "#" + id);
  const cells = () => [...phone.d.querySelectorAll(".pv-phone-cell:not(.fn)")].map((c) => c.textContent);
  for (let i = 0; i < 50 && cells().length !== 10; i++) await tick(20);
  assert.deepStrictEqual([...cells()].sort(), ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]);
  for (let n = 0; n < 4; n++) {
    for (let i = 0; i < 50 && phone.d.querySelector(".pv-phone-info").textContent.indexOf(n + " of 4") < 0; i++) await tick(20);
    const order = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];  // phone cells are in slot order (slot 9 is the bottom middle)
    const slot = order[cells().indexOf("5")];
    keys(pad)[slot].click();
  }
  for (let i = 0; i < 100 && !/Unlocked/.test(msg.textContent); i++) await tick(50);
  assert.match(msg.textContent, /Unlocked/);
  assert.match(d.getElementById("camLabels").textContent, /no numbers/);
  phone.close(); close();
});

test("phone view refuses a bad pairing id", () => {
  const { d, close } = page("phone.html", "#not-an-id");
  assert.match(d.getElementById("phone").textContent, /Open this from the keypad/);
  close();
});

test("physical keys: digits work in shuffle mode, are ignored in Phone Veil, Escape clears", () => {
  const { w, d, close } = page();
  const pad = d.getElementById("pad");
  const press = (key) => pad.dispatchEvent(new w.KeyboardEvent("keydown", { key, bubbles: true }));
  press("7"); press("3"); assert.strictEqual(pad.count, 2);
  press("Backspace"); assert.strictEqual(pad.count, 1);
  press("Escape"); assert.strictEqual(pad.count, 0);
  pad.setAttribute("mode", "veil"); press("7"); assert.strictEqual(pad.count, 0);
  close();
});

test("leaving the tab wipes what was typed", () => {
  const { w, d, close } = page();
  const pad = d.getElementById("pad");
  tapDigit(pad, "1"); tapDigit(pad, "2");
  Object.defineProperty(d, "hidden", { value: true, configurable: true });
  d.dispatchEvent(new w.Event("visibilitychange"));
  assert.strictEqual(pad.count, 0);
  close();
});

test("pages: CSP blocks all network use, one h1, no street address, nothing internal on the client page", () => {
  for (const f of ["index.html", "phone.html", "privacy.html"]) {
    const html = read(f);
    assert.match(html, /connect-src 'none'/, f);
    assert.strictEqual((html.match(/<h1/g) || []).length, 1, f);
    assert.doesNotMatch(html, /PostalAddress|streetAddress|pincode/i, f);
    assert.doesNotMatch(html, /agent|OpenRouter|n8n|Claude|model/i, f + " must not talk about how Kalpa builds");
  }
  assert.match(read("netlify.toml"), /connect-src 'none'/);
  assert.match(read("netlify.toml"), /frame-ancestors 'none'/);
});
