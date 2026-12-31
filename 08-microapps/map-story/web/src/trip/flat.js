// Ships drawn from the side, always upright: seen from straight above, a ship is only a stack of sails.
// All numbers are parts of the hull length, x to the bow and y down. A point with four numbers is the end of a curve.
const DARK = "#4a2712",
  SAIL = "#fff6df",
  FOLD = "#e7d6b0",
  ROPE = "#dfe5ec",
  MAST = "#8a5a34";
// Square sails: [mast, width, top, height].
const SAILS = [
  [-0.29, 0.2, -0.27, 0.2],
  [-0.29, 0.14, -0.46, 0.15],
  [0, 0.27, -0.31, 0.25],
  [0, 0.19, -0.6, 0.24],
  [0.25, 0.2, -0.27, 0.2],
  [0.25, 0.14, -0.46, 0.15],
];
const box = (l, t, r, b) => `${l},${t} ${r},${t} ${r},${b} ${l},${b}`;
const row = (n, from, step, w, t, b) => Array.from({ length: n }, (_, i) => box(from + i * step, t, from + i * step + w, b));

// points: "x,y x,y cx,cy,x,y ..."
function shape(x, points, fill) {
  x.beginPath();
  points.split(" ").forEach((p, i) => {
    const q = p.split(",").map(Number);
    if (q.length === 4) x.quadraticCurveTo(...q);
    else if (i === 0) x.moveTo(...q);
    else x.lineTo(...q);
  });
  x.closePath();
  x.fillStyle = fill;
  x.fill();
}
function line(x, [a, b, c, d], width, color) {
  x.beginPath();
  x.moveTo(a, b);
  x.lineTo(c, d);
  x.lineWidth = width;
  x.strokeStyle = color;
  x.stroke();
}
function squareSail(x, [m, w, y, h]) {
  const l = m - w / 2,
    r = m + w / 2,
    mid = y + h * 0.5,
    low = y + h;
  shape(x, `${l},${y} ${r},${y} ${r + 0.07},${mid},${r},${low} ${l},${low} ${l + 0.07},${mid},${l},${y}`, SAIL);
  x.shadowColor = "transparent";
  shape(x, `${l},${y + h * 0.78} ${r + 0.03},${y + h * 0.78} ${r},${low} ${l},${low}`, FOLD);
}
// Old sailing ship with three masts.
function sailing(x) {
  line(x, [0.38, -0.02, 0.64, -0.2], 0.018, DARK);
  for (const [m, h] of [
    [-0.29, 0.5],
    [0, 0.66],
    [0.25, 0.5],
  ])
    line(x, [m, 0, m, -h], 0.018, DARK);
  shape(x, "0.3,-0.44 0.63,-0.19 0.44,-0.16,0.32,-0.12", SAIL);
  for (const s of SAILS) squareSail(x, s);
  shape(x, "0,-0.66 -0.14,-0.63 0,-0.6", "#d3342b");
  shape(
    x,
    "-0.5,-0.15 -0.3,-0.13 -0.27,-0.02 0.28,-0.02 0.34,-0.08 0.5,-0.1 0.44,0.16,0.24,0.19 -0.32,0.19 -0.47,0.14,-0.5,-0.15",
    "#7a4322",
  );
  shape(x, "-0.47,0.03 0.42,0.03 0.38,0.07 -0.45,0.07", "#e8b65a");
  for (const port of row(6, -0.36, 0.12, 0.04, 0.095, 0.13)) shape(x, port, DARK);
}
// Steamship of the 1880s, with its smoke.
function steamer(x, time) {
  x.save();
  x.shadowColor = "transparent";
  for (let i = 0; i < 4; i++) {
    const q = (time * 0.6 + i / 4) % 1;
    x.beginPath();
    x.ellipse(-0.05 - q * 0.42, -0.42 - q * 0.13, 0.035 + q * 0.07, 0.03 + q * 0.05, 0, 0, 7);
    x.fillStyle = `rgba(235,238,242,${0.75 * (1 - q)})`;
    x.fill();
  }
  x.restore();
  for (const m of [0.32, -0.36]) line(x, [m, 0, m, -0.42], 0.014, MAST);
  line(x, [0.32, -0.4, 0.5, -0.03], 0.006, ROPE);
  line(x, [-0.36, -0.4, -0.5, -0.03], 0.006, ROPE);
  line(x, [0.32, -0.4, -0.36, -0.4], 0.006, ROPE);
  shape(x, "-0.11,-0.12 -0.1,-0.38 0.02,-0.38 0.03,-0.12", "#c8372c");
  shape(x, "-0.103,-0.32 -0.1,-0.4 0.02,-0.4 0.023,-0.32", "#16191e");
  shape(x, "-0.29,-0.13 0.22,-0.13 0.24,0 -0.31,0", "#fbf7ec");
  for (const pane of row(8, -0.26, 0.06, 0.03, -0.09, -0.05)) shape(x, pane, "#2c4a66");
  shape(x, "-0.52,-0.04 0.54,-0.05 0.48,0.12,0.42,0.15 -0.42,0.15 -0.5,0.1,-0.52,-0.04", "#1d2229");
  shape(x, "-0.5,0.075 0.485,0.075 0.42,0.15 -0.42,0.15", "#b5392c");
  shape(x, "-0.52,-0.02 0.535,-0.03 0.53,-0.012 -0.518,0", "#f3ead2");
}
function foam(x, time) {
  x.shadowColor = "transparent";
  x.fillStyle = "rgba(255,255,255,.82)";
  for (let i = 0; i < 7; i++) {
    x.beginPath();
    x.ellipse(-0.46 + i * 0.15 + Math.sin(time * 5 + i) * 0.01, 0.18 + Math.sin(time * 6 + i * 2) * 0.008, 0.1, 0.022, 0, 0, 7);
    x.fill();
  }
}
export const FLAT = Object.freeze({ ship: sailing, liner: steamer });
// size is the hull length in pixels; the ship rocks a little with time.
export function drawFlat(x, { id, px, py, size, left, time = 0 }) {
  x.save();
  x.translate(px, py);
  x.scale(left ? -size : size, size);
  x.rotate(Math.sin(time * 3.1) * 0.035);
  x.translate(0, Math.sin(time * 4.3) * 0.012 - 0.12);
  x.lineCap = "round";
  x.lineJoin = "round";
  x.shadowColor = "rgba(0,0,0,.45)";
  x.shadowBlur = size * 0.05;
  x.shadowOffsetY = size * 0.015;
  FLAT[id](x, time);
  foam(x, time);
  x.restore();
}
