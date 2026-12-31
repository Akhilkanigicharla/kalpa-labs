// The studio's real page and built bundle in jsdom, with the browser parts jsdom lacks faked. Shared by the studio.*.test.js files.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { JSDOM } from "jsdom";
import { fakeCtx } from "./helpers.js";
import { bucket, norm } from "../src/trip/places.js";

const SITE = fileURLToPath(new URL("../../../../00-hq/site/", import.meta.url));
export const HTML = readFileSync(SITE + "map-story/index.html", "utf8");
const BUNDLE = readFileSync(SITE + "map-story/studio.js", "utf8");
const WORLD = readFileSync(SITE + "map-story/data/world-v1.json", "utf8");
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));
export async function until(fn, ms = 4000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) { const v = fn(); if (v) return v; await wait(15); }
  throw new Error("timed out waiting for " + fn);
}

export function open({ unlock = null, encoder = false, live = {}, places = null } = {}) {
  const dom = new JSDOM(HTML, { url: "https://kalpalabs.dpdns.org/map-story/", runScripts: "outside-only", pretendToBeVisual: true });
  const w = dom.window, calls = [];
  w.HTMLCanvasElement.prototype.getContext = function () { return this.__ctx || (this.__ctx = fakeCtx(this.width, this.height)); };
  w.HTMLCanvasElement.prototype.captureStream = undefined;
  w.Path2D = class { moveTo() {} lineTo() {} closePath() {} arc() {} rect() {} };
  w.FontFace = class { constructor(n) { this.family = n; } load() { return Promise.resolve(this); } };
  Object.defineProperty(w.document, "fonts", { value: { add() {}, load: () => Promise.resolve([]) } });
  w.ResizeObserver = class { observe() {} };
  w.HTMLDialogElement.prototype.showModal = function () { this.setAttribute("open", ""); };
  w.HTMLDialogElement.prototype.close = function () { if (this.hasAttribute("open")) { this.removeAttribute("open"); this.dispatchEvent(new w.Event("close")); } };
  w.HTMLElement.prototype.scrollIntoView = function () {};
  w.URL.createObjectURL = () => "blob:https://kalpalabs.dpdns.org/fake";
  w.URL.revokeObjectURL = () => {};
  if (unlock) w.localStorage.setItem("kalpa-unlock:mapstory-pro", JSON.stringify(unlock));
  w.fetch = async (url, o = {}) => {
    calls.push([String(url), o.body ? JSON.parse(o.body) : null]);
    const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json" } });
    if (url === "/map-story/data/world-v1.json") return new Response(WORLD, { status: 200 });
    const file = /\/data\/places\/(\w+)\.json$/.exec(String(url));
    if (file) return places ? new Response(JSON.stringify(places.filter((r) => file[1] === "top" || [r[0], r[7]].some((n) => n && String(bucket(norm(n))) === file[1]))), { status: 200 }) : json({}, 404);
    if (String(url).startsWith("/map-story/api/data")) {
      const q = new URL(url, "https://x"), key = `${q.searchParams.get("ind")}|${q.searchParams.get("iso")}`;
      return live[key] ? json(live[key]) : json({ error: "The World Bank has no recent figure for that country." }, 404);
    }
    if (url === "/apps/api/unlock") return json({ ok: !!unlock && unlock.sig === "b".repeat(64) });
    return json({ error: "not here" }, 404);
  };
  if (encoder) {
    class EncodedVideoChunk { constructor(o) { Object.assign(this, o); this.byteLength = o.data.length; } copyTo(d) { d.set(this.data); } }
    w.EncodedVideoChunk = EncodedVideoChunk;
    globalThis.EncodedVideoChunk = EncodedVideoChunk; // mp4-muxer checks instanceof against the global it was built with
    w.VideoFrame = class { constructor(c, o) { Object.assign(this, o); } close() {} };
    w.VideoEncoder = class {
      static async isConfigSupported(c) { return { supported: Math.min(c.width, c.height) <= 1080 }; }
      constructor({ output }) { this.output = output; this.encodeQueueSize = 0; this.state = "configured"; this.n = 0; }
      configure(c) { this.c = c; }
      encode(f, { keyFrame }) {
        const data = new Uint8Array([0, 0, 0, 1, 0x65]);
        this.output(new EncodedVideoChunk({ type: keyFrame ? "key" : "delta", timestamp: f.timestamp, duration: f.duration, data }),
          this.n++ === 0 ? { decoderConfig: { codec: this.c.codec, codedWidth: this.c.width, codedHeight: this.c.height, description: new Uint8Array([1, 100, 0, 31, 255, 224, 0, 0]) } } : undefined);
      }
      async flush() {}
      close() { this.state = "closed"; }
    };
  }
  w.eval(BUNDLE);
  const $ = (id) => w.document.getElementById(id);
  const type = (el, v) => { el.value = v; el.dispatchEvent(new w.Event("input", { bubbles: true })); };
  const click = (el) => el.dispatchEvent(new w.MouseEvent("click", { bubbles: true }));
  const ready = () => until(() => $("ms-stage").getAttribute("aria-busy") === "false");
  return { w, $, type, click, ready, calls, scenes: () => $("ms-timeline").children.length };
}
