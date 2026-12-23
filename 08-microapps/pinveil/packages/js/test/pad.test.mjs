// The built IIFE (dist/pinveil.min.js) in jsdom, driven against the in-memory fake of spec/API.md.
import test from "node:test";
import assert from "node:assert/strict";
import { createFakeApi } from "../../testing/fake-api.mjs";
import { browser, shadow, buttons, slotButton, text, digitLeaks, waitFor, tick, API, tryRequire } from "./helpers.mjs";

async function setup(mode = "shuffle", pin = "4071", extra = {}) {
  const fake = createFakeApi(extra.fake);
  fake.setPin("cust_42", pin);
  let ses = await fake.createSession("cust_42", mode);
  const b = browser(extra.browser);
  const seen = { done: [], change: [], errors: [], restarts: [] };
  const refreshCalls = [];
  const opts = Object.assign({
    session: ses.session, token: ses.token, apiBase: API, fetch: fake.fetch, pairUrl: ses.pair_url,
    onDone: (d) => seen.done.push(plain(d)), onChange: (d) => seen.change.push(plain(d)), onError: (e) => seen.errors.push(e), onRestart: (d) => seen.restarts.push(d),
    refresh: async (why) => { refreshCalls.push(why); ses = await fake.createSession("cust_42", mode); return ses; },
  }, extra.opts || {});
  const ctl = b.w.PinVeil.mount(b.d.getElementById("pad"), opts);
  const root = shadow(b.d);
  return { fake, b, ctl, root, seen, refreshCalls, current: () => ses, close: () => { ctl.destroy(); b.close(); } };
}

// objects made inside jsdom have another realm's prototype; compare plain copies
const plain = (o) => JSON.parse(JSON.stringify(o));
const ready = (t) => waitFor(() => t.ctl.phase === "ready", 2000, "ready");
async function tapDigit(t, digit) {
  const s = t.fake.session(t.current().session);
  let label = +digit;
  if (s.mode === "shift") label = (label + s.k) % 10;
  const before = s.i;
  slotButton(t.root, s.layout.indexOf(String(label))).click();
  await waitFor(() => s.i > before && !t.ctl.busy && (t.ctl.phase === "ready" || t.ctl.phase === "finished"), 2000, "tap");
}
const verify = (t) => t.fake.handle("POST", "/verify", { authorization: "Bearer " + t.fake.secretKey }, JSON.stringify({ session: t.current().session }));

test("shuffle: picture per step, taps by slot, count-only progress, done carries no result", async () => {
  const t = await setup();
  await ready(t);
  const img = t.root.querySelector(".pv-img");
  assert.match(img.getAttribute("src"), /\/pad\?s=ses_[\w-]+&t=[\w-]+&i=0$/);
  assert.equal(img.getAttribute("alt"), "");
  assert.equal(img.getAttribute("aria-hidden"), "true");
  for (const [n, digit] of [..."4071"].entries()) {
    assert.deepEqual(digitLeaks(t.b.d.body), [], "no digit in DOM text or aria");
    await tapDigit(t, digit);
    if (n < 3) assert.match(img.getAttribute("src"), new RegExp("&i=" + (n + 1) + "$"), "new picture for each step");
  }
  assert.equal(t.ctl.phase, "finished");
  assert.deepEqual(t.seen.done, [{ session: t.current().session }]);
  assert.deepEqual(t.seen.change.map((c) => c.count), [0, 1, 2, 3, 4]);
  await tick(50);
  assert.equal(text(t.root, ".pv-sr"), "PIN sent. Please wait.");
  assert.deepEqual(digitLeaks(t.b.d.body), []);
  const v = await verify(t);
  assert.equal(v.body.result, "match");
  // the browser only ever sent slots and step numbers
  const taps = t.fake.calls.filter((c) => c.path === "/tap");
  assert.equal(taps.length, 4);
  for (const c of taps) assert.deepEqual(Object.keys(c.body).sort(), ["i", "s", "slot", "t"]);
  t.close();
});

test("a wrong PIN looks exactly the same in the browser; only /verify knows", async () => {
  const t = await setup();
  await ready(t);
  for (const d of "9999") await tapDigit(t, d);
  assert.deepEqual(t.seen.done, [{ session: t.current().session }]);
  assert.equal((await verify(t)).body.result, "no_match");
  t.close();
});

test("progress is spoken as words; a fast double tap sends one tap", async () => {
  const t = await setup("shuffle", "4071", { fake: { doneDelayMs: 0 } });
  await ready(t);
  const s = t.fake.session(t.current().session);
  const btn = slotButton(t.root, 3);
  btn.click(); btn.click(); btn.click();
  await waitFor(() => s.i === 1 && t.ctl.phase === "ready");
  await tick(40);
  assert.equal(t.fake.calls.filter((c) => c.path === "/tap").length, 1);
  assert.equal(text(t.root, ".pv-sr"), "one of four entered");
  assert.equal(t.root.querySelectorAll(".pv-dot.on").length, 1);
  t.close();
});

test("accessible names say where a key is, never a digit; left-hand and large keys", async () => {
  const t = await setup("shuffle", "4071", { opts: { leftHand: true, largeKeys: true } });
  await ready(t);
  const names = buttons(t.root).map((b) => b.getAttribute("aria-label"));
  assert.equal(names.length, 12);
  assert.equal(new Set(names).size, 12);
  for (const n of names) assert.doesNotMatch(n, /[0-9]/);
  assert.equal(names[0], "Top row, left");
  assert.equal(names[10], "Bottom row, middle");
  assert.equal(buttons(t.root)[9].dataset.fn, "back", "left hand: Back moves bottom-left");
  assert.equal(buttons(t.root)[11].dataset.fn, "clear");
  assert.ok(t.root.querySelector(".pv-stage.large"));
  t.close();
  const r = await setup();
  await ready(r);
  assert.equal(buttons(r.root)[9].dataset.fn, "clear");
  assert.equal(buttons(r.root)[11].dataset.fn, "back");
  r.close();
});

test("one identical buzz per key, only when turned on; reduced motion skips the flash", async () => {
  const off = await setup();
  await ready(off);
  await tapDigit(off, "4");
  assert.deepEqual(off.b.vibrations, []);
  off.close();
  const on = await setup("shuffle", "4071", { opts: { haptics: true }, browser: { reducedMotion: true } });
  await ready(on);
  await tapDigit(on, "4"); await tapDigit(on, "0");
  assert.deepEqual(on.b.vibrations, [12, 12]);
  assert.ok(on.root.host.classList.contains("pv-reduced"));
  assert.ok(!on.root.querySelector(".pv-flash"));
  on.close();
});

test("Earphone Shift: nothing is spoken or tappable until 'my earphones are in'; then only 'add k'", async () => {
  const t = await setup("shift", "5308");
  await waitFor(() => t.ctl.phase === "earphones");
  assert.equal(t.b.spoken.length, 0);
  assert.ok(t.root.querySelector(".pv-stage").hidden, "pad hidden behind the earphone check");
  const confirm = [...t.root.querySelectorAll(".pv-panel button")].find((b) => b.textContent === "My earphones are in");
  confirm.click();
  await ready(t);
  assert.equal(t.b.spoken.length, 1);
  for (const d of "5308") await tapDigit(t, d);
  assert.equal(t.b.spoken.length, 4, "one offset per step, none after the last tap");
  for (const s of t.b.spoken) assert.match(s, /^add [0-9]$/);
  assert.deepEqual(digitLeaks(t.b.d.body), [], "the offset is never written");
  assert.equal((await verify(t)).body.result, "match");
  t.close();
});

test("Phone Veil: QR, match code as a picture, confirm, blank keys, taps from the phone's layout", async () => {
  const t = await setup("veil", "2468");
  await waitFor(() => t.root.querySelector(".pv-qr svg path"));
  assert.equal(t.root.querySelector(".pv-qr").getAttribute("aria-label"), "Pairing code to scan with your phone");
  assert.ok(t.root.querySelector(".pv-stage").hidden);
  const jsqr = tryRequire("jsqr");
  if (jsqr) { // decode our own QR to prove it scans to the pair link
    const svg = t.root.querySelector(".pv-qr svg"), size = +svg.getAttribute("viewBox").split(" ")[2], scale = 4, W = size * scale;
    const px = new Uint8ClampedArray(W * W * 4).fill(255);
    for (const m of svg.querySelector("path").getAttribute("d").matchAll(/M(\d+) (\d+)/g)) {
      for (let y = 0; y < scale; y++) for (let x = 0; x < scale; x++) { const i = ((+m[2] * scale + y) * W + +m[1] * scale + x) * 4; px[i] = px[i + 1] = px[i + 2] = 0; }
    }
    assert.equal(jsqr(px, W, W).data, t.current().pair_url);
  }
  const [, s, p] = /#s=([^&]+)&p=(.+)$/.exec(t.current().pair_url);
  const paired = await t.fake.handle("POST", "/pair", {}, JSON.stringify({ s, p }));
  const sas = paired.body.sas;
  const canvas = await waitFor(() => t.root.querySelector("canvas.pv-sas"), 3000, "match code");
  const words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
  assert.equal(canvas.getAttribute("aria-label"), "Match code: " + [...sas].map((d) => words[d]).join(", "));
  assert.deepEqual(digitLeaks(t.b.d.body), []);
  [...t.root.querySelectorAll(".pv-panel button")].find((b) => b.textContent === "They match").click();
  await waitFor(() => t.ctl.phase === "ready", 4000);
  assert.ok(t.root.querySelector(".pv-stage.blank"));
  assert.equal(t.root.querySelector(".pv-img").getAttribute("src"), null, "no picture: the phone has the labels");
  assert.ok(!t.fake.calls.some((c) => c.path === "/pad"));
  for (const d of "2468") {
    const ph = await t.fake.handle("GET", "/phone?s=" + s + "&q=" + paired.body.phone);
    const sess = t.fake.session(s), before = sess.i;
    slotButton(t.root, ph.body.layout.indexOf(d)).click();
    await waitFor(() => sess.i > before && !t.ctl.busy && t.ctl.phase !== "loading");
  }
  assert.equal(t.ctl.phase, "finished");
  assert.equal((await verify(t)).body.result, "match");
  t.close();
});

test("Phone Veil: 'they don't match' stops the session and says nothing was sent", async () => {
  const t = await setup("veil");
  const [, s, p] = /#s=([^&]+)&p=(.+)$/.exec(t.current().pair_url);
  await t.fake.handle("POST", "/pair", {}, JSON.stringify({ s, p }));
  await waitFor(() => t.root.querySelector("canvas.pv-sas"), 3000);
  [...t.root.querySelectorAll(".pv-panel button")].find((b) => b.textContent === "They don't match").click();
  await waitFor(() => t.ctl.phase === "rejected");
  assert.equal(t.seen.errors[0].code, "pairing_rejected");
  assert.match(text(t.root, ".pv-msg"), /Nothing was sent/);
  assert.equal(t.fake.events.at(-1).type, "pairing.rejected");
  t.close();
});

test("idle: reminder at the first limit, clear (new session) at the second", async () => {
  const t = await setup("shuffle", "4071", { opts: { idleReminderMs: 40, idleClearMs: 150 } });
  await ready(t);
  const first = t.current().session;
  await tapDigit(t, "4");
  await waitFor(() => text(t.root, ".pv-msg") === "Still there? Tap your next number.", 1000, "reminder");
  await waitFor(() => t.refreshCalls.length === 1, 1000, "clear");
  assert.equal(t.refreshCalls[0].reason, "timeout");
  await ready(t);
  assert.notEqual(t.current().session, first);
  assert.match(t.root.querySelector(".pv-img").getAttribute("src"), new RegExp("s=" + t.current().session));
  await waitFor(() => text(t.root, ".pv-sr") === "zero of four entered", 1000, "count reset");
  t.close();
});

test("410 restarts with a fresh session; without refresh() the page is told instead", async () => {
  const t = await setup();
  await ready(t);
  t.fake.expire(t.current().session);
  slotButton(t.root, 0).click();
  await waitFor(() => t.refreshCalls.length === 1);
  assert.equal(t.refreshCalls[0].reason, "expired");
  await ready(t);
  for (const d of "4071") await tapDigit(t, d);
  assert.equal((await verify(t)).body.result, "match");
  t.close();

  const n = await setup("shuffle", "4071", { opts: { refresh: undefined } });
  await ready(n);
  n.fake.expire(n.current().session);
  slotButton(n.root, 0).click();
  await waitFor(() => n.seen.errors.length === 1);
  assert.equal(n.seen.errors[0].status, 410);
  assert.equal(n.ctl.phase, "expired");
  n.close();
});

test("Clear and Back start a fresh entry (the API has no undo)", async () => {
  const t = await setup();
  await ready(t);
  await tapDigit(t, "4");
  t.root.querySelector('[data-fn="clear"]').click();
  await waitFor(() => t.refreshCalls.length === 1);
  assert.equal(t.refreshCalls[0].reason, "clear");
  await ready(t);
  assert.equal(t.ctl.count, 0);
  t.close();
});

test("network failure on a tap: nothing is retried, the entry starts over", async () => {
  const fake = createFakeApi(); fake.setPin("cust_42", "4071");
  let ses = await fake.createSession("cust_42", "shuffle"), broken = false, taps = 0, refreshed = 0;
  const b = browser();
  const ctl = b.w.PinVeil.mount(b.d.getElementById("pad"), {
    session: ses.session, token: ses.token, apiBase: API,
    fetch: (u, i) => { if (/\/tap$/.test(u)) { taps++; if (broken) return Promise.reject(new TypeError("offline")); } return fake.fetch(u, i); },
    refresh: async () => { refreshed++; broken = false; ses = await fake.createSession("cust_42", "shuffle"); return ses; },
  });
  await waitFor(() => ctl.phase === "ready");
  broken = true;
  slotButton(shadow(b.d), 0).click();
  await waitFor(() => refreshed === 1);
  assert.equal(taps, 1, "no retry of a tap");
  ctl.destroy(); b.close();
});

test("refuses secret keys and digit labels; checks apiBase", () => {
  const b = browser();
  const el = b.d.getElementById("pad");
  assert.throws(() => b.w.PinVeil.mount(el, { session: "ses_x", token: "pv_secret_live_abc" }), /secret key/);
  assert.throws(() => b.w.PinVeil.mount(el, { session: "ses_x", token: "tok", labels: { title: "Enter 4 digits" } }), /must not contain digits/);
  assert.throws(() => b.w.PinVeil.mount(el, { session: "ses_x", token: "tok", apiBase: "http://evil.test/api" }), /https/);
  assert.throws(() => b.w.PinVeil.mount(el, { token: "tok" }), /session and token/);
  b.close();
});

test("theme sets --pv-* properties on the host; styles stay in the shadow root", async () => {
  const t = await setup("shuffle", "4071", { opts: { theme: { accent: "#123456", radius: "4px", padBg: "black" } } });
  const host = t.root.host;
  assert.equal(host.style.getPropertyValue("--pv-accent"), "#123456");
  assert.equal(host.style.getPropertyValue("--pv-pad-bg"), "black");
  assert.equal(t.b.d.head.querySelectorAll("style").length, 0, "nothing injected into the page");
  t.close();
});

test("<pin-veil-pad> element fires DOM events", async () => {
  const fake = createFakeApi(); fake.setPin("cust_42", "4071");
  const ses = await fake.createSession("cust_42", "shuffle");
  const b = browser();
  b.w.fetch = fake.fetch;
  const got = [];
  b.d.body.insertAdjacentHTML("beforeend", `<pin-veil-pad id="p" session="${ses.session}" token="${ses.token}" api-base="${API}"></pin-veil-pad>`);
  const el = b.d.getElementById("p");
  el.addEventListener("pinveil-done", (e) => got.push(plain(e.detail)));
  const ctl = await waitFor(() => el.controller && el.controller.phase === "ready" && el.controller);
  const root = el.querySelector(".pinveil-host").shadowRoot;
  for (const d of "4071") { const s = fake.session(ses.session), i = s.i; slotButton(root, s.layout.indexOf(d)).click(); await waitFor(() => s.i > i && !ctl.busy && ctl.phase !== "loading"); }
  await waitFor(() => got.length === 1);
  assert.deepEqual(got[0], { session: ses.session });
  el.remove();
  assert.equal(el.querySelector(".pinveil-host"), null, "removed from the page = destroyed");
  b.close();
});
