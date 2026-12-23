// Shared test helpers: the real map (built the same way as the web file) and a fake 2D canvas that records drawing calls.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { webWorld } from "../tools/webworld.mjs";
import { World } from "../src/geo/world.js";

let cached;
export function world() {
  if (!cached) cached = new World(webWorld(JSON.parse(readFileSync(fileURLToPath(new URL("../../skill/map-story/assets/world.json", import.meta.url)), "utf8"))));
  return cached;
}

export class FakePath { constructor() { this.n = 0; } moveTo() { this.n++; } lineTo() { this.n++; } closePath() {} }

// Records fillText calls (text, x, y, font) and counts everything else. measureText: 0.55 em per character.
export function fakeCtx(W = 1080, H = 1920) {
  const texts = [], counts = {};
  let font = "10px sans";
  const canvas = { width: W, height: H };
  const ctx = new Proxy({ canvas, texts, counts }, {
    get(t, k) {
      if (k in t) return t[k];
      if (k === "font") return font;
      if (k === "measureText") return (s) => ({ width: String(s).length * parseFloat(/(\d+)px/.exec(font)[1]) * 0.55 });
      if (k === "fillText") return (s, x, y) => { texts.push({ text: String(s), x, y, font }); };
      if (k === "createRadialGradient" || k === "createLinearGradient") return () => ({ addColorStop() {} });
      return (...a) => { counts[k] = (counts[k] || 0) + 1; return a; };
    },
    set(t, k, v) { if (k === "font") font = v; else t[k] = v; return true; },
  });
  return ctx;
}
