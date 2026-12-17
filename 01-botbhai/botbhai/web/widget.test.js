// widget.js on a tiny fake page (no browser needed). Audit 17 Dec 2026 rows 75, 77, T4: the chat page loads only on the
// first tap, the launcher reports open/closed, Escape (here or from inside the chat) closes it, focus moves in and back,
// press feedback exists, and only an https privacy notice is passed on. Run: node web/widget.test.js
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");
const SRC = fs.readFileSync(__dirname + "/widget.js", "utf8");

function page(attrs) {
  const listeners = {}; const winListeners = {}; let focused = null; const body = [];
  function el(tag) {
    const a = {}; const ls = {};
    const e = {
      tag, style: {}, innerHTML: "", id: "", setAttribute: (k, v) => { a[k] = String(v); }, getAttribute: (k) => (k in a ? a[k] : null),
      addEventListener: (t, f) => { (ls[t] = ls[t] || []).push(f); }, fire: (t, ev) => (ls[t] || []).forEach((f) => f(ev || {})),
      focus: () => { focused = e; }, matches: () => true, contentWindow: { frame: true },
    };
    Object.defineProperty(e.style, "cssText", { set: (v) => v.split(";").forEach((d) => { const i = d.indexOf(":"); if (i > 0) e.style[d.slice(0, i).trim()] = d.slice(i + 1).trim(); }) });
    Object.defineProperty(e, "src", { get: () => a.src || "", set: (v) => { a.src = v; } });
    return e;
  }
  const script = el("script"); Object.entries(attrs).forEach(([k, v]) => script.setAttribute(k, v));
  script.src = "https://bot.example/widget.js";
  const document = { currentScript: script, createElement: el, body: { appendChild: (x) => body.push(x) },
    addEventListener: (t, f) => { (listeners[t] = listeners[t] || []).push(f); } };
  const window = { matchMedia: () => ({ matches: false }), addEventListener: (t, f) => { (winListeners[t] = winListeners[t] || []).push(f); } };
  vm.runInNewContext(SRC, { document, window, URL, encodeURIComponent, String });
  const [frame, btn] = body;
  return { frame, btn, focused: () => focused, key: (k) => (listeners.keydown || []).forEach((f) => f({ key: k })),
    message: (ev) => (winListeners.message || []).forEach((f) => f(ev)) };
}

const p = page({ "data-client": "11111111-2222-3333-4444-555555555555", "data-niche": "salon", "data-privacy": "https://glow.example/privacy" });
assert.strictEqual(p.frame.getAttribute("src"), null, "nothing downloads before the first tap");
assert.strictEqual(p.btn.getAttribute("aria-expanded"), "false");
assert.strictEqual(p.btn.getAttribute("aria-controls"), p.frame.id);
p.btn.onclick();
assert.ok(p.frame.src.startsWith("https://bot.example/index.html?embed=1&client=11111111"), "first tap loads the chat");
assert.ok(p.frame.src.includes("&privacy=https%3A%2F%2Fglow.example%2Fprivacy"), "client's privacy notice passed on");
assert.strictEqual(p.frame.style.display, "block"); assert.strictEqual(p.btn.getAttribute("aria-expanded"), "true");
assert.strictEqual(p.btn.getAttribute("aria-label"), "Close chat"); assert.strictEqual(p.focused(), p.frame, "focus moves into the chat");
const firstSrc = p.frame.src;
p.key("Escape");
assert.strictEqual(p.frame.style.display, "none"); assert.strictEqual(p.btn.getAttribute("aria-expanded"), "false");
assert.strictEqual(p.focused(), p.btn, "focus returns to the launcher");
p.btn.onclick(); assert.strictEqual(p.frame.src, firstSrc, "re-opening does not reload the chat");
p.message({ origin: "https://evil.example", source: p.frame.contentWindow, data: { botbhai: "close" } });
assert.strictEqual(p.frame.style.display, "block", "a message from another site is ignored");
p.message({ origin: "https://bot.example", source: p.frame.contentWindow, data: { botbhai: "close" } });
assert.strictEqual(p.frame.style.display, "none", "Escape inside the chat closes it");
p.btn.fire("pointerdown"); assert.strictEqual(p.btn.style.transform, "scale(.92)", "press feedback");
p.btn.fire("pointerup"); assert.strictEqual(p.btn.style.transform, "");

const q = page({ "data-client": "11111111-2222-3333-4444-555555555555", "data-privacy": "javascript:alert(1)" });
q.btn.onclick(); assert.ok(!q.frame.src.includes("privacy="), "a non-https privacy address is dropped");
console.log("widget tests passed");
