// The four charts (race, line, rising columns, number cards), drawn on a 2D canvas into the chart box of `look.layout`.
import { raceFrame, lineFrame, columnsFrame, posAt, clamp } from './interp.js';
import { fmt, ticks, short } from './fmt.js';
import { font, fit, wrap, roundRect } from './look.js';

const shortFor = (unit) => (v) => (unit.prefix || '') + short(v, unit.style === 'indian' || unit.style === 'short-indian' ? 'indian' : 'western') + (unit.suffix || '');

function periodLabel(ctx, L, th, text, x, y, size) {
  ctx.save();
  ctx.font = font(size, 650); ctx.fillStyle = th.muted; ctx.globalAlpha = 0.55; ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic';
  ctx.fillText(text, x, y);
  ctx.restore();
}

function gridX(ctx, L, th, x0, x1, y0, y1, max, unit) {
  const fmtS = shortFor(unit);
  ctx.save();
  ctx.font = font(22 * L.u, 500); ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
  for (const t of ticks(max, 4)) {
    const x = x0 + (t / max) * (x1 - x0);
    if (x > x1 + 1) continue;
    ctx.strokeStyle = th.rule; ctx.lineWidth = Math.max(1, 2 * L.u);
    ctx.beginPath(); ctx.moveTo(x, y0); ctx.lineTo(x, y1); ctx.stroke();
    ctx.fillStyle = th.muted; ctx.fillText(fmtS(t), x, y0 - 6 * L.u);
  }
  ctx.restore();
}

export function drawRace(ctx, L, th, p, t, duration) {
  const m = p.data, top = p.style.top, unit = p.style.unit;
  const pos = posAt(t, duration, m.periods.length);
  const f = raceFrame(m.values, pos, top);
  const [cy0, cy1] = L.chart;
  const y0 = cy0 + 40 * L.u, slot = (cy1 - y0) / top, barH = slot * 0.74;
  const nameW = (L.kind === 'portrait' ? 0.27 : 0.2) * L.W;
  const x0 = L.pad + nameW, x1 = L.W - L.pad - 170 * L.u;
  // The axis max eases toward the leader, never jumps (smooth across frames because raceFrame values are continuous).
  const max = f.max * 1.02;
  gridX(ctx, L, th, x0, x1, y0, cy1, max, unit);
  const nameSize = clamp(barH * 0.42, 18 * L.u, 34 * L.u);
  for (const b of f.bars) {
    const y = y0 + b.rank * slot + (slot - barH) / 2;
    const alpha = clamp(top - b.rank, 0, 1);
    if (alpha <= 0) continue;
    const w = Math.max(2 * L.u, (Math.max(0, b.value) / max) * (x1 - x0));
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = th.colorOf(b.i);
    roundRect(ctx, x0, y, w, barH, 6 * L.u); ctx.fill();
    ctx.font = font(nameSize, 600); ctx.fillStyle = th.fg; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    ctx.fillText(fit(ctx, m.names[b.i], nameW - 16 * L.u), x0 - 12 * L.u, y + barH / 2);
    ctx.font = font(nameSize * 0.92, 500, true); ctx.textAlign = 'left'; ctx.fillStyle = th.fg;
    ctx.fillText(fmt(b.value, unit), x0 + w + 10 * L.u, y + barH / 2);
    ctx.restore();
  }
  periodLabel(ctx, L, th, m.periods[f.period] || '', L.W - L.pad, cy1 - 10 * L.u, (L.kind === 'portrait' ? 150 : 120) * L.u);
}

export function drawLine(ctx, L, th, p, t, duration) {
  const m = p.data, unit = p.style.unit, n = m.periods.length;
  const pos = posAt(t, duration, n);
  // Only the `top` series by their last value, so the chart stays readable.
  const lastVal = m.values.map((r, i) => [i, [...r].reverse().find((v) => v !== null) ?? -Infinity]).sort((a, b) => b[1] - a[1]);
  const keep = lastVal.slice(0, p.style.top).map((x) => x[0]);
  const f = lineFrame(keep.map((i) => m.values[i]), pos);
  const [cy0, cy1] = L.chart;
  const x0 = L.pad + 90 * L.u, x1 = L.W - L.pad - 230 * L.u, y0 = cy0 + 30 * L.u, y1 = cy1 - 60 * L.u;
  const yTicks = ticks(f.ymax * 1.05, 4), ymax = yTicks[yTicks.length - 1] || 1, ymin = f.ymin;
  const X = (j) => x0 + (j / Math.max(1, n - 1)) * (x1 - x0), Y = (v) => y1 - ((v - ymin) / Math.max(1e-9, ymax - ymin)) * (y1 - y0);
  ctx.save();
  ctx.font = font(22 * L.u, 500); ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  const fmtS = shortFor(unit);
  for (const tk of yTicks) {
    ctx.strokeStyle = th.rule; ctx.lineWidth = Math.max(1, 2 * L.u);
    ctx.beginPath(); ctx.moveTo(x0, Y(tk)); ctx.lineTo(x1, Y(tk)); ctx.stroke();
    ctx.fillStyle = th.muted; ctx.fillText(fmtS(tk), x0 - 10 * L.u, Y(tk));
  }
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  const every = Math.max(1, Math.ceil(n / 6));
  for (let j = 0; j < n; j += every) ctx.fillText(m.periods[j], X(j), y1 + 12 * L.u);
  const labels = [];
  f.series.forEach((pts, k) => {
    if (!pts.length) return;
    const i = keep[k];
    ctx.strokeStyle = th.colorOf(i); ctx.lineWidth = 7 * L.u; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.beginPath(); pts.forEach(([j, v], q) => (q ? ctx.lineTo(X(j), Y(v)) : ctx.moveTo(X(j), Y(v)))); ctx.stroke();
    const [jl, vl] = pts[pts.length - 1];
    ctx.fillStyle = th.colorOf(i); ctx.beginPath(); ctx.arc(X(jl), Y(vl), 9 * L.u, 0, Math.PI * 2); ctx.fill();
    labels.push({ i, x: X(jl), y: Y(vl), v: vl });
  });
  // End labels: pushed apart so they never overlap (minimum gap one label height).
  const gap = 34 * L.u;
  labels.sort((a, b) => a.y - b.y);
  for (let k = 1; k < labels.length; k++) if (labels[k].y - labels[k - 1].y < gap) labels[k].y = labels[k - 1].y + gap;
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  for (const lb of labels) {
    ctx.font = font(24 * L.u, 600); ctx.fillStyle = th.colorOf(lb.i);
    ctx.fillText(fit(ctx, m.names[lb.i], 200 * L.u), lb.x + 16 * L.u, lb.y - 11 * L.u);
    ctx.font = font(21 * L.u, 500, true); ctx.fillStyle = th.fg;
    ctx.fillText(fmt(lb.v, unit), lb.x + 16 * L.u, lb.y + 13 * L.u);
  }
  ctx.restore();
  periodLabel(ctx, L, th, m.periods[f.period] || '', x1, y0 + 120 * L.u, 110 * L.u);
}

export function drawColumns(ctx, L, th, p, t, duration, period) {
  const m = p.data, unit = p.style.unit, n = m.periods.length;
  const j = Number.isInteger(period) && period >= 0 && period < n ? period : n - 1;
  const order = m.values.map((r, i) => [i, r[j] ?? 0]).sort((a, b) => b[1] - a[1]).slice(0, Math.min(p.style.top, 8)).map((x) => x[0]);
  const f = columnsFrame(order.map((i) => m.values[i]), j, clamp(t / Math.max(0.5, duration * 0.6), 0, 1));
  const [cy0, cy1] = L.chart;
  const x0 = L.pad, x1 = L.W - L.pad, y0 = cy0 + 60 * L.u, y1 = cy1 - 110 * L.u;
  const slot = (x1 - x0) / Math.max(1, order.length), colW = slot * 0.66;
  ctx.save();
  ctx.strokeStyle = th.rule; ctx.lineWidth = Math.max(1, 2 * L.u);
  ctx.beginPath(); ctx.moveTo(x0, y1); ctx.lineTo(x1, y1); ctx.stroke();
  f.cols.forEach((c, k) => {
    const i = order[k], h = (Math.max(0, c.value) / f.max) * (y1 - y0), x = x0 + k * slot + (slot - colW) / 2;
    ctx.fillStyle = th.colorOf(i); roundRect(ctx, x, y1 - h, colW, h, 8 * L.u); ctx.fill();
    ctx.fillStyle = th.fg; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
    ctx.font = font(Math.min(30 * L.u, colW * 0.3), 600, true);
    ctx.fillText(fmt(c.value, unit), x + colW / 2, y1 - h - 8 * L.u);
    ctx.font = font(Math.min(26 * L.u, colW * 0.28), 600); ctx.textBaseline = 'top';
    wrap(ctx, m.names[i], slot - 8 * L.u, 2).forEach((ln, q) => ctx.fillText(ln, x + colW / 2, y1 + 12 * L.u + q * 30 * L.u));
  });
  ctx.restore();
  periodLabel(ctx, L, th, m.periods[j] || '', x1, y0 + 90 * L.u, 110 * L.u);
}

// Number cards ("paper cards"): the top names at one period as cards in a grid; each card pops in with a small stagger and
// its number counts up, with the change since the first period underneath (green up, red down, with an arrow so colour is
// never the only cue).
export function drawCards(ctx, L, th, p, t, duration, period) {
  const m = p.data, unit = p.style.unit, n = m.periods.length;
  const j = Number.isInteger(period) && period >= 0 && period < n ? period : n - 1;
  const order = m.values.map((r, i) => [i, r[j] ?? -Infinity]).filter((x) => Number.isFinite(x[1]))
    .sort((a, b) => b[1] - a[1]).slice(0, Math.min(p.style.top, 6)).map((x) => x[0]);
  const cols = L.kind === 'wide' ? 3 : 2, rows = Math.max(1, Math.ceil(order.length / cols));
  const [cy0, cy1] = L.chart, gap = 24 * L.u;
  const x0 = L.pad, x1 = L.W - L.pad, y0 = cy0 + 20 * L.u, y1 = cy1 - 20 * L.u;
  const cw = (x1 - x0 - gap * (cols - 1)) / cols, ch = Math.min((y1 - y0 - gap * (rows - 1)) / rows, cw * 0.8);
  const top0 = y0 + ((y1 - y0) - (rows * ch + (rows - 1) * gap)) / 2;
  ctx.save();
  order.forEach((i, k) => {
    const local = clamp((t - k * 0.18) / Math.max(0.4, duration * 0.45), 0, 1), e = 1 - (1 - local) ** 3;
    if (local <= 0) return;
    const cx = x0 + (k % cols) * (cw + gap), cyy = top0 + Math.floor(k / cols) * (ch + gap) + (1 - e) * 30 * L.u;
    ctx.globalAlpha = e;
    ctx.fillStyle = th.panel; roundRect(ctx, cx, cyy, cw, ch, 22 * L.u); ctx.fill();
    ctx.strokeStyle = th.rule; ctx.lineWidth = Math.max(1, 2 * L.u); ctx.stroke();
    ctx.fillStyle = th.colorOf(i); roundRect(ctx, cx, cyy, 12 * L.u, ch, 6 * L.u); ctx.fill();
    const tx = cx + 36 * L.u, maxW = cw - 60 * L.u;
    ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillStyle = th.muted; ctx.font = font(28 * L.u, 600);
    ctx.fillText(fit(ctx, m.names[i], maxW), tx, cyy + 28 * L.u);
    const v = (m.values[i][j] ?? 0) * e;
    ctx.fillStyle = th.fg; ctx.font = font(Math.min(64 * L.u, ch * 0.3), 650);
    ctx.fillText(fit(ctx, fmt(v, unit), maxW), tx, cyy + 72 * L.u);
    const first = m.values[i].find((x) => x !== null && Number.isFinite(x));
    if (first && j > 0 && local >= 1) {
      const c = ((m.values[i][j] ?? 0) - first) / Math.abs(first);
      if (Number.isFinite(c) && Math.abs(c) < 1e6) {
        ctx.font = font(26 * L.u, 600); ctx.fillStyle = c >= 0 ? th.up : th.down;
        ctx.fillText(fit(ctx, `${c >= 0 ? '▲ +' : '▼ '}${Math.round(c * 100)}% since ${m.periods[0]}`, maxW), tx, cyy + ch - 52 * L.u);
      }
    }
  });
  ctx.restore();
  ctx.globalAlpha = 1;
  periodLabel(ctx, L, th, m.periods[j] || '', x1, cy0 + 10 * L.u, 64 * L.u);
}
