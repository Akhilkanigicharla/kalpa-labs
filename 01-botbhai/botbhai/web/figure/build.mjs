// A81: "How a booking works" as a real object: an appointment book whose slot locks when a customer takes it.
// Built with the vendored anatomy kit (MIT, 00-hq/vendor/anatomy). Writes booking-figure.html (static SVG + card),
// which build.py drops into the BotBhai page. `node build.mjs --audit` runs anatomy's geometry audit (must say "audit passed").
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import * as k from "../../../../00-hq/vendor/anatomy/kit/iso-kit.mjs";
import * as A from "../../../../00-hq/vendor/anatomy/kit/audit.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const M = createRequire(import.meta.url)("./booking-model.js");
const W = 640, H = 340;

// ---- world plan (units ≈ mm; x right, y toward the viewer's left, z up) ----
const DESK = { x: 0, y: 0, w: 260, d: 150, r: 8 }, DZ = [6, 14];
const COVER = { x: 72, y: 14, w: 140, d: 112, r: 3 }, CZ = 17, PZ = 24;
const LEFT = { x: 75, y: 17, w: 66, d: 106, r: 2 }, RIGHT = { x: 143, y: 17, w: 66, d: 106, r: 2 };
const SLOT = (i) => ({ x: 147, y: 21 + i * 16.6, w: 58, d: 12, r: 1.5 });
export const TRAVEL = 34; // a shutter slides this far to lock its slot
const PHONE = { x: 12, y: 24, w: 46, d: 92, r: 7 }, OWNER = { x: 222, y: 40, w: 30, d: 58, r: 5 };
const BELL = [30, 132];
const P = k.fitProjection(k.boxCorners(DESK, 0, 34), W, H, { pad: 12 });

const R = A.recorder(P, { order: M.SLOTS.map((_, i) => `slot${i}`) });
const centre = (p, z) => [p.x + p.w / 2, p.y + p.d / 2, z];
const lines = [];
// a box part: kit paths for the drawing + the same plan recorded for the audit
function box(name, plan, z, h, o = {}) {
  const paths = k.slabOf(plan, z, h, P, 3, o.bevel ?? 0);
  const shape = R.solid(A.slab(plan, z, h, { name }, 3));
  const svg = k.solidSvg(paths, { tone: o.tone ?? "hi", halo: o.halo, lit: o.lit, className: o.cls, inner: o.inner ?? "" });
  return R.put({ at: centre(plan, z + h), name, svg: wrap(svg, o), shapes: [shape], piece: o.piece ?? "", move: o.move });
}
function cyl(name, [cx, cy], r, z, h, o = {}) {
  const paths = k.cylinder(cx, cy, r, z, h, P, r > 5 ? 28 : 16);
  const shape = R.solid(A.cylinder(cx, cy, r, z, h, { name }));
  const svg = k.solidSvg(paths, { tone: o.tone ?? "hi", halo: o.halo, lit: o.lit, className: o.cls });
  return R.put({ at: [cx, cy, z + h], name, svg: wrap(svg, o), shapes: [shape], piece: o.piece ?? "", move: o.move });
}
const wrap = (svg, o) => (o.data ? `<g ${o.data}>${svg}</g>` : svg);

// ---- base: feet, desk, ruler, label plate ----
for (const [i, [x, y]] of k.corners(DESK, 14).entries()) cyl(`stand.foot${i}`, [x, y], 6, 0, DZ[0], { tone: "mid" });
const screws = k.dotsSvg(k.corners(DESK, 7).map(([x, y]) => k.iso([x, y, DZ[1]], P)), { size: 1.1, tone: "mid" });
box("desk", DESK, DZ[0], DZ[1] - DZ[0], { halo: true, bevel: 1.5, inner: k.lineSvg(k.sideSeam(DESK, 9, P), { tone: "faint" }) + screws });
const RULER = { x: 72, y: 134, w: 140, d: 6, r: 1 };
const ticks = k.topTicks(76, 208, 4, 5, 134, DZ[1] + 0.6, [1.8, 3.2], P, "x");
box("ruler", RULER, DZ[1], 0.6, { tone: "mid", inner: k.lineSvg(ticks.minor, { tone: "lo" }) + k.lineSvg(ticks.major, { tone: "mid" }) });
const PLATE = { x: 222, y: 116, w: 30, d: 22, r: 1.5 };
const plateText = k.faceTextSvg(k.topMatrix([PLATE.x + 15, PLATE.y + 13], DZ[1] + 0.8, P, "y"), "BOTBHAI", { size: 4, tone: "mid", anchor: "middle" });
const plateScrews = k.dotsSvg(k.corners(PLATE, 2.4).map(([x, y]) => k.iso([x, y, DZ[1] + 0.8], P)), { size: 0.7, tone: "mid" });
box("label-plate", PLATE, DZ[1], 0.8, { tone: "mid", inner: plateText + plateScrews });

// ---- the appointment book ----
box("cover", COVER, DZ[1], CZ - DZ[1], { tone: "hi", halo: true, cls: "bk-cover" });
const rules = (plan, from) => Array.from({ length: 9 }, (_, i) => k.lineOnTop([plan.x + 8, plan.y + from + i * 11], [plan.x + plan.w - 10 - (i % 3) * 9, plan.y + from + i * 11], PZ, P)).join("");
const pageEdges = Array.from({ length: 5 }, (_, i) => k.lineSvg(k.sideSeam(LEFT, CZ + 1.2 + i * 1.2, P), { tone: "faint" })).join("");
box("page-left", LEFT, CZ, PZ - CZ, { tone: "hi", inner: k.lineSvg(rules(LEFT, 10), { tone: "faint", free: true }) + pageEdges });
const pageEdgesR = Array.from({ length: 5 }, (_, i) => k.lineSvg(k.sideSeam(RIGHT, CZ + 1.2 + i * 1.2, P), { tone: "faint" })).join("");
box("page-right", RIGHT, CZ, PZ - CZ, { tone: "hi", inner: pageEdgesR });
box("ribbon", { x: 141.1, y: 104, w: 1.8, d: 30, r: 0.4 }, CZ, 0.4, { tone: "mid", cls: "bk-ribbon" });

M.SLOTS.forEach((time, i) => {
  const s = SLOT(i), piece = `slot${i}`, move = [TRAVEL, 0, 0];
  const timeRule = k.lineOnTop([s.x + 25, s.y + 6], [s.x + 31, s.y + 6], PZ + 1, P);
  box(`slot${i}.card`, s, PZ, 1, { tone: "mid", cls: "bk-slot", data: `data-slot="${i}"`, inner: k.lineSvg(timeRule, { tone: "lo", free: true }) });
  box(`slot${i}.rail-back`, { x: s.x, y: s.y, w: s.w, d: 1.4, r: 0.5 }, PZ + 1, 1, { tone: "mid" });
  box(`slot${i}.rail-front`, { x: s.x, y: s.y + s.d - 1.4, w: s.w, d: 1.4, r: 0.5 }, PZ + 1, 1, { tone: "mid" });
  box(`slot${i}.stop`, { x: s.x + s.w - 2, y: s.y + 1.8, w: 1.4, d: s.d - 3.6, r: 0.3 }, PZ + 1, 2, { tone: "mid" });
  const SH = { x: s.x + 1, y: s.y + 1.8, w: 20, d: s.d - 3.6, r: 1.2 };
  const grip = Array.from({ length: 4 }, (_, g) => k.lineOnTop([SH.x + 3 + g * 1.4, SH.y + 1.6], [SH.x + 3 + g * 1.4, SH.y + SH.d - 1.6], PZ + 3.6, P)).join("");
  box(`slot${i}.shutter`, SH, PZ + 1, 2.6, { tone: "hi", cls: "bk-shutter", piece, move, data: `data-move="${i}"`, inner: k.lineSvg(grip, { tone: "lo" }) });
  cyl(`slot${i}.knob`, [SH.x + 14, SH.y + SH.d / 2], 1.8, PZ + 3.6, 2, { tone: "hi", cls: "bk-knob", piece, move, data: `data-move="${i}"` });
});

// ---- customer phone (left) with three chat bubbles, owner phone (right), counter bell (reminder) ----
box("phone", PHONE, DZ[1], 5.5, { tone: "hi", halo: true, bevel: 1 });
const SCREEN = k.insetPlan(PHONE, 3.5);
box("phone.screen", SCREEN, DZ[1] + 5.5, 0.3, { tone: "mid", cls: "bk-screen" });
[[8, 18, 0], [24, 22, 1], [44, 16, 2]].forEach(([dy, w, b]) => {
  const out = b === 1; // the bot's reply sits on the other side
  const plan = { x: out ? SCREEN.x + SCREEN.w - 4 - 26 : SCREEN.x + 4, y: SCREEN.y + dy, w: 26, d: w * 0.6, r: 2 };
  box(`phone.bubble${b}`, plan, DZ[1] + 5.8, 0.5, { tone: "mid", cls: "bk-bubble", data: `data-bubble="${b}"` });
});
box("owner", OWNER, DZ[1], 4.5, { tone: "hi", halo: true, bevel: 1 });
box("owner.screen", k.insetPlan(OWNER, 2.5), DZ[1] + 4.5, 0.3, { tone: "mid", cls: "bk-screen", data: "data-owner" });
const bell = [[11, 2.5, "base"], [10, 3.5, "dome1"], [8.5, 3, "dome2"], [6.5, 2.5, "dome3"], [4, 1.5, "dome4"], [1, 3, "stem"], [2.4, 1.5, "button"]];
let bz = DZ[1];
for (const [r, h, part] of bell) { cyl(`bell.${part}`, BELL, r, bz, h, { tone: "hi", halo: part === "base", cls: "bk-bell", data: part === "base" ? "" : "data-bell" }); bz += h; }

// ---- settle painter's order from geometry, audit, write the card ----
A.settle(R, P);
const audit = A.auditOrExit(R, P);
const body = R.items.slice().sort((a, b) => a.key - b.key).map((it) => it.svg).join("");
const svg = k.figureSvg({ width: W, height: H, label: "An appointment book on a desk. Each time slot has a sliding lock; when a customer books on WhatsApp, the slot's lock slides shut so nobody else can take that time.", body });
const css = fs.readFileSync(path.join(here, "booking-figure.css"), "utf8").replace(/\s*\n\s*/g, "");
const iso = k.ISO_CSS.replace(/\s*\n\s*/g, "");
const step = (s) => `<li data-step="${s.id}"><span>${s.en}</span><span lang="te">${s.te}</span></li>`;
const html = `<section class="bk-wrap iso" id="how-booking" aria-labelledby="bk-h"><style>${iso}${css}</style>
<h2 id="bk-h">How a booking works <span lang="te">బుకింగ్ ఎలా జరుగుతుంది</span></h2>
<figure class="iso-figure bk-fig"><div class="iso-plate"><div class="iso-plate-corners" aria-hidden="true"><span class="iso-plate-corner" data-corner="fig">Fig 1</span><span class="iso-plate-corner" data-corner="title">Appointment book</span><span class="iso-plate-corner" data-corner="hint">Tap a button below</span></div>${svg}</div>
<p class="bk-readout" aria-live="polite"><b id="bk-en">1/8 · ${M.STEPS[0].en}</b><span id="bk-te" lang="te">${M.STEPS[0].te}</span></p>
<div class="bk-btns"><button type="button" class="btn" id="bk-book">Book the next free slot</button><button type="button" class="btn ghost" id="bk-again">Try the same slot again</button></div>
<ol class="bk-steps">${M.STEPS.map(step).join("")}</ol>
<figcaption class="iso-legend"><span>${M.CAPTION.en}</span><span lang="te">${M.CAPTION.te}</span></figcaption></figure></section>`;
fs.writeFileSync(path.join(here, "booking-figure.html"), html);
// the live script needs the screen offset of one shutter's full travel
fs.writeFileSync(path.join(here, "booking-travel.json"), JSON.stringify({ css: `translate(${k.axisVector(P, [TRAVEL, 0, 0]).map((v) => v.toFixed(2) + "px").join(",")})` }));
if (!audit) console.log(`booking figure: ${R.items.length} parts, ${(html.length / 1024).toFixed(1)} KB`);
