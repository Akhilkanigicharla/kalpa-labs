// Words on the frame: caption card, rolling number, ink stamp, word-by-word subtitle, credit, legend and the free-tier mark.
// u = 1% of the frame's short side. Text never goes under 2.2% of the frame height (Harrower 2003: bigger text on screens).
import { font, rng } from "./paper.js";
import { rollDigits, humanNumber } from "../story/format.js";
import { easeOut, clamp01 } from "../geo/project.js";
import { classColor, classify } from "./map.js";

export const subSize = (u) => 4.6 * u;

// Greedy line wrap by measured width (canvas shapes Telugu and Hindi itself).
export function wrap(ctx, words, maxW) {
  const lines = [[]];
  let w = 0;
  const space = ctx.measureText(" ").width;
  words.forEach((word, i) => {
    const ww = ctx.measureText(word).width;
    if (lines[lines.length - 1].length && w + space + ww > maxW) { lines.push([]); w = 0; }
    lines[lines.length - 1].push(i);
    w += (w ? space : 0) + ww;
  });
  return lines;
}

// Which word is being "spoken" at local time: words spread over 10%..92% of the scene.
export function wordIndex(n, local, dur) {
  const p = clamp01((local / dur - 0.1) / 0.82);
  return Math.min(n - 1, Math.floor(p * n));
}

export function drawSubtitle(ctx, { text, local, dur, W, H, u, theme }) {
  const words = String(text).split(/\s+/).filter(Boolean);
  if (!words.length) return;
  ctx.save();
  ctx.font = font(600, subSize(u));
  const maxW = W * 0.84, lineH = subSize(u) * 1.35;
  const lines = wrap(ctx, words, maxW);
  const cur = wordIndex(words.length, local, dur);
  const li = Math.max(0, lines.findIndex((l) => l.includes(cur)));
  const show = lines.slice(Math.max(0, Math.min(li, lines.length - 2)), Math.max(0, Math.min(li, lines.length - 2)) + 2);
  const space = ctx.measureText(" ").width;
  const baseY = H * (H > W ? 0.8 : 0.86) - (show.length - 1) * lineH;
  const widths = show.map((l) => l.reduce((a, i, k) => a + ctx.measureText(words[i]).width + (k ? space : 0), 0));
  const boxW = Math.max(...widths) + 3 * u;
  ctx.fillStyle = theme.subtitleBg;
  ctx.beginPath();
  const bx = (W - boxW) / 2, by = baseY - lineH * 0.8, bh = lineH * show.length + u;
  ctx.roundRect ? ctx.roundRect(bx, by, boxW, bh, 1.2 * u) : ctx.rect(bx, by, boxW, bh);
  ctx.fill();
  ctx.textBaseline = "alphabetic";
  ctx.textAlign = "left";
  show.forEach((l, k) => {
    let x = (W - widths[k]) / 2;
    for (const i of l) {
      ctx.fillStyle = i === cur ? theme.current : theme.subtitle;
      ctx.globalAlpha = i > cur ? 0.35 : 1;
      ctx.fillText(words[i], x, baseY + k * lineH);
      x += ctx.measureText(words[i]).width + space;
    }
  });
  ctx.restore();
}

export function drawCard(ctx, { card, local, W, H, u, theme, appear }) {
  const a = appear(local, card.at || 0, 0.6);
  if (a <= 0) return;
  ctx.save();
  ctx.font = font(700, 4 * u, "serif");
  const words = card.text.split(/\s+/), lines = wrap(ctx, words, W * 0.74);
  const lh = 5 * u, w = Math.max(...lines.map((l) => ctx.measureText(l.map((i) => words[i]).join(" ")).width)) + 6 * u, h = lines.length * lh + 4 * u;
  const y0 = card.pos === "bottom" ? H * 0.6 : card.pos === "center" ? (H - h) / 2 : H * (H > W ? 0.09 : 0.07);
  const y = y0 - (1 - easeOut(a)) * 6 * u, x = (W - w) / 2;
  ctx.globalAlpha = a;
  ctx.translate(W / 2, y + h / 2);
  ctx.rotate(-0.012);
  ctx.translate(-W / 2, -(y + h / 2));
  ctx.fillStyle = "rgba(0,0,0,.15)";
  ctx.fillRect(x + 0.6 * u, y + 0.8 * u, w, h);
  ctx.fillStyle = theme.card;
  const r = rng(card.text.length + 3);
  ctx.beginPath();
  ctx.moveTo(x, y); ctx.lineTo(x + w, y); ctx.lineTo(x + w, y + h);
  for (let tx = x + w; tx > x; tx -= 1.4 * u) ctx.lineTo(tx, y + h - r() * 0.9 * u); // torn bottom edge
  ctx.lineTo(x, y + h); ctx.closePath(); ctx.fill();
  ctx.fillStyle = theme.ink;
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  lines.forEach((l, k) => ctx.fillText(l.map((i) => words[i]).join(" "), W / 2, y + 2 * u + k * lh));
  ctx.restore();
}

export function drawNumber(ctx, { number, local, W, H, u, theme, appear }) {
  const a = appear(local, number.at || 0, 0.3);
  if (a <= 0) return;
  const p = easeOut(clamp01((local - (number.at || 0)) / 1.6));
  const parts = rollDigits(number.value, p);
  ctx.save();
  const size = 11 * u;
  ctx.font = font(700, size, "serif");
  const cw = ctx.measureText("0").width;
  const widths = parts.map((q) => (q.ch != null ? ctx.measureText(q.ch).width : cw));
  const total = widths.reduce((s, w) => s + w, 0);
  const y = number.pos === "top" ? H * 0.22 : number.pos === "bottom" ? H * 0.62 : H * 0.42;
  let x = (W - total) / 2;
  ctx.globalAlpha = a;
  ctx.fillStyle = theme.ink;
  ctx.textBaseline = "middle";
  ctx.textAlign = "left";
  ctx.save();
  ctx.beginPath(); ctx.rect(0, y - size * 0.62, W, size * 1.24); ctx.clip();
  parts.forEach((q, i) => {
    if (q.ch != null) ctx.fillText(q.ch, x, y);
    else {
      const d = Math.floor(q.roll) % 10, f = q.roll - Math.floor(q.roll);
      ctx.fillText(String(d), x, y - f * size);
      if (f > 0.001) ctx.fillText(String((d + 1) % 10), x, y + (1 - f) * size);
    }
    x += widths[i];
  });
  ctx.restore();
  if (number.label) {
    ctx.font = font(600, 3.4 * u);
    ctx.fillStyle = theme.muted;
    ctx.textAlign = "center";
    ctx.fillText(number.label, W / 2, y + size * 0.85);
  }
  ctx.restore();
}

export function drawStamp(ctx, { stamp, local, W, H, u, theme, appear }) {
  const a = appear(local, stamp.at || 0, 0.25);
  if (a <= 0) return;
  const s = 1 + (1 - easeOut(a)) * 0.5, pos = stamp.pos || "top-right";
  const cx = pos.endsWith("left") ? W * 0.2 : W * 0.8, cy = pos.startsWith("bottom") ? H * 0.68 : H * 0.24;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(-0.14);
  ctx.scale(s, s);
  ctx.globalAlpha = 0.88 * a;
  ctx.strokeStyle = theme.accent;
  ctx.fillStyle = theme.accent;
  ctx.lineWidth = 0.7 * u;
  ctx.font = font(800, 6.5 * u, "serif");
  const w = Math.max(ctx.measureText(stamp.text).width, 10 * u) + 5 * u, h = stamp.small ? 13 * u : 10 * u;
  ctx.strokeRect(-w / 2, -h / 2, w, h);
  ctx.strokeRect(-w / 2 + u, -h / 2 + u, w - 2 * u, h - 2 * u);
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(stamp.text, 0, stamp.small ? -1.4 * u : 0);
  if (stamp.small) { ctx.font = font(700, 2.6 * u); ctx.fillText(stamp.small.toUpperCase(), 0, 3.6 * u); }
  ctx.restore();
}

export function drawLegend(ctx, { ch, story, W, H, u, theme, alpha }) {
  const cl = classify(ch.values);
  if (!cl.breaks.length || alpha <= 0) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  const x = 3 * u, y = H * (H > W ? 0.14 : 0.2), sw = 3.2 * u;
  ctx.fillStyle = theme.card;
  ctx.fillRect(x - u, y - 4 * u, 34 * u, 23 * u);
  ctx.fillStyle = theme.ink;
  ctx.font = font(700, 2.6 * u);
  ctx.textBaseline = "middle";
  ctx.fillText(`${ch.label}${ch.year ? ` (${ch.year})` : ""}`.slice(0, 40), x, y - u);
  const edges = [cl.min, ...cl.breaks, cl.max];
  ctx.font = font(500, 2.2 * u);
  for (let k = 0; k < 5; k++) {
    ctx.fillStyle = classColor(theme, k);
    ctx.fillRect(x, y + 2 * u + k * 3.2 * u, sw, 2.6 * u);
    ctx.fillStyle = theme.ink;
    ctx.fillText(`${humanNumber(edges[k], { style: story.numfmt, lang: "en" })} – ${humanNumber(edges[k + 1], { style: story.numfmt, lang: "en" })}`, x + sw + u, y + 3.3 * u + k * 3.2 * u);
  }
  ctx.restore();
}

export function drawFooter(ctx, { credit, watermark, W, H, u, theme }) {
  ctx.save();
  if (credit) {
    ctx.font = `italic ${font(500, 2.2 * u)}`;
    ctx.fillStyle = theme.muted;
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText(credit.slice(0, 140), 2.5 * u, H - 2 * u, W - 5 * u);
  }
  if (watermark) {
    const text = "Made with Kalpa Map Story";
    ctx.font = font(700, 2.8 * u);
    const w = ctx.measureText(text).width + 3 * u, h = 4.6 * u, x = W - w - 2.5 * u, y = credit ? H - 9 * u : H - 6.5 * u;
    ctx.globalAlpha = 0.86;
    ctx.fillStyle = theme.ink;
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(x, y, w, h, h / 2) : ctx.rect(x, y, w, h);
    ctx.fill();
    ctx.fillStyle = theme.paper;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x + 1.5 * u, y + h / 2);
  }
  ctx.restore();
}
