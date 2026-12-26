// Colours, layout boxes and text helpers shared by every scene drawing.
// Colours are the Kalpa world colours (00-hq/design/tokens.css) so videos match the company look; a brand colour
// replaces them with shades of one hue.
export const FONT = '"IBM Plex Sans","Noto Sans Telugu","Noto Sans Devanagari",system-ui,sans-serif';
export const MONO = '"IBM Plex Mono",ui-monospace,monospace';

const KALPA = {
  light: ['#2F6A3A', '#2F6F78', '#8A4A28', '#4A5590', '#9C700E', '#7A3F5E', '#A8324F', '#5E9E4C', '#66655A', '#6B4226', '#C38E12', '#1D3A25'],
  dark: ['#8FCB8C', '#6FC2CB', '#D98B5F', '#9DA8E6', '#E8B64A', '#D59AB9', '#FF7F9E', '#6FD08F', '#B4B3A4', '#C08A5E', '#F4D37A', '#A8D5A0'],
};
const INK = {
  light: { bg: '#FAFAF8', fg: '#0D130F', muted: '#59615B', rule: '#E6E7E2', panel: '#FFFFFF', soft: '#F3F4F0', up: '#1F7A43', down: '#B13A2D' },
  dark: { bg: '#0A0D0B', fg: '#EEF1EC', muted: '#9DA69F', rule: '#242B26', panel: '#121714', soft: '#171D19', up: '#6FD08F', down: '#F07A6B' },
};

const hexToRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const rgbToHex = (r) => '#' + r.map((x) => Math.round(Math.min(255, Math.max(0, x))).toString(16).padStart(2, '0')).join('');

// n shades of one brand colour, mixed toward the page ground in steps, so every bar stays readable on it.
export function brandShades(hex, n, theme = 'light') {
  const c = hexToRgb(hex), g = hexToRgb(INK[theme].bg), out = [];
  for (let i = 0; i < n; i++) {
    const k = n <= 1 ? 0 : (i / (n - 1)) * 0.55;
    out.push(rgbToHex(c.map((x, j) => x + (g[j] - x) * k)));
  }
  return out;
}

export function theme(style) {
  const t = style.theme === 'dark' ? 'dark' : 'light';
  const ink = INK[t];
  const colors = style.brand ? brandShades(style.brand, 12, t) : KALPA[t];
  return { ...ink, t, colorOf: (i) => colors[i % colors.length] };
}

// Layout boxes as fractions of the frame, per aspect. u = one "unit" so text sizes match across 720p/1080p/4K.
export function layout(W, H) {
  const portrait = H > W * 1.2, square = !portrait && H > W * 0.8;
  const u = Math.min(W, H) / 1080;
  const pad = Math.round((portrait ? 0.07 : 0.05) * W);
  if (portrait) return { u, pad, W, H, kind: 'portrait', head: [0.07 * H, 0.2 * H], chart: [0.23 * H, 0.78 * H], subs: [0.81 * H, 0.92 * H], foot: 0.965 * H };
  if (square) return { u, pad, W, H, kind: 'square', head: [0.05 * H, 0.18 * H], chart: [0.21 * H, 0.77 * H], subs: [0.79 * H, 0.91 * H], foot: 0.96 * H };
  return { u, pad, W, H, kind: 'wide', head: [0.06 * H, 0.18 * H], chart: [0.21 * H, 0.8 * H], subs: [0.82 * H, 0.92 * H], foot: 0.96 * H };
}

export function font(px, weight = 600, mono = false) { return `${weight} ${Math.max(1, Math.round(px))}px ${mono ? MONO : FONT}`; }

// Greedy word wrap with a hard cut for one very long word; at most maxLines lines (the last gets "…").
export function wrap(ctx, text, maxW, maxLines = 3) {
  const words = String(text || '').split(/\s+/).filter(Boolean), lines = [];
  let line = '';
  for (const w of words) {
    const tryL = line ? line + ' ' + w : w;
    if (ctx.measureText(tryL).width <= maxW || !line) { line = tryL; } else { lines.push(line); line = w; }
    while (ctx.measureText(line).width > maxW && line.length > 1) {
      let cut = line.length - 1;
      while (cut > 1 && ctx.measureText(line.slice(0, cut)).width > maxW) cut--;
      lines.push(line.slice(0, cut)); line = line.slice(cut);
    }
  }
  if (line) lines.push(line);
  if (lines.length > maxLines) { const keep = lines.slice(0, maxLines); keep[maxLines - 1] = fit(ctx, keep[maxLines - 1] + '…', maxW); return keep; }
  return lines;
}

// Cut text with "…" until it fits.
export function fit(ctx, text, maxW) {
  let s = String(text || '');
  if (ctx.measureText(s).width <= maxW) return s;
  while (s.length > 1 && ctx.measureText(s + '…').width > maxW) s = s.slice(0, -1);
  return s + '…';
}

export function roundRect(ctx, x, y, w, h, r) {
  const rr = Math.max(0, Math.min(r, w / 2, h / 2));
  ctx.beginPath();
  ctx.moveTo(x + rr, y); ctx.arcTo(x + w, y, x + w, y + h, rr); ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr); ctx.arcTo(x, y, x + w, y, rr); ctx.closePath();
}

// Text block: lines centred or left at (x, y) with line height lh. Returns the height used.
export function lines(ctx, list, x, y, lh) { list.forEach((l, i) => ctx.fillText(l, x, y + i * lh)); return list.length * lh; }
