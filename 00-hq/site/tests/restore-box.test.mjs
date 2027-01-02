// A633: the "paste your payment ID" box on the pages a buyer returns to. The server is faked; no network.
// Run: node --test 00-hq/site/tests/restore-box.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import CATALOG from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { PID as SERVER_PID } from "../netlify/functions/_apps/sales.mjs";

const site = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const SRC = site("restore-box.js");
const m = { exports: {} };
new Function("module", SRC)(m);
const { tidy, bringBack, keep, PID, WORDS } = m.exports;
const PAGES = { "agent-team/download/index.html": ["agentteam-setup", "agentteam"], "map-story/download/index.html": ["storypack", "mapstory", "chartstory", "mapstory-pro"], "map-story/order/index.html": ["mapstory-video"] };
const UNLOCK = (item) => ({ item, pid: "pay_ABC1234567", exp: 0, sig: "s".repeat(64) });
// A stand-in for /apps/api/restore: one payment, bought as `bought`.
const server = (bought, { status = 200 } = {}) => { const calls = []; return { calls, post: async (url, body) => { calls.push({ url, body });
  if (body.unlocks !== bought) return { status: 409, body: { error: "That payment was not for this app. Questions? Write to us with your payment ID." } };
  return status === 200 ? { status: 200, body: { paid: true, unlock: UNLOCK(bought) } } : { status, body: { error: "This payment was refunded, so the unlock has ended." } }; } }; };

test("a payment ID pasted from an email is cleaned, and the box accepts exactly what the server accepts", () => {
  assert.equal(tidy("  pay_ABC 1234567\n"), "pay_ABC1234567");
  assert.equal(PID.source, SERVER_PID.source);
  for (const bad of ["", "ABC1234567", "pay_", "order_ABC1234567", "pay_ABC<script>"]) assert.ok(!PID.test(tidy(bad)), bad);
});

test("it finds the purchase whichever offer was bought, without the buyer choosing a checkout page", async () => {
  for (const [, unlocks] of Object.entries(PAGES)) for (const bought of unlocks) {
    const s = server(bought), r = await bringBack("pay_ABC1234567", unlocks, s.post);
    assert.equal(r.ok, true); assert.equal(r.unlock.item, bought);
    assert.ok(s.calls.every((c) => c.url === "/apps/api/restore" && c.body.payment_id === "pay_ABC1234567"));
    assert.ok(s.calls.length <= unlocks.length);
  }
});

test("a payment for something else, a refund, or a reply without a signed record is never treated as found", async () => {
  const other = await bringBack("pay_ABC1234567", PAGES["agent-team/download/index.html"], server("tlb").post);
  assert.equal(other.ok, false); assert.match(other.message, /not for this app/);
  const s = server("agentteam", { status: 410 }), refunded = await bringBack("pay_ABC1234567", ["agentteam-setup", "agentteam"], s.post);
  assert.equal(refunded.ok, false); assert.match(refunded.message, /refunded/);
  const half = await bringBack("pay_ABC1234567", ["agentteam"], async () => ({ status: 200, body: { paid: true, unlock: { item: "agentteam" } } }));
  assert.equal(half.ok, false);
  const stop = server("x"); stop.post = async (u, b) => { stop.calls.push(b); return { status: 502, body: { error: "We could not reach Razorpay just now." } }; };
  assert.equal((await bringBack("pay_ABC1234567", ["a", "b", "c"], stop.post)).status, 502);
  assert.equal(stop.calls.length, 1, "a failure that is not 'wrong app' is not asked three times");
});

test("each return page has the box, asks for what that page can open, and loads the script and its styles", () => {
  const names = new Set(Object.values(CATALOG.items).map((i) => i.unlocks));
  for (const [page, unlocks] of Object.entries(PAGES)) {
    const html = site(page);
    assert.equal((html.match(/id="restoreBox"/g) || []).length, 1, page);
    assert.match(html, new RegExp(`data-unlocks="${unlocks.join(",")}"`), page);
    for (const u of unlocks) assert.ok(names.has(u), `${u} is a real purchase name`);
    assert.match(html, /<label for="rbPid">/); assert.match(html, /id="rbGo" type="button"/); assert.match(html, /id="rbMsg" role="status" aria-live="polite"/);
    assert.match(html, /<link rel="stylesheet" href="\/restore-box\.css">/); assert.match(html, /<script src="\/restore-box\.js" defer><\/script>/);
    assert.ok(!/<form[^>]*id="restoreBox"/.test(html), "not a form: nothing is posted by the browser itself");
  }
});

test("video order page: the box is one folded line above the form, closed in the page itself, with every word it had", () => {
  const html = site("map-story/order/index.html"), at = (s) => { const i = html.indexOf(s); assert.ok(i > 0, s); return i; };
  const fold = at('<details class="restore-fold" id="paidFold">'), end = html.indexOf("</details>", fold);
  assert.ok(fold > at('<section id="brief">') && end < at('<form id="bf"'), "inside the brief step, above its form");
  assert.match(html.slice(fold, end), /<summary>Already paid\? Bring back your order<\/summary>\s*<div class="restore-box" id="restoreBox"/);
  for (const words of ["Paid, and this page lost it?", "Paste your payment ID to bring back your video order", "It is in your receipt email and starts with pay_ (Razorpay), pp_ (PayPal) or dd_ (Dodo). This works on any phone or browser.", "Bring back my purchase"]) assert.ok(html.slice(fold, end).includes(words), words);
});

test("nothing that was on the pages before is gone: the older ways to restore are still there", () => {
  assert.match(site("agent-team/download/index.html"), /href="\/apps\/pay\/agentteam-setup-in\/">Restore with setup call \(₹\)/);
  assert.match(site("map-story/download/index.html"), /href="\/apps\/pay\/storypack-in\/">Restore both skills/);
  assert.match(site("map-story/order/index.html"), /Paid already on another phone\? Restore it on the payment page/);
});

test("the script talks only to this site, keeps only the signed record, and follows the pages' no-inline rule", () => {
  assert.equal((SRC.match(/fetch\(/g) || []).length, 1); assert.match(SRC, /post\("\/apps\/api\/restore"/);
  assert.ok(!/https?:\/\//.test(SRC.replace(/\/\*[\s\S]*?\*\//g, "")), "no outside address");
  assert.equal((SRC.match(/\.setItem\(/g) || []).length, 1); assert.match(SRC, /"kalpa-unlock:" \+ unlock\.item/);
  assert.ok(!/innerHTML|document\.write|eval\(/.test(SRC));
  for (const page of Object.keys(PAGES)) assert.ok(!/<script(?![^>]*\bsrc=)[^>]*>|style="/.test(site(page).split('id="restoreBox"')[1].split("</div>")[0]), page);
  for (const w of Object.values(WORDS)) assert.ok(!/—|–/.test(w));
});

// Browser stores a buyer can really have: a working one, one that refuses (private window, full), one that quietly keeps nothing.
const STORES = {
  ok: (saved) => ({ setItem: (k, v) => { saved[k] = v; }, getItem: (k) => saved[k] ?? null }),
  refuses: () => ({ setItem: () => { throw new Error("QuotaExceededError"); }, getItem: () => null }),
  forgets: () => ({ setItem: () => {}, getItem: () => null }),
};

test("the purchase counts as saved only when it can be read back", () => {
  const saved = {}; assert.equal(keep(STORES.ok(saved), UNLOCK("agentteam")), true); assert.ok(saved["kalpa-unlock:agentteam"]);
  assert.equal(keep(STORES.refuses(), UNLOCK("agentteam")), false);
  assert.equal(keep(STORES.forgets(), UNLOCK("agentteam")), false);
});

// The page wiring on a stand-in page. opens: the page's own script takes the record handed over when the browser will not save.
function page(bought, { online = true, store = "ok", opens = false } = {}) {
  const mk = () => ({ value: "", textContent: "", className: "", disabled: false, attrs: {}, on: {}, focused: 0,
    getAttribute(k) { return this.attrs[k] ?? null; }, setAttribute(k, v) { this.attrs[k] = v; }, removeAttribute(k) { delete this.attrs[k]; },
    addEventListener(k, f) { this.on[k] = f; }, focus() { this.focused++; } });
  const els = { restoreBox: mk(), rbPid: mk(), rbGo: mk(), rbMsg: mk() };
  els.restoreBox.attrs = { "data-unlocks": "agentteam-setup,agentteam", "data-support": "help@example.com" }; els.rbGo.textContent = "Bring back my purchase";
  const saved = {}, state = { reloads: 0, calls: 0, events: [], moved: null };
  const section = { parentNode: { insertBefore: (el, before) => { state.moved = [el, before]; } } }; els.restoreBox.closest = (sel) => (sel === "section" ? section : null);
  class Ev { constructor(type, o) { this.type = type; this.detail = o.detail; this.cancelable = o.cancelable; this.taken = false; } preventDefault() { this.taken = true; } }
  const dispatchEvent = (e) => { state.events.push(e); if (opens) e.preventDefault(); return !e.taken; };
  const fetchFn = async (url, init) => { state.calls++; const b = JSON.parse(init.body);
    if (bought === "down") throw new Error("offline");
    const ok = b.unlocks === bought; return { status: ok ? 200 : 409, json: async () => (ok ? { paid: true, unlock: UNLOCK(bought) } : { error: "That payment was not for this app." }) }; };
  new Function("document", "fetch", "localStorage", "location", "navigator", "AbortSignal", "module", "CustomEvent", SRC)(
    { getElementById: (id) => els[id] || null, dispatchEvent }, fetchFn, STORES[store](saved), { reload: () => { state.reloads++; } }, { onLine: online }, {}, undefined, Ev);
  return { els, saved, state, section, tap: async () => { els.rbGo.on.click(); await new Promise((r) => setTimeout(r, 5)); } };
}

test("on the page: a good ID saves the purchase the way the checkout does and reloads; a bad one says why and asks nobody", async () => {
  const p = page("agentteam"); p.els.rbPid.value = " pay_ABC1234567 "; await p.tap();
  assert.equal(JSON.parse(p.saved["kalpa-unlock:agentteam"]).sig.length, 64); assert.equal(p.state.reloads, 1);
  const q = page("agentteam"); q.els.rbPid.value = "12345"; await q.tap();
  assert.equal(q.state.calls, 0); assert.equal(q.els.rbPid.attrs["aria-invalid"], "true"); assert.equal(q.els.rbMsg.textContent, WORDS.shape); assert.equal(q.state.reloads, 0);
});

test("on the page: a failed check gives the button back and says the payment is safe", async () => {
  const p = page("down"); p.els.rbPid.value = "pay_ABC1234567"; await p.tap();
  assert.equal(p.els.rbGo.disabled, false); assert.equal(p.els.rbGo.textContent, "Bring back my purchase");
  assert.match(p.els.rbMsg.textContent, /Your payment is safe.*help@example\.com/); assert.equal(Object.keys(p.saved).length, 0);
  const off = page("agentteam", { online: false }); off.els.rbPid.value = "pay_ABC1234567"; await off.tap();
  assert.equal(off.state.calls, 0); assert.equal(off.els.rbMsg.textContent, WORDS.offline);
  const wrong = page("tlb"); wrong.els.rbPid.value = "pay_ABC1234567"; await wrong.tap();
  assert.match(wrong.els.rbMsg.textContent, /not for this app/); assert.equal(wrong.state.reloads, 0);
});

test("on the page: when the browser cannot save, the purchase opens right here, with no reload, and the buyer is told why", async () => {
  for (const store of ["refuses", "forgets"]) {
    const p = page("agentteam", { store, opens: true }); p.els.rbPid.value = "pay_ABC1234567"; await p.tap();
    assert.equal(p.state.reloads, 0, store); assert.equal(p.state.events.length, 1, store);
    const e = p.state.events[0]; assert.deepEqual([e.type, e.cancelable, e.detail], ["kalpa:restored", true, UNLOCK("agentteam")]);
    assert.equal(p.els.rbMsg.textContent, WORDS.kept); assert.doesNotMatch(p.els.rbMsg.className, /err/);
    assert.match(WORDS.kept, /payment is safe.*open.*did not save.*private window.*before you close or reload.*same payment ID/);
    assert.deepEqual(p.state.moved, [p.els.rbMsg, p.section], "the box's own card may be hidden now, so its message moves out in front of it");
    assert.equal(p.els.rbMsg.focused, 1); assert.equal(p.els.rbGo.disabled, false, store); assert.equal(p.els.rbGo.textContent, "Bring back my purchase");
  }
});

test("on the page: when the browser cannot save and the page cannot open it either, it says so and does not reload into the same empty box", async () => {
  for (const store of ["refuses", "forgets"]) {
    const p = page("agentteam", { store }); p.els.rbPid.value = "pay_ABC1234567"; await p.tap();
    assert.equal(p.state.reloads, 0, store); assert.equal(p.els.rbGo.disabled, false, store); assert.equal(p.els.rbGo.textContent, "Bring back my purchase");
    assert.match(p.els.rbMsg.textContent, /found your payment.*would not save it.*help@example\.com/); assert.match(p.els.rbMsg.className, /err/);
    assert.equal(p.state.moved, null);
  }
  assert.match(SRC, /store = localStorage; \} catch/, "a browser that throws on reading its storage is caught too");
});

test("each page's own script takes the record only for what that page sells", () => {
  assert.match(site("agent-team/at-download.js"), /addEventListener\("kalpa:restored"/); assert.match(site("map-story/ms.js"), /addEventListener\("kalpa:restored"/);
  for (const [page, unlocks] of Object.entries(PAGES)) {
    const src = site(page.startsWith("agent") ? "agent-team/at-download.js" : "map-story/ms.js");
    for (const u of unlocks) assert.ok(src.includes(`"${u}"`), `${page} names ${u}`);
  }
});
