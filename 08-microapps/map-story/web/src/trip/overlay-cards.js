// The cards over the film: running distance, opening title, stop photo, closing totals and the map credit.
import { smooth } from "./plan.js";
import { FONT, clamp, fitFont, pill, shade } from "./ink.js";

export const CREDIT = "Map: ESA WorldCover 2021, Copernicus Sentinel · Roads: © OpenStreetMap contributors";
export const distance = (km, unit) => {
  const d = unit === "mi" ? km * 0.621371 : km;
  return `${d < 10 && d % 1 > 0.05 ? d.toFixed(1) : Math.round(d).toLocaleString("en-US")}`;
};

export function counter(x, { trip, st, W, H, u }) {
  const legOnly = trip.counter === "leg",
    big = (legOnly ? "+" : "") + distance(legOnly ? st.legKm : st.km, trip.unit),
    un = trip.unit === "mi" ? "mi" : "km",
    y = H - 250 * u;
  x.save();
  x.globalAlpha = st.leg === 0 && st.kind === "move" ? smooth(st.sec / 0.5) : 1;
  shade(x, u);
  x.fillStyle = "#fff";
  x.textAlign = "left";
  x.font = `800 ${104 * u}px ${FONT}`;
  x.fontVariantNumeric = "tabular-nums";
  const w = x.measureText(big).width;
  x.font = `700 ${44 * u}px ${FONT}`;
  const w2 = x.measureText(un).width,
    l = W / 2 - (w + w2 + 14 * u) / 2;
  x.fillText(un, l + w + 14 * u, y);
  x.font = `800 ${104 * u}px ${FONT}`;
  x.fillText(big, l, y);
  if (st.kind !== "jump") {
    const a = trip.stops[st.leg],
      b = trip.stops[st.leg + 1],
      text = `${a.name}  →  ${b.name}`;
    fitFont(x, text, 600, 32 * u, W * 0.84);
    x.textAlign = "center";
    x.fillStyle = "rgba(255,255,255,.88)";
    x.fillText(text, W / 2, y + 56 * u);
  }
  x.restore();
}
function lines(x, text, max) {
  const out = [];
  let cur = "";
  for (const w of text.split(/\s+/)) {
    const n = cur ? `${cur} ${w}` : w;
    if (x.measureText(n).width > max && cur) {
      out.push(cur);
      cur = w;
    } else cur = n;
  }
  out.push(cur);
  return out.slice(0, 3);
}
export function title(x, { trip, st, W, H, u }) {
  const o = Math.min(smooth(st.sec / 0.35), smooth(st.left / 0.4));
  x.save();
  x.globalAlpha = o;
  shade(x, u);
  x.textAlign = "center";
  x.fillStyle = "#fff";
  x.font = `800 ${96 * u}px ${FONT}`;
  const l = lines(x, trip.title, W * 0.84),
    y = H * 0.23 - (l.length - 1) * 52 * u - (1 - smooth(st.sec / 0.5)) * -24 * u;
  l.forEach((s, i) => {
    fitFont(x, s, 800, 96 * u, W * 0.88);
    x.fillText(s, W / 2, y + i * 106 * u);
  });
  if (trip.subtitle) {
    fitFont(x, trip.subtitle, 600, 40 * u, W * 0.84);
    x.fillStyle = "rgba(255,255,255,.9)";
    x.fillText(trip.subtitle, W / 2, y + l.length * 106 * u - 24 * u);
  }
  x.restore();
}
export function recap(x, { trip, plan, st, W, H, u }) {
  const o = smooth((st.sec - 0.9) / 0.5),
    k = smooth((st.sec - 0.9) / 1.3),
    un = trip.unit === "mi" ? "miles" : "km";
  if (o <= 0) return;
  const cc = new Set(trip.stops.map((s) => s.cc).filter(Boolean)).size,
    stats = [
      [distance(plan.km * k, trip.unit), un],
      [String(Math.round(plan.places * k)), plan.places === 1 ? "place" : "places"],
    ];
  if (cc > 1) stats.push([String(Math.round(cc * k)), "countries"]);
  x.save();
  x.globalAlpha = o;
  shade(x, u);
  x.textAlign = "center";
  x.fillStyle = "#fff";
  const y = H - 330 * u,
    name = trip.endTitle || trip.title || "My trip";
  fitFont(x, name, 800, 78 * u, W * 0.88);
  x.fillText(name, W / 2, y);
  const cw = Math.min(W * 0.3, 300 * u);
  stats.forEach(([a, b], i) => {
    const cx = W / 2 + (i - (stats.length - 1) / 2) * cw;
    fitFont(x, a, 800, 66 * u, cw * 0.92);
    x.fillStyle = "#fff";
    x.fillText(a, cx, y + 92 * u);
    x.font = `600 ${30 * u}px ${FONT}`;
    x.fillStyle = "rgba(255,255,255,.82)";
    x.fillText(b, cx, y + 132 * u);
  });
  x.restore();
}
export function photo(x, { trip, st, W, H, u, photos }) {
  const s = trip.stops[st.leg + 1],
    im = s && s.photo && photos ? photos(s.photo) : null;
  if (!im) return;
  const o = Math.min(smooth(st.sec / 0.35), smooth(st.left / 0.35)),
    w = Math.min(W * 0.56, 620 * u),
    ph = clamp((w * im.height) / im.width, w * 0.6, w * 1.25),
    l = W / 2 - w / 2,
    t = H * 0.5 + 40 * u + (1 - o) * 60 * u;
  x.save();
  x.globalAlpha = o;
  x.translate(W / 2, t + ph / 2);
  x.rotate(-0.03);
  x.translate(-W / 2, -(t + ph / 2));
  shade(x, u * 1.6);
  x.fillStyle = "#fff";
  pill(x, l - 16 * u, t - 16 * u, w + 32 * u, ph + 32 * u, 18 * u);
  x.fill();
  x.shadowColor = "transparent";
  pill(x, l, t, w, ph, 8 * u);
  x.clip();
  const k = Math.max(w / im.width, ph / im.height);
  x.drawImage(im, l + (w - im.width * k) / 2, t + (ph - im.height * k) / 2, im.width * k, im.height * k);
  x.restore();
}
export function credit(x, { W, H, u, mark }) {
  x.textAlign = "center";
  x.fillStyle = "rgba(255,255,255,.72)";
  fitFont(x, CREDIT, 500, 19 * u, W * 0.94);
  x.fillText(CREDIT, W / 2, H - 26 * u);
  if (mark) {
    x.save();
    shade(x, u);
    x.textAlign = "left";
    x.font = `700 ${30 * u}px ${FONT}`;
    x.fillStyle = "rgba(255,255,255,.92)";
    x.fillText(mark, 40 * u, 74 * u);
    x.restore();
  }
}
