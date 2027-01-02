// Story model, limits and cleaning. The story JSON is the skill's format (references/story-format.md) plus a few studio keys
// (scene id, lang, numfmt, choropleth). clean() takes anything (an imported file, an old autosave) and returns a safe story:
// unknown keys dropped, strings cut to their caps, numbers clamped. Nothing here touches the DOM.

import { keyOf, usedPlaces, withPoints } from "./names.js";

export const LIMITS = Object.freeze({
  scenes: 40, total: 180, minDur: 0.8, maxDur: 20, pins: 12, routes: 6, highlights: 20, stops: 8,
  subtitle: 220, card: 80, label: 40, title: 60, credit: 120, number: 24, stamp: 12, note: 300, importBytes: 256 * 1024,
});
export const ASPECTS = Object.freeze({ "9:16": 9 / 16, "1:1": 1, "16:9": 16 / 9, "4:5": 4 / 5 });
export const STYLES = ["atlas", "night"];
export const LANGS = ["en", "te", "hi"];
export const MODES = ["line", "plane", "train", "car", "bus", "boat"];
export const COLORS = ["accent", "accent2", "accent3", "ink"];
export const SAFE_CPS = 17; // characters a second; comprehension falls past ~20 (Kruger et al. 2022)
const POS3 = ["top", "center", "bottom"];
const CORNERS = ["top-right", "top-left", "bottom-right", "bottom-left"];

const str = (v, max) => (typeof v === "string" || typeof v === "number" ? String(v) : "").replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, "").slice(0, max);
const num = (v, lo, hi, d) => { const n = Number(v); return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : d; };
const pick = (v, list, d) => (list.includes(v) ? v : d);
const color = (v) => (COLORS.includes(v) || /^#[0-9a-f]{6}$/i.test(String(v)) ? v : undefined);
const at = (v) => num(v, 0, LIMITS.maxDur, 0.3);

let seq = 0;
export const newId = () => `s${Date.now().toString(36)}${(seq++).toString(36)}`;

// A place or view spec: a name, [lon, lat], [w, s, e, n], {around, span} or {fit: [...]}.
function spec(v, depth = 0) {
  if (typeof v === "string") return str(v, 80);
  if (Array.isArray(v) && (v.length === 2 || v.length === 4) && v.every((x) => Number.isFinite(Number(x)))) return v.map(Number);
  if (v && typeof v === "object" && depth < 2) {
    if (v.around != null) return { around: spec(v.around, depth + 1), span: num(v.span, 0.2, 60, 6) };
    if (Array.isArray(v.fit)) return { fit: v.fit.slice(0, 8).map((x) => spec(x, depth + 1)) };
  }
  return "world";
}

function view(v) {
  if (v && typeof v === "object" && !Array.isArray(v) && ("from" in v || "to" in v)) return { from: spec(v.from), to: spec(v.to) };
  return spec(v);
}

// Route distance counter: "km", "mi", or {unit, total} when the real road/rail/sea length is known.
function dist(d) {
  if (d === "km" || d === "mi") return d;
  if (d && typeof d === "object" && (d.unit === "km" || d.unit === "mi")) return { unit: d.unit, total: num(d.total, 0, 50000, 0) };
  return undefined;
}

const list = (v) => (Array.isArray(v) ? v : v == null ? [] : [v]);

function scene(s) {
  s = s && typeof s === "object" ? s : {};
  const out = { id: /^s[a-z0-9]{1,20}$/.test(s.id) ? s.id : newId(), duration: num(s.duration, LIMITS.minDur, LIMITS.maxDur, 4), view: view(s.view) };
  const hl = list(s.highlight).slice(0, LIMITS.highlights).map((h) => (typeof h === "string" ? { region: str(h, 80) } : { region: str(h && h.region, 80), at: at(h.at), color: color(h.color) })).filter((h) => h.region);
  if (hl.length) out.highlight = hl;
  const pins = list(s.pins).slice(0, LIMITS.pins).filter((p) => p && p.place != null)
    .map((p) => ({ place: spec(p.place), label: p.label == null ? undefined : str(p.label, LIMITS.label), at: at(p.at), color: color(p.color) }));
  if (pins.length) out.pins = pins;
  const routes = list(s.routes).slice(0, LIMITS.routes).filter((r) => r && r.from != null && r.to != null).map((r) => ({
    from: spec(r.from), to: spec(r.to), via: list(r.via).slice(0, LIMITS.stops).map((x) => spec(x)), at: at(r.at),
    dur: num(r.dur, 0.3, LIMITS.maxDur, 2.5), label: r.label == null ? undefined : str(r.label, LIMITS.label),
    mode: pick(r.mode, MODES, undefined), color: color(r.color), distance: dist(r.distance),
  }));
  if (routes.length) out.routes = routes;
  if (s.card != null) {
    const c = typeof s.card === "string" ? { text: s.card } : s.card;
    const text = str(c && c.text, LIMITS.card);
    if (text) out.card = { text, at: at(c.at), pos: pick(c.pos, POS3, "top") };
  }
  if (s.number != null && typeof s.number === "object") {
    const value = str(s.number.value, LIMITS.number);
    if (value) {
      out.number = { value, label: str(s.number.label, LIMITS.label), at: at(s.number.at), pos: pick(s.number.pos, POS3, "center") };
      const lv = s.number.live;
      if (lv && typeof lv === "object") out.number.live = { ind: str(lv.ind, 40), iso: str(lv.iso, 3), year: str(lv.year, 4) };
    }
  }
  if (s.stamp != null) {
    const st = typeof s.stamp === "string" ? { text: s.stamp } : s.stamp;
    const text = str(st && st.text, LIMITS.stamp);
    if (text) out.stamp = { text, small: str(st.small, LIMITS.label), at: at(st.at), pos: pick(st.pos, CORNERS, "top-right") };
  }
  if (s.choropleth && typeof s.choropleth === "object") {
    const values = {};
    const src = s.choropleth.values && typeof s.choropleth.values === "object" ? s.choropleth.values : {};
    for (const [k, v] of Object.entries(src).slice(0, 300)) if (/^[A-Z]{3}$/.test(k) && Number.isFinite(Number(v))) values[k] = Number(v);
    out.choropleth = { ind: str(s.choropleth.ind, 40), label: str(s.choropleth.label, LIMITS.label), year: str(s.choropleth.year, 9), values };
  }
  const sub = str(s.subtitle, LIMITS.subtitle).trim();
  if (sub) out.subtitle = sub;
  const note = str(s.note, LIMITS.note);
  if (note) out.note = note;
  return out;
}

// Places found for names the built-in map doesn't know: {key: {n: name, x: lng, y: lat, note: "Karnataka, India", ok}}, ok = the buyer chose it.
function foundPlaces(v) {
  const out = {};
  for (const [k, p] of Object.entries(v && typeof v === "object" && !Array.isArray(v) ? v : {}).slice(0, 200)) {
    const x = Number(p && p.x), y = Number(p && p.y);
    if (!keyOf(k) || !p || !Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) > 180 || Math.abs(y) > 90) continue;
    out[keyOf(k)] = { n: str(p.n, 80), x, y, note: str(p.note, 80), ...(p.ok === true ? { ok: true } : {}) };
  }
  return out;
}

export function clean(input) {
  const s = input && typeof input === "object" ? input : {};
  const scenes = list(s.scenes).slice(0, LIMITS.scenes).map(scene);
  const st = {
    title: str(s.title, LIMITS.title) || "Untitled story",
    ...(s.named === true ? { named: true } : {}), // the buyer typed this title, so nothing replaces it
    aspect: pick(s.aspect, Object.keys(ASPECTS), "9:16"),
    style: pick(s.style, STYLES, "atlas"),
    lang: pick(s.lang, LANGS, "en"),
    numfmt: pick(s.numfmt, ["intl", "indian"], "intl"),
    fps: s.fps === 24 || s.fps === 60 ? s.fps : 30,
    credit: str(s.credit, LIMITS.credit),
    scenes: scenes.length ? scenes : [scene({ duration: 4, view: "world" })],
  };
  const places = usedPlaces({ ...st, places: foundPlaces(s.places) });
  return Object.keys(places).length ? { ...st, places } : st;
}

export const totalSeconds = (story) => story.scenes.reduce((a, s) => a + s.duration, 0);

// Warnings that don't stop export: subtitle too fast, story too long. Returned as [{scene, field, msg}].
export function warnings(story) {
  const out = [];
  story.scenes.forEach((s, i) => {
    const chars = (s.subtitle || "").length;
    if (chars && chars / s.duration > SAFE_CPS) {
      const need = Math.ceil((chars / SAFE_CPS) * 10) / 10;
      out.push({ scene: i, field: "subtitle", msg: `Subtitle is fast to read (${Math.round(chars / s.duration)} letters a second). Try ${Math.min(LIMITS.maxDur, need)} s or fewer words.` });
    }
  });
  if (totalSeconds(story) > LIMITS.total) out.push({ scene: -1, field: "duration", msg: `Stories can be up to ${LIMITS.total} seconds; this one is ${Math.round(totalSeconds(story))}.` });
  return out;
}

// The story as the Claude skill reads it: studio-only keys removed (the skill refuses unknown scene keys).
const SKILL_SCENE = ["duration", "view", "highlight", "pins", "routes", "card", "number", "stamp", "subtitle", "note"];
function usePoints(o, places) {
  const pt = (v) => withPoints(v, places);
  o.view = pt(o.view);
  if (o.pins) o.pins = o.pins.map((p) => ({ ...p, place: pt(p.place), label: p.label == null && typeof p.place === "string" ? p.place : p.label }));
  if (o.routes) o.routes = o.routes.map((r) => ({ ...r, from: pt(r.from), to: pt(r.to), via: (r.via || []).map(pt) }));
}
export function toSkill(story) {
  const scenes = story.scenes.map((s) => {
    const o = {};
    for (const k of SKILL_SCENE) if (s[k] !== undefined) o[k] = s[k];
    if (story.places) usePoints(o, story.places);
    if (o.number) { o.number = { ...o.number }; delete o.number.live; }
    return JSON.parse(JSON.stringify(o));
  });
  return { title: story.title, aspect: story.aspect, style: story.style, fps: Math.min(story.fps, 30), credit: story.credit || undefined, scenes };
}
