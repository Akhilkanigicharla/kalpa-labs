// Words over the map: stop names with flag and country, arrival ring, running distance, opening title, closing card, map credit.
import { COUNTDOWN, smooth } from "./plan.js";
import { FLAT, drawFlat } from "./flat.js";

const FONT = '"IBM Plex Sans","Noto Sans Telugu","Noto Sans Devanagari",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
export const CREDIT = "Map: ESA WorldCover 2021, Copernicus Sentinel · Roads: © OpenStreetMap contributors";
export const distance = (km, unit) => { const d = unit === "mi" ? km * 0.621371 : km; return `${(d < 10 && d % 1 > 0.05 ? d.toFixed(1) : Math.round(d).toLocaleString("en-US"))}`; };

function pill(x, l, t, w, h, r) { x.beginPath(); x.moveTo(l + r, t); x.arcTo(l + w, t, l + w, t + h, r); x.arcTo(l + w, t + h, l, t + h, r); x.arcTo(l, t + h, l, t, r); x.arcTo(l, t, l + w, t, r); x.closePath(); }
function fitFont(x, text, weight, size, max) { x.font = `${weight} ${size}px ${FONT}`; const w = x.measureText(text).width; if (w > max) { size *= max / w; x.font = `${weight} ${size}px ${FONT}`; } return size; }

// project(stop) -> {x, y, seen}. flags(cc) -> image or null.
export function drawOverlay(x, { trip, plan, st, W, H, project, rider, seat = new Map(), flags, countries, photos, mark }) {
  const u = Math.min(W, H) / 1080, home = trip.stops[0];
  x.save(); x.textBaseline = "alphabetic"; x.lineJoin = "round";
  // darker edges keep white words readable on bright ground
  const g = x.createLinearGradient(0, H * 0.62, 0, H); g.addColorStop(0, "rgba(4,10,20,0)"); g.addColorStop(1, "rgba(4,10,20,.62)"); x.fillStyle = g; x.fillRect(0, H * 0.62, W, H * 0.38);
  const g2 = x.createLinearGradient(0, 0, 0, H * 0.2); g2.addColorStop(0, "rgba(4,10,20,.34)"); g2.addColorStop(1, "rgba(4,10,20,0)"); x.fillStyle = g2; x.fillRect(0, 0, W, H * 0.2);

  const reached = new Set(); trip.stops.forEach((_, i) => { if (i === 0 || i <= (st.kind === "stay" ? st.leg + 1 : st.leg)) reached.add(i); });
  for (const i of reached) { const p = project(trip.stops[i]); if (p.seen) dot(x, p, u * (st.kind === "recap" ? 0.8 : 1)); }
  for (const { i, o } of st.labels) if (!reached.has(i)) { const p = project(trip.stops[i]); if (p.seen) { x.globalAlpha = o; x.lineWidth = 5 * u; x.strokeStyle = "#fff"; x.fillStyle = "rgba(6,12,24,.55)"; x.beginPath(); x.ellipse(p.x, p.y, 11 * u, 11 * u, 0, 0, 7); x.fill(); x.stroke(); x.globalAlpha = 1; } }
  if (st.pulse) { const p = project(trip.stops[st.pulse.stop]); if (p.seen) for (const d of [0, 0.22]) { const q = (st.pulse.p - d) / 0.75; if (q > 0 && q < 1) { x.strokeStyle = `rgba(255,255,255,${0.95 * (1 - q)})`; x.lineWidth = u * (7 - 4 * q); x.beginPath(); x.ellipse(p.x, p.y, u * (14 + 62 * smooth(q)), u * (14 + 62 * smooth(q)) * p.squash, 0, 0, 7); x.stroke(); } } }

  if (rider && FLAT[rider.id]) drawFlat(x, { id: rider.id, px: rider.x, py: rider.y, size: rider.size * 1.25, left: rider.left, time: st.time });

  // names: newest first, a later label never covers an earlier one
  // things a label must not sit on: every other stop's dot, and the vehicle
  const guards = [...reached].map((i) => ({ i, p: project(trip.stops[i]) })).filter((q) => q.p.seen).map(({ i, p }) => { const r = 15 * u, twin = trip.stops[i]; return { i, name: twin.name, box: [p.x - r, p.y - r, p.x + r, p.y + r] }; });
  const taken = rider ? [[rider.x - rider.size * 0.5, rider.y - rider.size * 0.5, rider.x + rider.size * 0.5, rider.y + rider.size * 0.42]] : [], order = st.labels.slice().sort((a, b) => b.o - a.o || b.i - a.i), named = new Set();
  if (st.kind === "recap") order.sort((a, b) => (a.i === 0 ? -1 : b.i === 0 ? 1 : b.i - a.i));
  if (!trip.guess) for (const { i, o } of order) {
    const s = trip.stops[i], id = `${s.name}|${s.lng.toFixed(2)}`;
    if (named.has(id)) continue; named.add(id);
    const p = project(s); if (!p.seen || p.x < -200 * u || p.x > W + 200 * u) continue;
    const small = st.kind === "recap" ? 0.62 : 1, size = fitFont(x, s.name, 750, (trip.guess ? 60 : 46) * u * small, W * (trip.guess ? 0.8 : 0.62)), w = x.measureText(s.name).width, sub = trip.flags !== false && s.cc && small === 1, fw = 34 * u, cn = countries(s.cc);
    const bw = Math.max(w, 0) + 44 * u * small, bh = (sub ? size + 42 * u : size + 20 * u * small);
    const spot = place(seat, i, { p, bw, bh, u: u * small, W, H, taken: taken.concat(guards.filter((q) => q.i !== i && q.name !== s.name).map((q) => q.box)), time: st.time, tight: st.kind === "recap" });
    if (!spot) continue;
    const t = spot.y, l = spot.x;
    taken.push([l, t, l + bw, t + bh]); x.globalAlpha = o; const rise = (1 - o) * 14 * u;
    x.fillStyle = "rgba(8,14,26,.72)"; pill(x, l, t + rise, bw, bh, Math.min(bh / 2, 22 * u)); x.fill();
    x.fillStyle = "#fff"; x.textAlign = "center"; x.fillText(s.name, l + bw / 2, t + rise + size * 0.9 + 6 * u * small);
    if (sub) { x.font = `600 ${22 * u}px ${FONT}`; const cw = Math.min(x.measureText(cn).width, bw - fw - 30 * u), f = flags(s.cc), tw = cw + (f ? fw + 10 * u : 0), sx = l + bw / 2 - tw / 2, y = t + rise + size + 32 * u; if (f) { x.save(); pill(x, sx, y - 20 * u, fw, 25 * u, 4 * u); x.clip(); x.drawImage(f, sx, y - 20 * u, fw, 25 * u); x.restore(); } x.textAlign = "left"; x.fillStyle = "rgba(255,255,255,.86)"; x.fillText(cn, sx + (f ? fw + 10 * u : 0), y, cw + 2); }
    x.globalAlpha = 1;
  }

  if (st.kind === "move" || st.kind === "stay" || st.kind === "jump") { counter(x, { trip, st, W, H, u }); if (trip.guess) clue(x, { trip, st, W, H, u }); }
  if (st.kind === "stay") photo(x, { trip, st, W, H, u, photos });
  if (st.kind === "intro" && trip.guess && trip.title) hero(x, { trip, st, W, H, u });
  if (st.kind === "intro" && trip.title) title(x, { trip, st, W, H, u });
  if (st.kind === "recap") recap(x, { trip, plan, st, W, H, u, home });
  credit(x, { W, H, u, mark });
  x.restore();
}
// Where a label goes: above its own dot, else right, left or below, whichever is free. It stays where it was while that works,
// and glides when it must move, so labels don't hop between frames.
function place(seat, i, { p, bw, bh, u, W, H, taken, time, tight }) {
  const g = 26 * u, all = [[-bw / 2, -bh - g], [g, -bh / 2], [-bw - g, -bh / 2], [-bw / 2, g], [g, -bh - g * 0.4], [-bw - g, -bh - g * 0.4], [g, g * 0.4], [-bw - g, g * 0.4], [-bw / 2, -bh - g * 4.6], [-bw / 2, g * 3.4]];
  const was = seat.get(i), fresh = !was || Math.abs(time - was.time) > 0.2, at = ([dx, dy]) => ({ x: clamp(p.x + dx, 32 * u, W - bw - 32 * u), y: clamp(p.y + dy, 16 * u, H - bh - 16 * u) });
  const free = (k) => { const q = at(all[k]); if (tight && (Math.abs(q.x - p.x - all[k][0]) > 2 || Math.abs(q.y - p.y - all[k][1]) > 2)) return false; return !taken.some((b) => q.x < b[2] && q.x + bw > b[0] && q.y < b[3] && q.y + bh > b[1]); };
  const list = all.map((_, k) => k).slice(0, tight ? 8 : 10); let k = !fresh && free(was.k) ? was.k : list.find(free);
  if (k === undefined) { if (tight) return null; k = fresh ? 0 : was.k; }
  const w = at(all[k]), off = { x: w.x - p.x, y: w.y - p.y }, f = fresh ? 1 : 1 - Math.exp(-Math.abs(time - was.time) * 9);
  const now = { k, time, dx: fresh ? off.x : was.dx + (off.x - was.dx) * f, dy: fresh ? off.y : was.dy + (off.y - was.dy) * f }; seat.set(i, now); return { x: p.x + now.dx, y: p.y + now.dy };
}
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
function dot(x, p, u) { x.fillStyle = "rgba(6,12,24,.85)"; x.beginPath(); x.ellipse(p.x, p.y, 13 * u, 13 * u, 0, 0, 7); x.fill(); x.fillStyle = "#fff"; x.beginPath(); x.ellipse(p.x, p.y, 8.5 * u, 8.5 * u, 0, 0, 7); x.fill(); }
function shade(x, u) { x.shadowColor = "rgba(0,0,0,.55)"; x.shadowBlur = 18 * u; x.shadowOffsetY = 2 * u; }
const lift = (trip, W, H, u) => (trip.guess && H > W ? 170 * u : 0); // keeps the words clear of the caption that phone apps draw over the bottom
function counter(x, { trip, st, W, H, u }) {
  const legOnly = trip.counter === "leg", big = (legOnly ? "+" : "") + distance(legOnly ? st.legKm : st.km, trip.unit), un = trip.unit === "mi" ? "mi" : "km", y = H - 250 * u - lift(trip, W, H, u);
  x.save(); x.globalAlpha = st.leg === 0 && st.kind === "move" ? smooth(st.sec / 0.5) : 1; shade(x, u); x.fillStyle = "#fff"; x.textAlign = "left";
  x.font = `800 ${104 * u}px ${FONT}`; x.fontVariantNumeric = "tabular-nums"; const w = x.measureText(big).width; x.font = `700 ${44 * u}px ${FONT}`; const w2 = x.measureText(un).width, l = W / 2 - (w + w2 + 14 * u) / 2;
  x.fillText(un, l + w + 14 * u, y); x.font = `800 ${104 * u}px ${FONT}`; x.fillText(big, l, y);
  if (st.kind !== "jump" && !trip.guess) { const a = trip.stops[st.leg], b = trip.stops[st.leg + 1], text = `${a.name}  →  ${b.name}`; fitFont(x, text, 600, 32 * u, W * 0.84); x.textAlign = "center"; x.fillStyle = "rgba(255,255,255,.88)"; x.fillText(text, W / 2, y + 56 * u); }
  x.restore();
}
function lines(x, text, max) { const out = []; let cur = ""; for (const w of text.split(/[ \n\t]+/)) { const n = cur ? `${cur} ${w}` : w; if (x.measureText(n).width > max && cur) { out.push(cur); cur = w; } else cur = n; } out.push(cur); return out.slice(0, 3); }
function title(x, { trip, st, W, H, u }) {
  const o = Math.min(trip.guess ? 1 : smooth(st.sec / 0.35), smooth(st.left / 0.4)); x.save(); x.globalAlpha = o;
  if (trip.guess) { const g = x.createLinearGradient(0, H * 0.24, 0, H * 0.46); g.addColorStop(0, "rgba(4,10,20,.58)"); g.addColorStop(1, "rgba(4,10,20,0)"); x.fillStyle = g; x.fillRect(0, 0, W, H * 0.46); }
  shade(x, u); x.textAlign = "center"; x.fillStyle = "#fff"; x.font = `800 ${96 * u}px ${FONT}`;
  const l = (trip.guess ? even(x, trip.title.match(EMOJI)[2], W * 0.84) : lines(x, trip.title, W * 0.84)), y = H * 0.23 - (l.length - 1) * 52 * u - (1 - smooth(st.sec / 0.5)) * -24 * u; l.forEach((s, i) => { fitFont(x, s, 800, 96 * u, W * 0.88); x.fillText(s, W / 2, y + i * 106 * u); });
  if (trip.subtitle) { fitFont(x, trip.subtitle, trip.guess ? 700 : 600, (trip.guess ? 60 : 40) * u, W * 0.84); x.fillStyle = "rgba(255,255,255,.9)"; x.fillText(trip.subtitle, W / 2, y + l.length * 106 * u - (trip.guess ? 6 : 24) * u); } x.restore();
}
const ask = (trip) => trip.subtitle || "Can you guess this trip?";
// Guessing game: the question and 3, 2, 1 over the whole route, then the answer.
function countdown(x, { trip, st, W, H, u }) {
  const left = (COUNTDOWN - st.sec) / (COUNTDOWN / 3), n = Math.ceil(left), p = n - left, y = H - 300 * u - lift(trip, W, H, u); x.save(); shade(x, u); x.textAlign = "center"; x.fillStyle = "#fff"; x.globalAlpha = smooth(st.sec / 0.25);
  fitFont(x, ask(trip), 800, 64 * u, W * 0.88); x.fillText(ask(trip), W / 2, y - 190 * u);
  x.lineWidth = 12 * u; x.lineCap = "round"; x.strokeStyle = "rgba(255,255,255,.28)"; x.beginPath(); x.arc(W / 2, y - 40 * u, 96 * u, 0, 2 * Math.PI); x.stroke(); x.strokeStyle = "#fff"; x.beginPath(); x.arc(W / 2, y - 40 * u, 96 * u, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * Math.max(0.001, 1 - p)); x.stroke();
  x.font = `800 ${Math.round((104 + 26 * (1 - smooth(p / 0.25))) * u)}px ${FONT}`; x.fillText(String(n), W / 2, y - 3 * u); x.restore();
}
// An answer that starts with an emoji throws it across the map: one big, and a ring of small ones that fly out and fade.
const EMOJI = /^((?:\p{Extended_Pictographic}(?:\uFE0F|\u200D|\p{Emoji_Modifier})*)*)\s*(.*)$/su;
function burst(x, { sign, sec, W, H, u }) {
  const night = sign.startsWith("\u{1F987}"), cy = H * 0.41, put = (size, px, py, turn, o) => { x.save(); x.globalAlpha = o; x.translate(px, py); x.rotate(turn); x.font = `${Math.round(size)}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",${FONT}`; x.textBaseline = "middle"; if (night) x.filter = "brightness(0)"; x.fillText(sign, 0, 0); x.restore(); };
  const out = 1 - (1 - clamp(sec / 1.5, 0, 1)) ** 3, fade = 1 - smooth((sec - 0.7) / 0.9); x.shadowColor = "transparent";
  if (fade > 0) for (let i = 0; i < 24; i++) { const a = i * 2.39996, d = (260 + (i * 137) % 620) * u * out; put((56 + (i * 31) % 70) * u, W / 2 + Math.cos(a) * d, cy + Math.sin(a) * d * 1.25, Math.sin(i * 5) * 0.7 * out, fade); }
  if (night) { const r = 270 * u * smooth(sec / 0.4), m = x.createRadialGradient(W / 2 - r * 0.3, cy - r * 0.3, r * 0.1, W / 2, cy, r); m.addColorStop(0, "#ff5a3c"); m.addColorStop(1, "#9c0f14"); x.save(); x.shadowColor = "rgba(255,40,20,.8)"; x.shadowBlur = 90 * u; x.fillStyle = m; x.beginPath(); x.arc(W / 2, cy, Math.max(1, r), 0, 7); x.fill(); x.shadowColor = "transparent"; x.fillStyle = "rgba(90,8,10,.35)"; for (const [a, b, c] of [[-0.45, -0.4, 0.17], [0.5, -0.5, 0.11], [0.58, 0.3, 0.2], [-0.62, 0.32, 0.13], [-0.1, 0.72, 0.15], [0.1, -0.74, 0.09]]) { x.beginPath(); x.arc(W / 2 + a * r, cy + b * r, c * r, 0, 7); x.fill(); } x.restore(); }
  const t = clamp(sec / 0.45, 0, 1), pop = t < 1 ? 1 + 0.35 * Math.sin(Math.PI * t) : 1; put(230 * u * smooth(t / 0.6) * pop, W / 2, cy, Math.sin(sec * 2.6) * 0.07, 1); shade(x, u);
}
// Two lines of about the same length read better than one long line and a lone word.
function even(x, text, max) { const n = lines(x, text, max); if (n.length !== 2) return n; const w = text.split(" "); let best = n, low = Infinity; for (let i = 1; i < w.length; i++) { const p = [w.slice(0, i).join(" "), w.slice(i).join(" ")], m = Math.max(...p.map((t) => x.measureText(t).width)); if (m < low) { low = m; best = p; } } return best; }
// In a guessing game one clue stands at the top from the moment the traveller arrives until the next one, so it can be read and hides nothing.
function clue(x, { trip, st, W, H, u }) {
  const i = Math.min(trip.stops.length - 1, st.leg + (st.kind === "stay" ? 1 : 0)), s = st.kind === "stay" || st.leg === 0 ? st.sec : 9, o = smooth(s / 0.22), up = H > W ? 0.15 : 0.1, g = x.createLinearGradient(0, H * up, 0, H * (up + 0.24));
  g.addColorStop(0, "rgba(4,10,20,.62)"); g.addColorStop(1, "rgba(4,10,20,0)"); x.save(); x.fillStyle = g; x.fillRect(0, 0, W, H * (up + 0.24)); x.textAlign = "center";
  const tag = `CLUE ${i + 1} OF ${trip.stops.length}`; x.font = `800 ${34 * u}px ${FONT}`; const tw = x.measureText(tag).width + 44 * u; x.fillStyle = "#ffd34d"; pill(x, W / 2 - tw / 2, H * up - 42 * u, tw, 58 * u, 29 * u); x.fill(); x.fillStyle = "#0b1626"; x.fillText(tag, W / 2, H * up);
  shade(x, u); x.globalAlpha = o; x.fillStyle = "#fff"; const pop = 1 + 0.12 * (1 - o); x.translate(W / 2, H * up + 108 * u); x.scale(pop, pop); x.font = `800 ${78 * u}px ${FONT}`; even(x, trip.stops[i].name, W * 0.86).forEach((t, k) => { fitFont(x, t, 800, 78 * u, W * 0.88); x.fillText(t, 0, k * 88 * u); }); x.restore();
}
// The opening of a game: the ship of the trip, or an emoji the title starts with, fills the middle and then shrinks towards the map.
function hero(x, { trip, st, W, H, u }) {
  const by = trip.stops.map((s) => s.by).find((b) => FLAT[b]), sign = trip.title.match(EMOJI)[1]; if (!by && !sign) return;
  const out = smooth((st.p - 0.5) / 0.36), cy = H * 0.57, k = 1 - 0.72 * out, g = x.createRadialGradient(W / 2, cy, 0, W / 2, cy, W * 0.8); x.save(); x.globalAlpha = 1 - smooth((st.p - 0.66) / 0.2);
  g.addColorStop(0, "rgba(4,10,20,.55)"); g.addColorStop(1, "rgba(4,10,20,0)"); x.fillStyle = g; x.fillRect(0, 0, W, H);
  if (sign) { x.translate(W / 2, cy); x.scale(k, k); x.rotate(Math.sin(st.sec * 3) * 0.05); x.font = `${Math.round(330 * u)}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",${FONT}`; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(sign, 0, 0); }
  else drawFlat(x, { id: by, px: W / 2 + (st.p - 0.25) * 130 * u, py: cy + 60 * u, size: 660 * u * k, left: false, time: st.sec }); x.restore();
}
function recap(x, { trip, plan, st, W, H, u }) {
  if (trip.guess) { const g = x.createLinearGradient(0, H * 0.5, 0, H * 0.72); g.addColorStop(0, "rgba(4,10,20,0)"); g.addColorStop(1, "rgba(4,10,20,.72)"); x.save(); x.globalAlpha = smooth(st.sec / 0.4); x.fillStyle = g; x.fillRect(0, H * 0.5, W, H * 0.5); x.restore(); }
  if (trip.guess && st.sec < COUNTDOWN) { clue(x, { trip, st, W, H, u }); return countdown(x, { trip, st, W, H, u }); }
  const sec = trip.guess ? st.sec - COUNTDOWN + 0.9 : st.sec, o = smooth((sec - 0.9) / (trip.guess ? 0.2 : 0.5)), k = trip.guess ? 1 : smooth((sec - 0.9) / 1.3), un = trip.unit === "mi" ? "miles" : "km"; if (o <= 0) return;
  const cc = new Set(trip.stops.map((s) => s.cc).filter(Boolean)).size, stats = [[distance(plan.km * k, trip.unit), un], [String(Math.round(plan.places * k)), plan.places === 1 ? "place" : "places"]]; if (cc > 1) stats.push([String(Math.round(cc * k)), "countries"]);
  x.save(); x.globalAlpha = o; shade(x, u); x.textAlign = "center"; x.fillStyle = "#fff"; const y = H - 330 * u - lift(trip, W, H, u), [, sign, name] = (trip.endTitle || trip.title || "My trip").match(trip.guess ? EMOJI : /^()(.*)$/su); 
  if (sign) burst(x, { sign, sec: sec - 0.9, W, H, u });
  if (trip.guess) { // the answer lands big: the name first, and what follows its first comma on a smaller line
    const [big, ...more] = name.split(", "), small = more.join(", "), pop = 1 + 0.3 * (1 - smooth((sec - 0.9) / 0.35)); x.save(); x.translate(W / 2, y - (small ? 92 * u : 0)); x.scale(pop, pop); fitFont(x, big, 800, 132 * u, W * 0.9); x.fillText(big, 0, 0); x.restore();
    if (small) { fitFont(x, small, 700, 52 * u, W * 0.88); x.fillText(small, W / 2, y - 8 * u); }
    const n = trip.stops.length; x.font = `700 ${46 * u}px ${FONT}`; const t = `Which clue gave it away, 1 to ${n}?`; fitFont(x, t, 700, 46 * u, W * 0.86); x.fillStyle = "#ffd34d"; x.fillText(t, W / 2, y + 88 * u); x.restore(); return; // a question under the answer brings more replies than the kilometres do
  } else { fitFont(x, name, 800, 78 * u, W * 0.88); x.fillText(name, W / 2, y); }
  const cw = Math.min(W * 0.3, 300 * u); stats.forEach(([a, b], i) => { const cx = W / 2 + (i - (stats.length - 1) / 2) * cw; fitFont(x, a, 800, 66 * u, cw * 0.92); x.fillStyle = "#fff"; x.fillText(a, cx, y + 92 * u); x.font = `600 ${30 * u}px ${FONT}`; x.fillStyle = "rgba(255,255,255,.82)"; x.fillText(b, cx, y + 132 * u); }); x.restore();
}
function photo(x, { trip, st, W, H, u, photos }) {
  const s = trip.stops[st.leg + 1], im = s && s.photo && photos ? photos(s.photo) : null; if (!im) return;
  const o = Math.min(smooth(st.sec / 0.35), smooth(st.left / 0.35)), w = Math.min(W * 0.56, 620 * u), ph = clamp(w * im.height / im.width, w * 0.6, w * 1.25), l = W / 2 - w / 2, t = H * 0.5 + 40 * u + (1 - o) * 60 * u;
  x.save(); x.globalAlpha = o; x.translate(W / 2, t + ph / 2); x.rotate(-0.03); x.translate(-W / 2, -(t + ph / 2)); shade(x, u * 1.6); x.fillStyle = "#fff"; pill(x, l - 16 * u, t - 16 * u, w + 32 * u, ph + 32 * u, 18 * u); x.fill(); x.shadowColor = "transparent"; pill(x, l, t, w, ph, 8 * u); x.clip();
  const k = Math.max(w / im.width, ph / im.height); x.drawImage(im, l + (w - im.width * k) / 2, t + (ph - im.height * k) / 2, im.width * k, im.height * k); x.restore();
}
function credit(x, { W, H, u, mark }) {
  x.textAlign = "center"; x.fillStyle = "rgba(255,255,255,.72)"; fitFont(x, CREDIT, 500, 19 * u, W * 0.94); x.fillText(CREDIT, W / 2, H - 26 * u);
  if (mark) { x.save(); shade(x, u); x.textAlign = "left"; x.font = `700 ${30 * u}px ${FONT}`; x.fillStyle = "rgba(255,255,255,.92)"; x.fillText(mark, 40 * u, 74 * u); x.restore(); }
}
