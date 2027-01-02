// The trip a buyer edits: plain JSON, replaced on every change (so undo is free), cleaned on every load and import.
import { VEHICLES } from "./vehicle-list.js";

export const MAX_STOPS = 120,
  MAX_NAME = 60;
export const ASPECTS = Object.freeze({ "9:16": 9 / 16, "4:5": 4 / 5, "1:1": 1, "16:9": 16 / 9 });
const str = (v, n) =>
  typeof v === "string"
    ? v
        .normalize("NFC")
        .replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, " ")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, n)
    : "";
const num = (v, a, b) => (Number.isFinite(+v) && v !== null && v !== "" && +v >= a && +v <= b ? +v : null);
const pick = (v, list, d) => (list.includes(v) ? v : d);
let seq = 0;
export const newId = () => `s${Date.now().toString(36)}${(seq++).toString(36)}`;

export const blank = () => ({
  v: 1,
  title: "",
  subtitle: "",
  endTitle: "",
  aspect: "9:16",
  pace: "normal",
  look: "natural",
  line: "electric",
  unit: "km",
  counter: "total",
  flags: true,
  intro: true,
  recap: true,
  guess: false,
  track: "upbeat",
  musicVol: 80,
  tripVol: 60,
  from: 0,
  softStart: false,
  softEnd: true,
  chimes: true,
  stops: [],
});

// stop: {id, name, lng, lat, cc, by (vehicle that brings you here), jump (a new trip starts here), km (typed distance), photo, color}
const place = (lng, lat) => ({ lng: num(lng, -180, 180), lat: num(lat, -85, 85) });
const matches = (v, re) => (typeof v === "string" && re.test(v) ? v : "");
// The line of a GPX file, or null when fewer than two of its points make sense.
function cleanTrack(track) {
  const line = (Array.isArray(track) ? track : [])
    .slice(0, 4000)
    .filter(Array.isArray)
    .map((p) => place(p[0], p[1]))
    .filter((p) => p.lng !== null && p.lat !== null)
    .map((p) => [p.lng, p.lat]);
  return line.length > 1 ? line : null;
}
export function cleanStop(stop) {
  const s = stop || {},
    { lng, lat } = place(s.lng, s.lat);
  if (lng === null || lat === null) return null;
  const extras = {
    jump: s.jump ? true : null,
    km: num(s.km, 0.1, 45000),
    photo: matches(s.photo, /^p[\w-]{1,40}$/) || null,
    track: cleanTrack(s.track),
  };
  return {
    id: matches(s.id, /^[\w-]{1,24}$/) || newId(),
    name: str(s.name, MAX_NAME) || "Stop",
    lng,
    lat,
    cc: matches(s.cc, /^[A-Z]{2}$/), // country code
    by: pick(s.by, Object.keys(VEHICLES), "car"),
    ...Object.fromEntries(Object.entries(extras).filter(([, v]) => v !== null)),
  };
}
const CHOICES = {
  aspect: Object.keys(ASPECTS),
  pace: ["calm", "normal", "quick"],
  look: ["natural", "vivid", "dusk", "night", "paper"],
  line: ["electric", "sunrise", "lagoon", "rose", "flame", "white"],
  unit: ["km", "mi"],
  counter: ["total", "leg"],
  track: ["upbeat", "relaxed", "cinematic", "own", "none"],
};
// The buyer's own audio: only its id, name and length are kept in the trip; the file itself stays in the browser's store.
function cleanOwn(a) {
  const id = matches(a && a.id, /^a[\w-]{1,40}$/),
    seconds = num(a && a.seconds, 0.5, 3600);
  return id && seconds !== null ? { id, name: str(a.name, 80) || "Your audio", seconds } : null;
}
function cleanStops(list) {
  const stops = (Array.isArray(list) ? list : []).slice(0, MAX_STOPS).map(cleanStop).filter(Boolean),
    ids = new Set();
  for (const s of stops) {
    if (ids.has(s.id)) s.id = newId();
    ids.add(s.id);
  }
  if (stops[0]) delete stops[0].jump;
  return stops;
}
export function clean(t) {
  const b = blank(),
    o = t && typeof t === "object" ? t : {},
    own = cleanOwn(o.own);
  const out = {
    ...b,
    title: str(o.title, 60),
    subtitle: str(o.subtitle, 80),
    endTitle: str(o.endTitle, 60),
    musicVol: num(o.musicVol, 0, 100) ?? b.musicVol,
    tripVol: num(o.tripVol, 0, 100) ?? b.tripVol,
    from: num(o.from, 0, 3600) ?? 0,
    softStart: o.softStart === true,
    stops: cleanStops(o.stops),
  };
  for (const [k, list] of Object.entries(CHOICES)) out[k] = pick(o[k], list, b[k]);
  for (const k of ["flags", "intro", "recap", "chimes", "softEnd"]) out[k] = o[k] !== false;
  out.guess = o.guess === true; // a guessing game: the closing title stays hidden until a countdown has run
  if (own) {
    out.own = own;
    out.from = Math.min(out.from, Math.max(0, own.seconds - 1));
  }
  return out;
}

const withStops = (t, stops) => {
  const s = stops.slice(0, MAX_STOPS);
  if (s[0] && s[0].jump) {
    s[0] = { ...s[0] };
    delete s[0].jump;
  }
  return { ...t, stops: s };
};
// A changed neighbour makes a typed distance or an imported track wrong, so those go when a leg's ends change.
const loose = (s) => {
  if (!s || (s.km === undefined && !s.track)) return s;
  const c = { ...s };
  delete c.km;
  delete c.track;
  return c;
};
export function addStop(t, stop, at = t.stops.length) {
  const s = [...t.stops];
  if (s[at]) s[at] = loose(s[at]);
  s.splice(at, 0, cleanStop({ by: s[at - 1] ? s[at - 1].by : "car", ...stop }));
  return withStops(t, s);
}
export function setStop(t, i, patch) {
  const moved = "lng" in patch || "lat" in patch;
  return withStops(
    t,
    t.stops.map((s, j) => (j === i ? cleanStop({ ...(moved ? loose(s) : s), ...patch }) : moved && j === i + 1 ? loose(s) : s)),
  );
}
export function removeStop(t, i) {
  const s = t.stops.filter((_, j) => j !== i);
  if (s[i]) {
    s[i] = loose(s[i]);
    if (t.stops[i].jump) s[i] = { ...s[i], jump: true };
  }
  return withStops(t, s);
}
export function moveStop(t, from, to) {
  if (from === to || !t.stops[from] || !t.stops[to]) return t;
  const s = [...t.stops],
    [x] = s.splice(from, 1);
  s.splice(to, 0, x);
  return withStops(
    t,
    s.map((q, j) => (t.stops[j] === q && t.stops[j - 1] === s[j - 1] ? q : loose(q))),
  );
}
// "Another trip from home": jump back to the first stop, then carry on from there.
export const tripFromHome = (t) =>
  t.stops.length ? addStop(t, { ...t.stops[0], id: newId(), jump: true, photo: undefined, km: undefined, track: undefined }) : t;
export const backHome = (t) =>
  t.stops.length > 1
    ? addStop(t, {
        ...t.stops[0],
        id: newId(),
        jump: false,
        by: t.stops[t.stops.length - 1].by,
        photo: undefined,
        km: undefined,
        track: undefined,
      })
    : t;

// "Hyderabad - Hampi - Goa", one place per line, or a long Google Maps directions link. Returns [{name, lng?, lat?}].
export function parsePaste(text) {
  const s = String(text || "")
    .slice(0, 8000)
    .trim();
  if (/^https?:\/\/(maps\.app\.goo\.gl|goo\.gl)\//i.test(s)) return { short: true, places: [] };
  const link = s.match(/https?:\/\/[^\s]*google\.[^\s]*\/maps\/dir\/([^\s?]*)/i);
  if (link) {
    const parts = link[1]
      .split("/")
      .filter((p) => p && !/^(@|data=|am=)/.test(p))
      .map((p) => {
        try {
          return decodeURIComponent(p.replace(/\+/g, " "));
        } catch {
          return p;
        }
      });
    return { places: parts.map(coords).slice(0, MAX_STOPS) };
  }
  const rows = (s.includes("\n") ? s.split(/\n+/) : s.split(/\s*(?:→|->|➜|>|;|\s[-–—]\s|\bto\b)\s*/i))
    .map((r) => r.replace(/^\s*(?:\d+[.)]|[-*•])\s*/, "").trim())
    .filter(Boolean);
  const list = rows.length === 1 && !coords(rows[0]).lat && rows[0].split(",").length > 2 ? rows[0].split(",") : rows;
  return { places: list.map((r) => coords(r.trim())).slice(0, MAX_STOPS) };
}
// "17.36, 78.47" is a point; anything else is a name.
export function coords(q) {
  const m = String(q).match(/^\s*(-?\d{1,2}(?:\.\d+)?)\s*°?\s*([NS])?\s*[, ]\s*(-?\d{1,3}(?:\.\d+)?)\s*°?\s*([EW])?\s*$/i);
  if (!m) return { name: str(q, 80) };
  const lat = +m[1] * (/s/i.test(m[2] || "") ? -1 : 1),
    lng = +m[3] * (/w/i.test(m[4] || "") ? -1 : 1);
  return Math.abs(lat) <= 85 && Math.abs(lng) <= 180
    ? { name: `${lat.toFixed(3)}, ${lng.toFixed(3)}`, lat, lng }
    : { name: str(q, 80) };
}
// Track points out of a GPX file (phones, watches, Strava). Text only, no XML parser, so nothing in the file can run.
export function parseGpx(text, max = 1500) {
  const out = [],
    re = /<(?:trkpt|rtept)\b([^>]*)>/gi,
    s = String(text).slice(0, 20_000_000);
  for (let m; (m = re.exec(s));) {
    const la = /\blat\s*=\s*["']([-\d.]+)["']/i.exec(m[1]),
      lo = /\blon\s*=\s*["']([-\d.]+)["']/i.exec(m[1]);
    if (la && lo && Math.abs(+la[1]) <= 85 && Math.abs(+lo[1]) <= 180) out.push([+lo[1], +la[1]]);
  }
  if (out.length < 2) return null;
  const k = Math.ceil(out.length / max);
  return out.filter((_, i) => i % k === 0 || i === out.length - 1);
}
export const summary = (rec) => ({
  id: rec.id,
  title:
    rec.story.title ||
    (rec.story.stops.length ? `${rec.story.stops[0].name} to ${rec.story.stops[rec.story.stops.length - 1].name}` : "New trip"),
  updated: rec.updated || 0,
  stops: rec.story.stops.length,
});
