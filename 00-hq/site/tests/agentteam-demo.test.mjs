// Agent Team Template product-page demo in a tiny fake DOM (no browser needed): it renders, Approve waits 5 s with Undo,
// Send back needs a note, Run the team now leaves a new draft and a notice. The Playwright test (test_agentteam_demo.py)
// plays the same in Chromium at 390 px. node --test 00-hq/site/tests/agentteam-demo.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

class N {
  constructor(tag, text = "") { this.tagName = tag; this.kids = []; this.attrs = {}; this.on = {}; this.style = {}; this._t = text; this.disabled = false; this.value = ""; }
  appendChild(c) { if (c.tagName === "#frag") { c.kids.forEach((k) => this.appendChild(k)); c.kids = []; return c; } this.kids.push(c); c.parentNode = this; return c; }
  removeChild(c) { this.kids = this.kids.filter((k) => k !== c); c.parentNode = null; }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  replaceChildren(f) { this.kids = []; if (f) this.appendChild(f); }
  setAttribute(k, v) { this.attrs[k] = String(v); } getAttribute(k) { return this.attrs[k] ?? null; }
  addEventListener(t, fn) { (this.on[t] = this.on[t] || []).push(fn); }
  click() { if (!this.disabled) (this.on.click || []).forEach((f) => f({ currentTarget: this })); }
  set textContent(v) { this.kids = []; this._t = String(v); } get textContent() { return this._t + this.kids.map((k) => k.textContent).join(""); }
  set className(v) { this.attrs.class = v; }
  get childNodes() { return this.kids; }
  contains(n) { return this.all().includes(n); }
  all() { return [this, ...this.kids.flatMap((k) => k.all())]; }
  querySelector(s) { return this.all().find((n) => (n.attrs.class || "").split(" ").includes(s.replace(".", ""))) || null; }
  querySelectorAll(s) { return this.all().filter((n) => n.tagName === s); }
  showModal() { this.open = true; } close() { (this.on.close || []).forEach((f) => f()); }
  focus() {}
}

function load() {
  const body = new N("body"), demo = new N("div");
  const timers = [];
  const document = { body, hidden: false, activeElement: null, getElementById: (id) => (id === "at-demo" ? demo : null),
    createElement: (t) => new N(t), createTextNode: (t) => new N("#text", t), createDocumentFragment: () => new N("#frag") };
  const window = { matchMedia: () => ({ matches: false }) };
  const ctx = vm.createContext({ window, document, Date, Math, String, Array, setTimeout: (f, ms) => timers.push([f, ms]), clearTimeout() {}, setInterval: (f, ms) => timers.push([f, ms, true]), clearInterval() {} });
  vm.runInContext(readFileSync(new URL("../agent-team/at-demo.js", import.meta.url), "utf8"), ctx);
  const button = (name) => demo.all().concat(body.all()).find((n) => n.tagName === "button" && (n.attrs["aria-label"] === name || n.textContent === name));
  const fire = (ms) => { for (const [f, d, every] of [...timers]) if (d === ms) { if (!every) timers.splice(timers.findIndex((t) => t[0] === f), 1); f(); } };
  return { demo, body, button, fire, timers };
}

test("renders the sample team with an honest $0.00 cost and four columns", () => {
  const { demo } = load();
  const text = demo.textContent;
  for (const s of ["Waiting for you (2)", "In the queue (2)", "Approved (1)", "Stopped (1)", "$0.00", "Free-model use today", "Audit log"]) assert.ok(text.includes(s), s);
});

test("approve waits 5 seconds with Undo; undo keeps it waiting; then it moves to Approved", () => {
  const { demo, button, fire } = load();
  button("Approve T0014").click();
  assert.equal(button("Approve T0014").disabled, true);
  button("Undo").click();
  fire(5000);
  assert.ok(demo.textContent.includes("Waiting for you (2)"), "undo kept it waiting");
  button("Approve T0014").click();
  fire(5000);
  assert.ok(demo.textContent.includes("Approved (2)"));
});

test("send back needs a note, then goes to the queue with it", () => {
  const { demo, body, button } = load();
  button("Send T0013 back").click();
  const dialog = body.all().find((n) => n.tagName === "dialog");
  const ok = dialog.all().find((n) => n.tagName === "button" && n.textContent === "Send back");
  ok.click();
  assert.ok(dialog.textContent.includes("Say what to change"));
  assert.ok(demo.textContent.includes("In the queue (2)"), "an empty note changed nothing");
  dialog.all().find((n) => n.tagName === "textarea").value = "Shorter please";
  ok.click();
  assert.ok(demo.textContent.includes("Your note: Shorter please"));
  assert.ok(demo.textContent.includes("In the queue (3)"));
});

test("run the team now drafts the P0 task, checks it and sends a notice", () => {
  const { demo, button, fire } = load();
  button("Run the team now").click();
  assert.ok(demo.textContent.includes("a run is working"));
  for (let i = 0; i < 4; i++) fire(1400);
  assert.ok(demo.textContent.includes("Draft ready for you: T0015"));
  assert.ok(button("Approve T0015"), "T0015 now waits for review");
});
