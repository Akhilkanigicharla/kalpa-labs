// The soundtrack: lays music and trip sounds under the film and keeps the level clean. Plain arrays in, plain arrays out, so
// the preview, the export and the tests all get the very same sound. Files and licences: tools/trip/SOUND.md.
export const RATE = 48000;
// end = second of the track's last hit; it is lined up with the closing map, so the music finishes with the film.
export const TRACKS = Object.freeze({
  upbeat: { label: "Upbeat", file: "upbeat", end: 130.4 },
  relaxed: { label: "Relaxed", file: "relaxed", end: 181 },
  cinematic: { label: "Cinematic", file: "cinematic", end: 81.3 },
  own: { label: "Your own audio" },
  none: { label: "No music" },
});
export const TRIP_SOUND = Object.freeze({
  car: "s-car",
  suv: "s-car",
  camper: "s-car",
  bus: "s-bus",
  motorbike: "s-bike",
  auto: "s-bike",
  bicycle: "s-bicycle",
  walk: "s-walk",
  train: "s-train",
  plane: "s-plane",
  boat: "s-boat",
  ship: "s-boat",
  liner: "s-boat",
  steam: "s-train",
  cart: "s-walk",
});
const JOIN = 1.2,
  TAIL = 2.1,
  MUSIC_RMS = 0.14; // seconds, seconds, about -17 dB

// Which part of a track plays when: [{from, at, dur}], each piece overlapping the next by JOIN so a repeat has no gap.
export function builtInPieces(length, end, total) {
  const out = [];
  let left = Math.max(0.5, total - TAIL),
    stop = end,
    tail = Math.min(length - end, TAIL);
  for (;;) {
    const play = Math.min(stop, left + (stop < end ? JOIN : 0));
    out.unshift({ from: stop - play, at: Math.max(0, left - play + (stop < end ? JOIN : 0)), dur: play + tail });
    left -= play - (stop < end ? JOIN : 0);
    if (left <= 0.01) return out;
    stop = Math.max(JOIN * 3, end - 6);
    tail = 0;
  }
}
export function ownPieces(length, from, total) {
  from = Math.max(0, Math.min(from, Math.max(0, length - 0.5)));
  const span = length - from;
  if (span >= total) return [{ from, at: 0, dur: total }];
  const join = Math.min(JOIN, span / 4),
    out = [];
  for (let at = 0; at < total; at += span - join) out.push({ from, at, dur: Math.min(span, total - at) });
  return out;
}
const smooth = (x) => Math.sin((Math.max(0, Math.min(1, x)) * Math.PI) / 2);
// Adds a stereo sound to the mix. fi and fo are fade times in seconds.
function lay(mix, src, { from = 0, at = 0, dur, gain = 1, fi = 0.01, fo = 0.05 }) {
  const a = Math.round(from * RATE),
    i0 = Math.round(at * RATE),
    n = Math.min(Math.round(dur * RATE), src[0].length - a, mix[0].length - i0);
  if (n <= 0) return;
  const FI = Math.max(1, Math.min(n / 2, fi * RATE)),
    FO = Math.max(1, Math.min(n / 2, fo * RATE));
  for (let c = 0; c < 2; c++) {
    const s = src[c] || src[0],
      m = mix[c];
    for (let i = 0; i < n; i++) {
      let g = gain;
      if (i < FI) g *= smooth(i / FI);
      if (n - i < FO) g *= smooth((n - i) / FO);
      m[i0 + i] += s[a + i] * g;
    }
  }
}
export function rms(src, from = 0, dur = Infinity) {
  const a = Math.round(from * RATE),
    b = Math.min(src[0].length, a + dur * RATE),
    k = 7;
  let s = 0,
    n = 0;
  for (let i = a; i < b; i += k) {
    s += src[0][i] ** 2;
    n++;
  }
  return n ? Math.sqrt(s / n) : 0;
}

// Holds peaks under `top` by turning the level down just before a loud moment and back up slowly. No clipping, no pumping.
export function limit(mix, top = 0.8) {
  const n = mix[0].length,
    B = 96,
    m = Math.ceil(n / B),
    g = new Float32Array(m + 1).fill(1);
  for (let b = 0; b < m; b++) {
    let p = 0;
    for (let i = b * B, e = Math.min(n, i + B); i < e; i++) p = Math.max(p, Math.abs(mix[0][i]), Math.abs(mix[1][i]));
    g[b] = p > top ? top / p : 1;
  }
  g[m] = g[m - 1] ?? 1;
  const h = g.slice(); // the neighbours of a loud block come down with it
  for (let b = 0; b <= m; b++) for (let j = -2; j <= 2; j++) if (g[b + j] < h[b]) h[b] = g[b + j];
  for (let b = 1; b <= m; b++) h[b] = Math.min(h[b], h[b - 1] + 0.012);
  for (let b = m - 1; b >= 0; b--) h[b] = Math.min(h[b], h[b + 1] + 0.12);
  for (let i = 0; i < n; i++) {
    const b = Math.floor(i / B),
      f = (i - b * B) / B,
      k = Math.min(h[b] + (h[b + 1] - h[b]) * f, 1);
    mix[0][i] = Math.max(-top, Math.min(top, mix[0][i] * k));
    mix[1][i] = Math.max(-top, Math.min(top, mix[1][i] * k));
  }
  return mix;
}
// Names of the sound files this film needs.
export function needs(plan, opts) {
  const out = new Set();
  if (TRACKS[opts.track]?.file && opts.musicVol > 0) out.add(TRACKS[opts.track].file);
  if (opts.chimes && opts.tripVol > 0) {
    for (const s of plan.segs) if (s.kind === "move") out.add(TRIP_SOUND[s.mode] || "s-car");
    out.add("s-arrive");
  }
  return [...out];
}
const silence = (seconds) => [0, 1].map(() => new Float32Array(Math.ceil(seconds * RATE)));
function layMusic(out, music, track, opts, total) {
  const len = music[0].length / RATE,
    pieces = track.file ? builtInPieces(len, track.end, total) : ownPieces(len, opts.from || 0, total),
    loud = track.file ? MUSIC_RMS : rms(music, pieces[0].from, pieces[0].dur) || MUSIC_RMS,
    even = Math.max(0.2, Math.min(5, MUSIC_RMS / loud)), // a buyer's file is brought to the level of our own tracks
    gain = even * (opts.musicVol / 80) ** 2,
    bed = silence(total),
    last = pieces.length - 1;
  pieces.forEach((p, i) => lay(bed, music, { ...p, gain, fi: i ? JOIN : 0.02, fo: i < last ? JOIN : 0.05 }));
  lay(out, bed, { dur: total, fi: opts.softStart ? 1.2 : 0.05, fo: opts.softEnd ? 2 : 0.08 });
}
// A vehicle's sound is repeated under its leg, each repeat fading into the next.
function layMove(out, s, src, gain) {
  const L = src[0].length / RATE,
    dur = s.t1 - s.t0 + 0.4;
  for (let at = 0; at < dur; at += L - 0.8)
    lay(out, src, { at: s.t0 + at, dur: Math.min(L, dur - at), gain, fi: at ? 0.8 : 0.35, fo: 0.8 });
}
function layTrip(out, segs, bank, gain) {
  for (const s of segs) {
    const src = s.kind === "move" ? bank[TRIP_SOUND[s.mode] || "s-car"] : null;
    if (src) layMove(out, s, src, gain);
    if (s.kind === "stay" && bank["s-arrive"])
      lay(out, bank["s-arrive"], { at: Math.max(0, s.t0 - 0.35), dur: 0.8, gain: gain * 0.8, fi: 0.05, fo: 0.3 });
  }
}
// plan: {total, segs}, each move with its vehicle in .mode. bank: name -> [left, right]. own: [left, right] or null.
export function mix(plan, opts, bank, own = null) {
  const out = silence(plan.total),
    track = TRACKS[opts.track] || TRACKS.none,
    source = opts.track === "own" ? own : bank[track.file],
    music = opts.musicVol > 0 ? source : null;
  if (music) layMusic(out, music, track, opts, plan.total);
  if (opts.chimes && opts.tripVol > 0) layTrip(out, plan.segs, bank, 0.36 * (opts.tripVol / 60) ** 2 * (music ? 1 : 2));
  return limit(out);
}
