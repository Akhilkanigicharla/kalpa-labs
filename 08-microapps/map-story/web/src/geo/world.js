// The bundled map (Natural Earth, public domain, India point-of-view borders; built by tools/build.mjs from the skill's
// world.json) and name lookups. Same matching rules as the skill's geo.py so one story JSON works in both.

import { keyOf } from "../story/names.js";

const WORLD_BOX = [-170, -58, 190, 78];

export function norm(s) {
  return String(s || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

// Small edit distance for "Did you mean …?" (names are short, so plain DP is fine).
function lev(a, b) {
  if (Math.abs(a.length - b.length) > 3) return 9;
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    for (let j = 1; j <= b.length; j++) cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    prev = cur;
  }
  return prev[b.length];
}

export class World {
  constructor(data) {
    this.q = data.q;
    this.delta = !!data.delta;
    this.countries = data.countries;
    this.states = data.states;
    this.lakes = data.lakes || [];
    this.places = data.places || [];
    this.extra = {}; // places found for the open story: key -> {n, x, y}, set by compile()
    this.regions = new Map();
    this.labels = new Map(); // norm key -> display name, for suggestions
    for (const c of this.countries) {
      c.kind = "country";
      for (const k of [c.iso, c.name, ...(c.alt || [])]) this.addRegion(k, c);
    }
    for (const s of this.states) {
      s.kind = "state";
      for (const k of [s.name, ...(s.alt || []), "IND:" + s.name]) this.addRegion(k, s);
    }
    this.placeIdx = new Map();
    const ranked = [...this.places].sort((a, b) => b.pop - a.pop);
    for (const p of ranked) { this.addPlace(p.n, p); this.addPlace(p.n + p.c, p); }
    for (const p of ranked) for (const a of p.a || []) { this.addPlace(a, p); this.addPlace(a + p.c, p); }
  }

  addRegion(key, r) {
    const k = norm(key);
    if (k && !this.regions.has(k)) { this.regions.set(k, r); this.labels.set(k, r.name); }
  }

  addPlace(key, p) {
    const k = norm(key);
    if (k && !this.placeIdx.has(k)) { this.placeIdx.set(k, p); if (!this.labels.has(k)) this.labels.set(k, p.n); }
  }

  region(name) {
    return this.regions.get(norm(name)) || null;
  }

  // Up to 3 close names, for an error message next to the field.
  suggest(name) {
    const k = norm(name);
    if (!k) return [];
    const out = [];
    for (const [key, label] of this.labels) {
      if (key.startsWith(k) || lev(k, key) <= (k.length > 6 ? 2 : 1)) { if (!out.includes(label)) out.push(label); }
      if (out.length >= 3) break;
    }
    return out;
  }

  // 'Hyderabad', 'Hyderabad, PAK', [lon, lat] -> [lon, lat] or null.
  place(spec) {
    if (Array.isArray(spec) && spec.length === 2) {
      const lon = Number(spec[0]), lat = Number(spec[1]);
      return Number.isFinite(lon) && Number.isFinite(lat) && Math.abs(lon) <= 180 && Math.abs(lat) <= 90 ? [lon, lat] : null;
    }
    if (spec && typeof spec === "object") return this.place(spec.lonlat || spec.name);
    const found = Object.hasOwn(this.extra, keyOf(spec)) ? this.extra[keyOf(spec)] : null;
    if (found) return [found.x, found.y];
    const p = this.placeIdx.get(norm(spec));
    if (p) return [p.x, p.y];
    const r = this.region(spec);
    if (r) return r.lx != null ? [r.lx, r.ly] : [(r.bbox[0] + r.bbox[2]) / 2, (r.bbox[1] + r.bbox[3]) / 2];
    return null;
  }

  // A view spec -> [w, s, e, n] or null.
  view(spec) {
    if (spec == null || spec === "" || norm(spec) === "world") return [...WORLD_BOX];
    if (Array.isArray(spec) && spec.length === 4) {
      const [w, s, e, n] = spec.map(Number);
      return s < n && w < e ? [w, s, e, n] : null;
    }
    if (typeof spec === "object" && !Array.isArray(spec)) {
      if (spec.around != null) {
        const c = this.place(spec.around);
        if (!c) return null;
        const span = Math.min(60, Math.max(0.2, Number(spec.span) || 6));
        return [c[0] - span, c[1] - span * 0.7, c[0] + span, c[1] + span * 0.7];
      }
      if (Array.isArray(spec.fit)) {
        const boxes = spec.fit.map((s) => this.view(s));
        if (!boxes.length || boxes.some((b) => !b)) return null;
        return [Math.min(...boxes.map((b) => b[0])), Math.min(...boxes.map((b) => b[1])),
          Math.max(...boxes.map((b) => b[2])), Math.max(...boxes.map((b) => b[3]))];
      }
      return null;
    }
    const r = Object.hasOwn(this.extra, keyOf(spec)) ? null : this.region(spec); // a place the buyer chose wins over a region
    if (r) return r.bbox[2] - r.bbox[0] > 300 ? this.datelineBox(r) : [...r.bbox];
    const c = this.place(spec);
    return c ? [c[0] - 4, c[1] - 3, c[0] + 4, c[1] + 3] : null;
  }

  // Does the map know this name, as a place or a region?
  knows(name) {
    return !!(this.place(name) || this.region(name));
  }

  // Countries that cross the date line (Russia, USA, Fiji): box of longitudes taken 0..360.
  datelineBox(r) {
    let w = 999, e = -999, s = 99, n = -99;
    for (let k = 0; k < r.rings.length; k++) for (let i = 0, ring = this.ring(r, k); i < ring.length; i += 2) {
      const x = (ring[i] % 360 + 360) % 360, y = ring[i + 1];
      w = Math.min(w, x); e = Math.max(e, x); s = Math.min(s, y); n = Math.max(n, y);
    }
    return [w, s, e, n];
  }

  // Ring i of a region as flat [lon, lat, lon, lat, ...] in degrees.
  ring(r, i) {
    const src = r.rings[i], out = new Float64Array(src.length);
    for (let j = 0; j < src.length; j++) out[j] = src[j] / this.q + (this.delta && j >= 2 ? out[j - 2] : 0);
    return out;
  }

  // Names for the place box's suggestion list: countries, Indian states and the biggest cities.
  names(limit = 400) {
    const set = new Set([...this.countries.map((c) => c.name), ...this.states.map((s) => s.name)]);
    for (const p of [...this.places].sort((a, b) => b.pop - a.pop)) { if (set.size >= limit) break; set.add(p.n); }
    return [...set];
  }
}
