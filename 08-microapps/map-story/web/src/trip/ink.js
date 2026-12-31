// Drawing helpers shared by everything written over the map.
export const FONT =
  '"IBM Plex Sans","Noto Sans Telugu","Noto Sans Devanagari",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
export function pill(x, l, t, w, h, r) {
  x.beginPath();
  x.moveTo(l + r, t);
  x.arcTo(l + w, t, l + w, t + h, r);
  x.arcTo(l + w, t + h, l, t + h, r);
  x.arcTo(l, t + h, l, t, r);
  x.arcTo(l, t, l + w, t, r);
  x.closePath();
}
export function fitFont(x, text, weight, size, max) {
  x.font = `${weight} ${size}px ${FONT}`;
  const w = x.measureText(text).width;
  if (w > max) {
    size *= max / w;
    x.font = `${weight} ${size}px ${FONT}`;
  }
  return size;
}
export function shade(x, u) {
  x.shadowColor = "rgba(0,0,0,.55)";
  x.shadowBlur = 18 * u;
  x.shadowOffsetY = 2 * u;
}
// Words broken into at most three lines that fit.
export function lines(x, text, max) {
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
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
