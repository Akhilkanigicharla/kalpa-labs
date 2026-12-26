// Pins and routes, drawn in screen pixels on top of the map. Sizes scale with the frame (u = 1% of the short side).
import { toScreen, easeOut, clamp01 } from "../geo/project.js";
import { colorOf, font } from "./paper.js";

// The copy of a longitude nearest the camera, so a pin near the date line shows where the camera looks.
const near = (lon, cx) => lon + 360 * Math.round((cx - lon) / 360);

export function drawPins(ctx, { pins, t, cam, theme, u, local, appear }) {
  for (const p of pins) {
    const a = appear(local, p.at || 0, 0.5);
    if (a <= 0) continue;
    const [x, y] = toScreen(near(p.pt[0], cam.cx), p.pt[1], t);
    const drop = (1 - easeOut(a)) * 6 * u, r = 1.6 * u;
    const col = colorOf(theme, p.color);
    ctx.save();
    ctx.globalAlpha = Math.min(1, a * 1.5);
    ctx.fillStyle = "rgba(0,0,0,.18)";
    ctx.beginPath(); ctx.ellipse(x, y + 0.2 * u, r * 0.9, r * 0.35, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = col;
    ctx.strokeStyle = theme.card;
    ctx.lineWidth = 0.45 * u;
    ctx.beginPath();
    ctx.moveTo(x, y - drop);
    ctx.bezierCurveTo(x - r * 1.3, y - drop - r * 1.6, x - r, y - drop - r * 3.2, x, y - drop - r * 3.2);
    ctx.bezierCurveTo(x + r, y - drop - r * 3.2, x + r * 1.3, y - drop - r * 1.6, x, y - drop);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = theme.card;
    ctx.beginPath(); ctx.arc(x, y - drop - r * 2.2, r * 0.45, 0, Math.PI * 2); ctx.fill();
    if (p.label) label(ctx, p.label, x, y - drop - r * 3.6, theme, u);
    ctx.restore();
  }
}

export function label(ctx, text, x, y, theme, u) {
  ctx.font = font(600, 2.6 * u);
  const w = ctx.measureText(text).width, padX = 1.1 * u, h = 3.8 * u;
  const W = ctx.canvas.width, left = Math.max(u, Math.min(W - w - 2 * padX - u, x - w / 2 - padX));
  ctx.fillStyle = theme.card;
  ctx.strokeStyle = theme.cardEdge;
  ctx.lineWidth = 0.25 * u;
  ctx.beginPath();
  ctx.roundRect ? ctx.roundRect(left, y - h, w + 2 * padX, h, 0.8 * u) : ctx.rect(left, y - h, w + 2 * padX, h);
  ctx.fill(); ctx.stroke();
  ctx.fillStyle = theme.ink;
  ctx.textBaseline = "middle";
  ctx.textAlign = "left";
  ctx.fillText(text, left + padX, y - h / 2);
}

// How far along a route is drawn at this moment (0..1), eased.
export const routeProgress = (r, local) => easeOut(clamp01((local - (r.at || 0)) / Math.max(0.3, r.dur || 2.5)));

export function drawRoutes(ctx, { routes, t, cam, theme, u, local }) {
  for (const r of routes) {
    const f = routeProgress(r, local);
    if (f <= 0) continue;
    const { pts, cum, total } = r.line;
    const upto = total * f, col = colorOf(theme, r.color, "accent2");
    const shift = 360 * Math.round((cam.cx - pts[0][0]) / 360);
    ctx.save();
    ctx.strokeStyle = col;
    ctx.lineWidth = 0.7 * u;
    ctx.lineCap = "round";
    ctx.setLineDash([1.6 * u, 1.1 * u]);
    ctx.beginPath();
    let head = toScreen(pts[0][0] + shift, pts[0][1], t), prev = head;
    ctx.moveTo(head[0], head[1]);
    for (let i = 1; i < pts.length && cum[i - 1] < upto; i++) {
      const g = cum[i] > upto ? (upto - cum[i - 1]) / (cum[i] - cum[i - 1] || 1) : 1;
      const lon = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * g, lat = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * g;
      prev = head;
      head = toScreen(lon + shift, lat, t);
      ctx.lineTo(head[0], head[1]);
    }
    ctx.stroke();
    ctx.setLineDash([]);
    const ang = Math.atan2(head[1] - prev[1], head[0] - prev[0]);
    if (f < 1) vehicle(ctx, r.mode, head, ang, col, theme, u);
    else pulse(ctx, head, col, u, local - (r.at || 0) - (r.dur || 2.5));
    if (r.label && f > 0.4) label(ctx, r.label, head[0], head[1] - 2.4 * u, theme, u);
    if (r.distance) {
      const unit = typeof r.distance === "object" ? r.distance.unit : r.distance;
      const full = typeof r.distance === "object" && r.distance.total ? r.distance.total : unit === "mi" ? total / 1.609344 : total;
      ctx.font = font(600, 2.2 * u);
      ctx.fillStyle = theme.ink;
      ctx.textAlign = "center";
      ctx.fillText(`${Math.round(full * f).toLocaleString("en-US")} ${unit}`, head[0], head[1] + 4 * u);
    }
    ctx.restore();
  }
}

function vehicle(ctx, mode, [x, y], ang, col, theme, u) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(ang);
  ctx.fillStyle = col;
  ctx.strokeStyle = theme.card;
  ctx.lineWidth = 0.35 * u;
  ctx.beginPath();
  const s = 1.4 * u;
  if (mode === "plane") {
    ctx.moveTo(2.2 * s, 0); ctx.lineTo(-1.6 * s, 0.35 * s); ctx.lineTo(-1.2 * s, 1.8 * s); ctx.lineTo(-0.6 * s, 0.4 * s);
    ctx.lineTo(-1.8 * s, 0.4 * s); ctx.lineTo(-2.2 * s, 1 * s); ctx.lineTo(-2.2 * s, -1 * s); ctx.lineTo(-1.8 * s, -0.4 * s);
    ctx.lineTo(-0.6 * s, -0.4 * s); ctx.lineTo(-1.2 * s, -1.8 * s); ctx.lineTo(-1.6 * s, -0.35 * s); ctx.closePath();
  } else if (mode === "boat") {
    ctx.moveTo(1.8 * s, 0); ctx.lineTo(0.8 * s, 0.9 * s); ctx.lineTo(-1.6 * s, 0.9 * s); ctx.lineTo(-1.6 * s, -0.9 * s); ctx.lineTo(0.8 * s, -0.9 * s); ctx.closePath();
  } else if (mode === "train" || mode === "car" || mode === "bus") {
    const L = mode === "car" ? 1.3 : 1.8;
    ctx.rect(-L * s, -0.8 * s, 2 * L * s, 1.6 * s);
  } else {
    ctx.arc(0, 0, 0.9 * s, 0, Math.PI * 2);
  }
  ctx.fill(); ctx.stroke();
  ctx.restore();
}

function pulse(ctx, [x, y], col, u, since) {
  const k = clamp01(since / 1.2);
  ctx.save();
  ctx.strokeStyle = col;
  ctx.globalAlpha = 1 - k;
  ctx.lineWidth = 0.5 * u;
  ctx.beginPath(); ctx.arc(x, y, (1 + 4 * k) * u, 0, Math.PI * 2); ctx.stroke();
  ctx.globalAlpha = 1;
  ctx.fillStyle = col;
  ctx.beginPath(); ctx.arc(x, y, 0.9 * u, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
