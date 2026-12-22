// Loads a PinVeil page into jsdom with its own scripts (src/ and vendor/), a fake API behind window.fetch, and the
// small browser bits jsdom lacks (matchMedia, speech, passkeys). Network use other than the fake API throws.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");
const { webcrypto } = require("node:crypto");
const { createFake } = require("./fake-api.js");

const ROOT = path.resolve(__dirname, "..");
const read = (f) => fs.readFileSync(path.join(ROOT, f), "utf8");
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));
async function until(fn, what, ms = 4000) {
  const end = Date.now() + ms;
  for (;;) { const v = fn(); if (v) return v; if (Date.now() > end) throw new Error("timed out waiting for " + what); await tick(20); }
}

function load(file, opts = {}) {
  const fake = opts.fake || createFake(opts.fakeOpts);
  const url = "https://pinveil.test/" + file.replace(/index\.html$/, "").replace(/\.html$/, "") + (opts.hash || "");
  const dom = new JSDOM(read(file), { url, runScripts: "outside-only", pretendToBeVisual: true });
  const w = dom.window;
  Object.defineProperty(w, "crypto", { value: webcrypto });
  Object.defineProperty(w, "isSecureContext", { value: true });
  w.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
  w.fetch = (u, init) => fake.fetch(u, init);
  w.spoken = [];
  w.speechSynthesis = { cancel() {}, speak(u) { w.spoken.push(u.text); } };
  w.SpeechSynthesisUtterance = function (t) { this.text = t; };
  if (opts.passkeys) {
    w.PublicKeyCredential = function () {};
    const cred = (kind) => ({ id: "cred_" + kind, rawId: new Uint8Array([1, 2, 3]).buffer, type: "public-key", toJSON() { return { id: this.id, rawId: "AQID", type: "public-key", response: { clientDataJSON: "e30" } }; } });
    Object.defineProperty(w.navigator, "credentials", { value: { create: async (o) => { w.lastCreate = o; return cred("new"); }, get: async (o) => { w.lastGet = o; return cred("old"); } } });
  }
  if (opts.before) opts.before(w, fake);
  const dir = path.posix.dirname(file);
  const scripts = [...w.document.querySelectorAll("script[src]")].map((s) => s.getAttribute("src"))
    .map((s) => path.posix.normalize(path.posix.join(dir, s))).filter((s) => /^(src|vendor)\//.test(s));
  for (const s of scripts) w.eval(read(s));
  return { w, d: w.document, fake, $: (id) => w.document.getElementById(id), close: () => w.close() };
}

// Make the pad's server picture "load" (jsdom doesn't fetch images).
async function padReady(d, step = 0) {
  const img = await until(() => { const i = d.querySelector("#device img.digits"), f = d.querySelector("#device .face");
    return i && f && f.classList.contains("loading") && new RegExp("[?&]i=" + step + "(&|$)").test(i.getAttribute("src") || "") && i; }, "pad picture " + step);
  img.dispatchEvent(new d.defaultView.Event("load"));
  await until(() => d.querySelector("#device .key[data-slot]:not([disabled])"), "keys enabled");
}

// Tap the key that currently shows `digit` (the fake API tells the test the layout; the page never knows it).
async function tapDigit(t, digit) {
  const ses = [...t.fake.state.sessions.values()].pop();
  const i = ses.taps.length, lay = ses.lays[i], k = ses.shifts ? ses.shifts[i] : 0;
  const want = String((Number(digit) + k) % 10);
  const slot = lay.indexOf(want);
  const key = await until(() => { const k = t.d.querySelector(`#device .key[data-slot="${slot}"]`); return k && !k.disabled && k; }, "key " + slot + " enabled");
  key.click();
  await until(() => ses.taps.length === i + 1, "tap " + (i + 1));
  if (ses.taps.length < ses.len && ses.mode !== "veil") await padReady(t.d, ses.taps.length);
}

module.exports = { ROOT, read, tick, until, load, padReady, tapDigit, createFake };
