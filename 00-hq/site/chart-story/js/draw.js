// One video frame at time t: background, header, the scene, word-by-word subtitles, source line and (free tier) watermark.
// The live preview and the exporter both call drawFrame, so the preview is exactly the video.
import { timeline, sceneAt, captionWords } from './project.js';
import { theme, layout, font, wrap, fit, roundRect, lines } from './look.js';
import { drawRace, drawLine, drawColumns, drawCards } from './charts.js';
import { summary, easeOut, clamp } from './interp.js';
import { fmt } from './fmt.js';

export const WATERMARK = 'Made with Chart Story · kalpalabs.dpdns.org/chart-story';

export function drawFrame(ctx, W, H, p, t, { watermark = false, tl = timeline(p) } = {}) {
  const th = theme(p.style), L = layout(W, H);
  ctx.save();
  ctx.fillStyle = th.bg; ctx.fillRect(0, 0, W, H);
  const at = sceneAt(tl, t);
  if (!at) { emptyFrame(ctx, L, th); ctx.restore(); return; }
  const { scene, local, duration } = at;
  const fade = scene.type === 'chart' ? 1 : easeOut(clamp(local / 0.6, 0, 1));
  ctx.globalAlpha = fade;
  if (scene.type === 'title') titleCard(ctx, L, th, p.title || 'Your title', p.subtitle);
  else if (scene.type === 'card') textCard(ctx, L, th, scene.text || autoCard(p));
  else {
    header(ctx, L, th, p.title, p.subtitle);
    const chart = scene.chart || p.style.chart;
    if (!p.data.names.length || p.data.periods.length < (chart === 'columns' || chart === 'cards' ? 1 : 2)) needData(ctx, L, th);
    else if (chart === 'line') drawLine(ctx, L, th, p, local, duration);
    else if (chart === 'columns') drawColumns(ctx, L, th, p, local, duration, scene.period);
    else if (chart === 'cards') drawCards(ctx, L, th, p, local, duration, scene.period);
    else drawRace(ctx, L, th, p, local, duration);
  }
  ctx.globalAlpha = 1;
  subtitles(ctx, L, th, captionWords(scene.caption, local, duration));
  footer(ctx, L, th, p.source);
  if (watermark) mark(ctx, L, th);
  ctx.restore();
}

function header(ctx, L, th, title, sub) {
  const [y0] = L.head, maxW = L.W - 2 * L.pad;
  ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillStyle = th.fg;
  ctx.font = font(52 * L.u, 650);
  const used = lines(ctx, wrap(ctx, title || '', maxW, 2), L.pad, y0, 60 * L.u);
  if (sub) { ctx.font = font(30 * L.u, 500); ctx.fillStyle = th.muted; ctx.fillText(fit(ctx, sub, maxW), L.pad, y0 + used + 10 * L.u); }
}

function titleCard(ctx, L, th, title, sub) {
  const maxW = L.W - 2 * L.pad, cx = L.W / 2;
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  ctx.font = font(84 * L.u, 650); ctx.fillStyle = th.fg;
  const ls = wrap(ctx, title, maxW, 4), lh = 96 * L.u;
  const subLs = sub ? (ctx.font = font(38 * L.u, 500), wrap(ctx, sub, maxW, 3)) : [];
  const total = ls.length * lh + (subLs.length ? 30 * L.u + subLs.length * 50 * L.u : 0);
  let y = (L.chart[0] + L.chart[1]) / 2 - total / 2;
  ctx.font = font(84 * L.u, 650); ctx.fillStyle = th.fg; y += lines(ctx, ls, cx, y, lh);
  ctx.fillStyle = th.colorOf(0); ctx.fillRect(cx - 60 * L.u, y + 8 * L.u, 120 * L.u, 8 * L.u);
  ctx.font = font(38 * L.u, 500); ctx.fillStyle = th.muted; lines(ctx, subLs, cx, y + 30 * L.u, 50 * L.u);
}

function textCard(ctx, L, th, text) {
  const maxW = L.W - 2 * L.pad;
  ctx.textAlign = 'center'; ctx.textBaseline = 'top'; ctx.font = font(66 * L.u, 650); ctx.fillStyle = th.fg;
  const ls = wrap(ctx, text, maxW, 5), lh = 80 * L.u;
  lines(ctx, ls, L.W / 2, (L.chart[0] + L.chart[1]) / 2 - (ls.length * lh) / 2, lh);
}

// Closing card written from the data when the buyer leaves it empty: the leader at the end and its change.
export function autoCard(p) {
  const s = summary(p.data.values, p.data.names);
  if (!s) return '';
  const last = p.data.periods[p.data.periods.length - 1];
  const ch = s.change !== null && Number.isFinite(s.change) && Math.abs(s.change) < 1e6 ? ` (${s.change >= 0 ? '+' : ''}${Math.round(s.change * 100)}% since ${p.data.periods[0]})` : '';
  return `${s.name} leads in ${last}: ${fmt(s.value, p.style.unit)}${ch}`;
}

function subtitles(ctx, L, th, words) {
  if (!words.length) return;
  const [y0, y1] = L.subs, maxW = L.W - 2 * L.pad - 40 * L.u;
  ctx.font = font(40 * L.u, 600);
  const ls = wrap(ctx, words.join(' '), maxW, 2), lh = 50 * L.u, h = ls.length * lh + 28 * L.u;
  const w = Math.min(L.W - 2 * L.pad, Math.max(...ls.map((l) => ctx.measureText(l).width)) + 48 * L.u);
  const x = (L.W - w) / 2, y = (y0 + y1) / 2 - h / 2;
  ctx.fillStyle = th.fg; ctx.globalAlpha = 0.9; roundRect(ctx, x, y, w, h, 14 * L.u); ctx.fill(); ctx.globalAlpha = 1;
  ctx.fillStyle = th.bg; ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  lines(ctx, ls, L.W / 2, y + 14 * L.u, lh);
}

function footer(ctx, L, th, source) {
  if (!source) return;
  ctx.font = font(22 * L.u, 500); ctx.fillStyle = th.muted; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.fillText(fit(ctx, 'Source: ' + source, L.W - 2 * L.pad), L.pad, L.foot);
}

function mark(ctx, L, th) {
  ctx.font = font(24 * L.u, 600);
  const w = ctx.measureText(WATERMARK).width + 32 * L.u, h = 44 * L.u, x = L.W - L.pad - w, y = L.head[0] - h - 8 * L.u;
  ctx.globalAlpha = 0.88; ctx.fillStyle = th.panel; roundRect(ctx, x, Math.max(8 * L.u, y), w, h, h / 2); ctx.fill();
  ctx.globalAlpha = 1; ctx.fillStyle = th.fg; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(WATERMARK, x + w / 2, Math.max(8 * L.u, y) + h / 2);
}

function needData(ctx, L, th) {
  ctx.font = font(36 * L.u, 600); ctx.fillStyle = th.muted; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText('Add data to see your chart', L.W / 2, (L.chart[0] + L.chart[1]) / 2);
}

function emptyFrame(ctx, L, th) { needData(ctx, L, th); }
