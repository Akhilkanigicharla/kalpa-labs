// Turns a clean story into timed, resolved scenes the renderer can draw: camera paths, region objects, pin points, route lines.
// Names that can't be found become issues ({scene, field, msg}) with suggestions, and are left out of the drawing.

import { ASPECTS } from "./schema.js";
import { fit, flyPath, easeInOut, clamp01, routeLine } from "../geo/project.js";

const PUSH = 0.06; // a still camera pushes in 6% so the frame never feels frozen (same as the skill)

function describe(spec) {
  if (typeof spec === "string") return spec;
  if (spec && spec.around != null) return describe(spec.around);
  return JSON.stringify(spec);
}

export function compile(story, world) {
  const aspect = ASPECTS[story.aspect] || 9 / 16;
  const issues = [];
  const miss = (i, field, spec) => {
    const name = describe(spec), sug = typeof spec === "string" ? world.suggest(spec) : [];
    issues.push({ scene: i, field, msg: `We can't find "${name}" on the map.` + (sug.length ? ` Did you mean ${sug.join(", ")}?` : " Try a country, an Indian state or a city.") });
  };
  const box = (i, field, spec) => { const b = world.view(spec); if (!b) miss(i, field, spec); return b || world.view("world"); };
  let t0 = 0;
  const scenes = story.scenes.map((s, i) => {
    const v = s.view;
    let cam;
    if (v && typeof v === "object" && !Array.isArray(v) && "to" in v) {
      const a = fit(box(i, "view", v.from), aspect), b = fit(box(i, "view", v.to), aspect);
      const path = flyPath(a, b);
      cam = (local) => path(easeInOut(clamp01(local / (s.duration * 0.9))));
      cam.end = b;
    } else {
      const c = fit(box(i, "view", v), aspect);
      cam = (local) => ({ ...c, w: c.w * (1 - PUSH * easeInOut(clamp01(local / s.duration))) });
      cam.end = { ...c, w: c.w * (1 - PUSH) };
    }
    const highlight = (s.highlight || []).map((h) => {
      const r = world.region(h.region);
      if (!r) miss(i, "highlight", h.region);
      return r ? { ...h, r } : null;
    }).filter(Boolean);
    const pins = (s.pins || []).map((p) => {
      const pt = world.place(p.place);
      if (!pt) miss(i, "pins", p.place);
      const label = p.label != null ? p.label : typeof p.place === "string" ? p.place : "";
      return pt ? { ...p, pt, label } : null;
    }).filter(Boolean);
    const routes = (s.routes || []).map((r) => {
      const stops = [r.from, ...(r.via || []), r.to].map((x) => world.place(x));
      const bad = stops.findIndex((x) => !x);
      if (bad >= 0) { miss(i, "routes", [r.from, ...(r.via || []), r.to][bad]); return null; }
      return { ...r, line: routeLine(stops) };
    }).filter(Boolean);
    const out = { ...s, index: i, start: t0, cam, highlight, pins, routes };
    t0 += s.duration;
    return out;
  });
  return { story, aspect, scenes, total: t0, issues };
}

// Which scene is showing at time t (seconds from the start), and how far into it.
export function sceneAt(c, t) {
  const tt = Math.max(0, Math.min(t, c.total - 1e-6));
  for (const s of c.scenes) if (tt < s.start + s.duration) return { s, local: tt - s.start };
  const last = c.scenes[c.scenes.length - 1];
  return { s: last, local: last.duration };
}

// Fade-in factor for an element that appears at `at` seconds into its scene.
export const appear = (local, at, len = 0.45) => clamp01((local - at) / len);
