// The guessing game: one clue at a time over the map, a short countdown, then a big answer. Used when trip.guess is on.
import { COUNTDOWN, smooth } from "./plan.js";
import { FLAT, drawFlat } from "./flat.js";
import { FONT, clamp, fitFont, lines, pill, shade } from "./ink.js";

const EMOJI_FONT = `"Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",${FONT}`,
  BAT = "\u{1F987}",
  MOON_SPOTS = [
    [-0.45, -0.4, 0.17],
    [0.5, -0.5, 0.11],
    [0.58, 0.3, 0.2],
    [-0.62, 0.32, 0.13],
    [-0.1, 0.72, 0.15],
    [0.1, -0.74, 0.09],
  ];
// Emoji at the start of a title are a picture, not words: [emoji, the rest].
export function split(text) {
  const [, sign, rest] = text.match(/^((?:\p{Extended_Pictographic}(?:\uFE0F|\u200D|\p{Emoji_Modifier})*)*)\s*(.*)$/su);
  return [sign, rest];
}
const ask = (trip) => trip.subtitle || "Can you guess this trip?";
// Phone apps draw their own caption over the bottom of an upright film, so the words stay above it.
const foot = (W, H, u) => H - (H > W ? 500 : 330) * u;

// Two lines of about the same length read better than one long line and a lone word.
export function even(x, text, max) {
  const plain = lines(x, text, max);
  if (plain.length !== 2) return plain;
  const words = text.split(" "),
    width = (pair) => Math.max(...pair.map((t) => x.measureText(t).width)),
    pairs = words.slice(1).map((_, i) => [words.slice(0, i + 1).join(" "), words.slice(i + 1).join(" ")]);
  return pairs.reduce((best, pair) => (width(pair) < width(best) ? pair : best), plain);
}
function dark(x, W, from, to, o) {
  const g = x.createLinearGradient(0, from, 0, to);
  g.addColorStop(0, `rgba(4,10,20,${o})`);
  g.addColorStop(1, "rgba(4,10,20,0)");
  x.fillStyle = g;
  x.fillRect(0, Math.min(0, from), W, Math.max(from, to));
}
// The clue stays from the moment the traveller arrives until the next stop, so it can be read and hides nothing.
export function clue(x, { trip, st, W, H, u }) {
  const i = Math.min(trip.stops.length - 1, st.leg + (st.kind === "stay" ? 1 : 0)),
    o = st.kind === "stay" || st.leg === 0 ? smooth(st.sec / 0.22) : 1,
    y = H * (H > W ? 0.15 : 0.1),
    tag = `CLUE ${i + 1} OF ${trip.stops.length}`,
    pop = 1 + 0.12 * (1 - o);
  x.save();
  dark(x, W, y, y + H * 0.24, 0.62);
  x.textAlign = "center";
  x.font = `800 ${34 * u}px ${FONT}`;
  const w = x.measureText(tag).width + 44 * u;
  x.fillStyle = "#ffd34d";
  pill(x, W / 2 - w / 2, y - 42 * u, w, 58 * u, 29 * u);
  x.fill();
  x.fillStyle = "#0b1626";
  x.fillText(tag, W / 2, y);
  shade(x, u);
  x.globalAlpha = o;
  x.fillStyle = "#fff";
  x.translate(W / 2, y + 108 * u);
  x.scale(pop, pop);
  x.font = `800 ${78 * u}px ${FONT}`;
  even(x, trip.stops[i].name, W * 0.86).forEach((t, k) => {
    fitFont(x, t, 800, 78 * u, W * 0.88);
    x.fillText(t, 0, k * 88 * u);
  });
  x.restore();
}
// The opening: the question is there from the first frame, because that frame is also the cover picture.
export function opening(x, view) {
  const { trip, st, W, H, u } = view;
  hero(x, view);
  x.save();
  x.globalAlpha = smooth(st.left / 0.4);
  dark(x, W, H * 0.24, H * 0.46, 0.58);
  shade(x, u);
  x.textAlign = "center";
  x.fillStyle = "#fff";
  x.font = `800 ${96 * u}px ${FONT}`;
  const l = even(x, split(trip.title)[1], W * 0.84),
    y = H * 0.23 - (l.length - 1) * 52 * u + (1 - smooth(st.sec / 0.5)) * 24 * u;
  l.forEach((s, i) => {
    fitFont(x, s, 800, 96 * u, W * 0.88);
    x.fillText(s, W / 2, y + i * 106 * u);
  });
  fitFont(x, ask(trip), 700, 60 * u, W * 0.84);
  x.fillStyle = "rgba(255,255,255,.9)";
  x.fillText(ask(trip), W / 2, y + l.length * 106 * u - 6 * u);
  x.restore();
}
// An emoji the title starts with, or else the ship of the trip, fills the middle and then shrinks towards the map.
function hero(x, { trip, st, W, H, u }) {
  const ship = trip.stops.map((s) => s.by).find((b) => FLAT[b]),
    [sign] = split(trip.title);
  if (!ship && !sign) return;
  const cy = H * 0.57,
    k = 1 - 0.72 * smooth((st.p - 0.5) / 0.36),
    g = x.createRadialGradient(W / 2, cy, 0, W / 2, cy, W * 0.8);
  g.addColorStop(0, "rgba(4,10,20,.55)");
  g.addColorStop(1, "rgba(4,10,20,0)");
  x.save();
  x.globalAlpha = 1 - smooth((st.p - 0.66) / 0.2);
  x.fillStyle = g;
  x.fillRect(0, 0, W, H);
  if (sign) emoji(x, sign, { size: 330 * u * k, px: W / 2, py: cy, turn: Math.sin(st.sec * 3) * 0.05 });
  else
    drawFlat(x, { id: ship, px: W / 2 + (st.p - 0.25) * 130 * u, py: cy + 60 * u, size: 660 * u * k, left: false, time: st.sec });
  x.restore();
}
function emoji(x, sign, { size, px, py, turn, o = 1, black = false }) {
  x.save();
  x.globalAlpha *= o;
  x.translate(px, py);
  x.rotate(turn);
  x.font = `${Math.round(size)}px ${EMOJI_FONT}`;
  x.textAlign = "center";
  x.textBaseline = "middle";
  if (black) x.filter = "brightness(0)";
  x.fillText(sign, 0, 0);
  x.restore();
}
// The closing map of a game: the last clue and 3, 2, 1, then the answer.
export function ending(x, view) {
  const { st, W, H } = view,
    g = x.createLinearGradient(0, H * 0.5, 0, H * 0.72);
  g.addColorStop(0, "rgba(4,10,20,0)");
  g.addColorStop(1, "rgba(4,10,20,.72)");
  x.save();
  x.globalAlpha = smooth(st.sec / 0.4);
  x.fillStyle = g;
  x.fillRect(0, H * 0.5, W, H * 0.5);
  x.restore();
  if (st.sec >= COUNTDOWN) return answer(x, view);
  clue(x, view);
  countdown(x, view);
}
function countdown(x, { trip, st, W, H, u }) {
  const left = (COUNTDOWN - st.sec) / (COUNTDOWN / 3),
    n = Math.ceil(left),
    p = n - left,
    y = foot(W, H, u) + 30 * u,
    ring = (part, color) => {
      x.strokeStyle = color;
      x.beginPath();
      x.arc(W / 2, y - 40 * u, 96 * u, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * part);
      x.stroke();
    };
  x.save();
  shade(x, u);
  x.textAlign = "center";
  x.fillStyle = "#fff";
  x.globalAlpha = smooth(st.sec / 0.25);
  fitFont(x, ask(trip), 800, 64 * u, W * 0.88);
  x.fillText(ask(trip), W / 2, y - 190 * u);
  x.lineWidth = 12 * u;
  x.lineCap = "round";
  ring(1, "rgba(255,255,255,.28)");
  ring(Math.max(0.001, 1 - p), "#fff");
  x.font = `800 ${Math.round((104 + 26 * (1 - smooth(p / 0.25))) * u)}px ${FONT}`;
  x.fillText(String(n), W / 2, y - 3 * u);
  x.restore();
}
// The name before the first comma lands big and the rest stands under it. A question brings more replies than totals do.
function answer(x, { trip, st, W, H, u }) {
  const sec = st.sec - COUNTDOWN,
    y = foot(W, H, u),
    [sign, name] = split(trip.endTitle || trip.title || "My trip"),
    [big, ...more] = name.split(", "),
    small = more.join(", "),
    pop = 1 + 0.3 * (1 - smooth(sec / 0.35)),
    question = `Which clue gave it away, 1 to ${trip.stops.length}?`;
  x.save();
  x.globalAlpha = smooth(sec / 0.2);
  shade(x, u);
  x.textAlign = "center";
  if (sign) burst(x, { sign, sec, W, H, u });
  x.fillStyle = "#fff";
  x.save();
  x.translate(W / 2, y - (small ? 92 * u : 0));
  x.scale(pop, pop);
  fitFont(x, big, 800, 132 * u, W * 0.9);
  x.fillText(big, 0, 0);
  x.restore();
  if (small) {
    fitFont(x, small, 700, 52 * u, W * 0.88);
    x.fillText(small, W / 2, y - 8 * u);
  }
  fitFont(x, question, 700, 46 * u, W * 0.86);
  x.fillStyle = "#ffd34d";
  x.fillText(question, W / 2, y + 88 * u);
  x.restore();
}
// The answer's emoji: one big in the middle, and a ring of small ones that fly out and fade. Bats fly over a red moon.
function burst(x, { sign, sec, W, H, u }) {
  const black = sign.startsWith(BAT),
    cy = H * 0.41,
    out = 1 - (1 - clamp(sec / 1.5, 0, 1)) ** 3,
    o = 1 - smooth((sec - 0.7) / 0.9),
    t = clamp(sec / 0.45, 0, 1),
    pop = t < 1 ? 1 + 0.35 * Math.sin(Math.PI * t) : 1;
  x.save();
  x.shadowColor = "transparent";
  for (let i = 0; i < 24 && o > 0; i++) {
    const a = i * 2.39996, // the golden angle spreads them evenly
      d = (260 + ((i * 137) % 620)) * u * out,
      at = { px: W / 2 + Math.cos(a) * d, py: cy + Math.sin(a) * d * 1.25, turn: Math.sin(i * 5) * 0.7 * out };
    emoji(x, sign, { ...at, size: (56 + ((i * 31) % 70)) * u, o, black });
  }
  if (black) moon(x, { cx: W / 2, cy, r: Math.max(1, 270 * u * smooth(sec / 0.4)), u });
  emoji(x, sign, { size: 230 * u * smooth(t / 0.6) * pop, px: W / 2, py: cy, turn: Math.sin(sec * 2.6) * 0.07, black });
  x.restore();
}
function moon(x, { cx, cy, r, u }) {
  const g = x.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r),
    disc = (a, b, c) => {
      x.beginPath();
      x.arc(a, b, c, 0, 7);
      x.fill();
    };
  g.addColorStop(0, "#ff5a3c");
  g.addColorStop(1, "#9c0f14");
  x.save();
  x.shadowColor = "rgba(255,40,20,.8)";
  x.shadowBlur = 90 * u;
  x.fillStyle = g;
  disc(cx, cy, r);
  x.shadowColor = "transparent";
  x.fillStyle = "rgba(90,8,10,.35)";
  for (const [a, b, c] of MOON_SPOTS) disc(cx + a * r, cy + b * r, c * r);
  x.restore();
}
