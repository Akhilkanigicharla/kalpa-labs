// Our own vehicles, shaped in code (no downloaded models, so nothing to license). Length 1 along +x, up is +z, left is +y.
import * as T from "three";
import { VEHICLES } from "./vehicle-list.js";

const V = (pts) => new T.Shape(pts.map(([x, z]) => new T.Vector2(x, z)));
const mats = new Map();
function mat(color, kind = "paint") {
  const id = color + kind;
  if (!mats.has(id)) mats.set(id, kind === "glass" ? new T.MeshPhongMaterial({ color, shininess: 160, specular: 0xbfd8ff })
    : kind === "light" ? new T.MeshBasicMaterial({ color })
    : new T.MeshPhongMaterial({ color, shininess: kind === "matt" ? 8 : 70, specular: kind === "matt" ? 0x111111 : 0x666666 }));
  return mats.get(id);
}
// Side outline pushed out to a width, with rounded edges.
function slab(pts, width, color, { bevel = 0.02, y = 0, kind } = {}) {
  const g = new T.ExtrudeGeometry(V(pts), { depth: Math.max(0.001, width - 2 * bevel), bevelSize: bevel, bevelThickness: bevel, bevelSegments: 3, steps: 1, curveSegments: 6 });
  g.translate(0, 0, -(width - 2 * bevel) / 2); g.rotateX(Math.PI / 2);
  const m = new T.Mesh(g, mat(color, kind)); m.position.y = y; return m;
}
function box(l, w, h, x, y, z, color, kind) { const m = new T.Mesh(new T.BoxGeometry(l, w, h), mat(color, kind)); m.position.set(x, y, z); return m; }
function wheel(x, y, r, w = 0.07) {
  const g = new T.Group(), c = (rr, ww, col) => { const m = new T.Mesh(new T.CylinderGeometry(rr, rr, ww, 20), mat(col, "matt")); return m; };
  g.add(c(r, w, 0x16181d), c(r * 0.55, w * 1.08, 0xcfd6df)); g.position.set(x, y, r); return g;
}
const wheels = (g, xs, y, r, w) => xs.forEach((x) => { g.add(wheel(x, y, r, w), wheel(x, -y, r, w)); });
function tube(pts, r, color, kind, sides = 12) { const c = new T.CatmullRomCurve3(pts.map((p) => new T.Vector3(...p))); return new T.Mesh(new T.TubeGeometry(c, 24, r, sides, false), mat(color, kind)); }
function lathe(pts, color, kind, seg = 28) { const g = new T.LatheGeometry(pts.map(([x, r]) => new T.Vector2(r, x)), seg); g.rotateZ(-Math.PI / 2); return new T.Mesh(g, mat(color, kind)); }

function car(color) {
  const g = new T.Group();
  g.add(slab([[-0.48, 0.1], [0.47, 0.1], [0.485, 0.2], [0.44, 0.245], [0.2, 0.275], [-0.44, 0.285], [-0.485, 0.25]], 0.42, color, { bevel: 0.035 }));
  g.add(slab([[-0.36, 0.27], [0.2, 0.27], [0.06, 0.4], [-0.24, 0.405]], 0.36, 0x1b2733, { bevel: 0.03, kind: "glass" }));
  g.add(slab([[-0.225, 0.4], [0.045, 0.4], [0.02, 0.418], [-0.2, 0.42]], 0.33, color, { bevel: 0.015 }));
  wheels(g, [-0.3, 0.3], 0.2, 0.095);
  for (const y of [0.14, -0.14]) g.add(box(0.02, 0.09, 0.045, 0.497, y, 0.2, 0xfff3c4, "light"), box(0.02, 0.09, 0.04, -0.502, y, 0.225, 0xff3b30, "light"));
  return g;
}
function suv(color) {
  const g = new T.Group();
  g.add(slab([[-0.48, 0.13], [0.47, 0.13], [0.48, 0.28], [0.22, 0.32], [-0.48, 0.32]], 0.46, color, { bevel: 0.035 }));
  g.add(slab([[-0.46, 0.31], [0.2, 0.31], [0.1, 0.47], [-0.44, 0.475]], 0.41, 0x1b2733, { bevel: 0.03, kind: "glass" }));
  g.add(slab([[-0.45, 0.47], [0.09, 0.47], [0.07, 0.495], [-0.43, 0.5]], 0.4, color, { bevel: 0.015 }));
  g.add(box(0.2, 0.26, 0.09, -0.27, 0, 0.555, 0xc98a4b, "matt"), box(0.16, 0.24, 0.07, -0.08, 0, 0.545, 0x3e7d6b, "matt"));
  wheels(g, [-0.29, 0.3], 0.22, 0.115, 0.085);
  for (const y of [0.16, -0.16]) g.add(box(0.02, 0.09, 0.05, 0.5, y, 0.245, 0xfff3c4, "light"), box(0.02, 0.06, 0.09, -0.505, y, 0.26, 0xff3b30, "light"));
  return g;
}
function bus(color) {
  const g = new T.Group();
  g.add(slab([[-0.5, 0.07], [0.5, 0.07], [0.5, 0.2], [-0.5, 0.2]], 0.25, color, { bevel: 0.015 }));
  g.add(slab([[-0.495, 0.19], [0.495, 0.19], [0.48, 0.3], [-0.495, 0.3]], 0.243, 0x18232e, { bevel: 0.012, kind: "glass" }));
  g.add(slab([[-0.5, 0.295], [0.48, 0.295], [0.465, 0.335], [-0.49, 0.335]], 0.25, 0xf7f8fa, { bevel: 0.018 }));
  g.add(box(0.17, 0.15, 0.03, -0.2, 0, 0.365, 0xd9dee5), box(0.1, 0.12, 0.022, 0.18, 0, 0.36, 0xd9dee5));
  for (let i = 0; i < 6; i++) for (const y of [0.124, -0.124]) g.add(box(0.012, 0.006, 0.1, -0.38 + i * 0.15, y, 0.247, 0xf7f8fa));
  wheels(g, [-0.33, -0.24, 0.32], 0.112, 0.062, 0.04);
  for (const y of [0.09, -0.09]) g.add(box(0.012, 0.04, 0.03, 0.516, y, 0.12, 0xfff3c4, "light"), box(0.012, 0.03, 0.05, -0.516, y, 0.14, 0xff3b30, "light"));
  return g;
}
function camper(color) {
  const g = new T.Group();
  g.add(slab([[-0.48, 0.1], [0.45, 0.1], [0.48, 0.2], [0.45, 0.27], [-0.48, 0.27]], 0.4, color, { bevel: 0.04 }));
  g.add(slab([[-0.47, 0.26], [0.445, 0.26], [0.36, 0.42], [-0.45, 0.42]], 0.375, 0x1b2733, { bevel: 0.03, kind: "glass" }));
  g.add(slab([[-0.47, 0.415], [0.36, 0.415], [0.31, 0.48], [-0.44, 0.48]], 0.39, 0xfdf7ec, { bevel: 0.035 }));
  g.add(box(0.62, 0.09, 0.03, -0.08, 0, 0.545, 0xff8a5c, "matt"));
  wheels(g, [-0.29, 0.29], 0.19, 0.095);
  for (const y of [0.13, -0.13]) g.add(box(0.015, 0.07, 0.07, 0.505, y, 0.19, 0xfff3c4, "light"), box(0.015, 0.05, 0.07, -0.515, y, 0.2, 0xff3b30, "light"));
  return g;
}
function auto(color) { // three-wheeler
  const g = new T.Group();
  g.add(slab([[-0.42, 0.12], [0.36, 0.12], [0.46, 0.3], [0.36, 0.36], [0.2, 0.2], [-0.05, 0.2], [-0.1, 0.38], [-0.42, 0.38]], 0.46, color, { bevel: 0.03 }));
  g.add(slab([[-0.42, 0.38], [-0.4, 0.7], [0.18, 0.7], [0.36, 0.37], [0.31, 0.36], [0.15, 0.63], [-0.34, 0.63], [-0.36, 0.38]], 0.47, 0xf6c915, { bevel: 0.02 }));
  g.add(slab([[0.17, 0.62], [0.19, 0.62], [0.35, 0.36], [0.33, 0.36]], 0.38, 0x9fc4dd, { bevel: 0.005, kind: "glass" }));
  g.add(box(0.12, 0.4, 0.2, -0.3, 0, 0.45, 0x2a2f36, "matt"));
  g.add(wheel(0.33, 0, 0.11, 0.07)); wheels(g, [-0.28], 0.2, 0.11, 0.06);
  g.add(box(0.03, 0.1, 0.08, 0.465, 0, 0.32, 0xfff3c4, "light"));
  return g;
}
function rider(g, x, z, shirt) {
  g.add(tube([[x - 0.06, 0, z], [x - 0.02, 0, z + 0.14], [x + 0.04, 0, z + 0.27]], 0.075, shirt, "matt"));
  const h = new T.Mesh(new T.SphereGeometry(0.095, 20, 16), mat(0xf4f5f7)); h.position.set(x + 0.09, 0, z + 0.4); g.add(h);
  g.add(box(0.05, 0.13, 0.06, x + 0.165, 0, z + 0.4, 0x1b2733, "glass"));
  for (const y of [0.075, -0.075]) g.add(tube([[x + 0.03, y, z + 0.24], [x + 0.17, y * 1.7, z + 0.13], [x + 0.3, y * 2, z + 0.13]], 0.03, shirt, "matt"), tube([[x - 0.05, y, z], [x + 0.14, y * 1.3, z - 0.02], [x + 0.06, y * 1.3, z - 0.24]], 0.038, 0x2c3e57, "matt"));
}
function motorbike(color) {
  const g = new T.Group();
  g.add(wheel(-0.33, 0, 0.17, 0.08), wheel(0.35, 0, 0.17, 0.07));
  g.add(slab([[-0.42, 0.36], [-0.1, 0.3], [0.05, 0.3], [0.2, 0.42], [0.08, 0.47], [-0.1, 0.4], [-0.42, 0.42]], 0.15, color, { bevel: 0.03 }));
  g.add(slab([[-0.16, 0.14], [0.14, 0.14], [0.12, 0.3], [-0.12, 0.3]], 0.13, 0x3a4048, { bevel: 0.02 }));
  g.add(tube([[0.35, 0, 0.17], [0.27, 0, 0.36], [0.22, 0, 0.5]], 0.03, 0xaeb6c0), tube([[0.2, 0.17, 0.53], [0.24, 0, 0.51], [0.2, -0.17, 0.53]], 0.022, 0x22262c, "matt"));
  g.add(box(0.05, 0.1, 0.09, 0.32, 0, 0.45, 0xfff3c4, "light"), box(0.14, 0.24, 0.16, -0.4, 0, 0.52, 0x6b4a32, "matt"));
  rider(g, -0.1, 0.47, 0xe2574c); return g;
}
function bicycle(color) {
  const g = new T.Group(), ring = (x) => { const m = new T.Mesh(new T.TorusGeometry(0.19, 0.022, 8, 28), mat(0x1b1e24, "matt")); m.rotation.x = Math.PI / 2; m.position.set(x, 0, 0.21); g.add(m); };
  ring(-0.3); ring(0.3);
  for (const l of [[[-0.3, 0, 0.21], [-0.12, 0, 0.42]], [[-0.3, 0, 0.21], [-0.02, 0, 0.2]], [[-0.02, 0, 0.2], [-0.12, 0, 0.46]], [[-0.02, 0, 0.2], [0.22, 0, 0.45]], [[-0.12, 0, 0.43], [0.22, 0, 0.45]], [[0.3, 0, 0.21], [0.2, 0, 0.53]]]) g.add(tube([l[0], [(l[0][0] + l[1][0]) / 2, 0, (l[0][2] + l[1][2]) / 2], l[1]], 0.02, color));
  g.add(tube([[0.17, 0.13, 0.55], [0.22, 0, 0.54], [0.17, -0.13, 0.55]], 0.018, 0x22262c, "matt"));
  rider(g, -0.1, 0.5, 0x2f8f6b); return g;
}
function walker(color) {
  const g = new T.Group();
  g.add(tube([[-0.02, 0, 0.42], [0, 0, 0.6], [0.03, 0, 0.76]], 0.12, color, "matt"));
  const h = new T.Mesh(new T.SphereGeometry(0.115, 20, 16), mat(0xe3b08a, "matt")); h.position.set(0.05, 0, 0.98); g.add(h);
  const hat = new T.Mesh(new T.CylinderGeometry(0.19, 0.19, 0.02, 24), mat(0xe9d6a7, "matt")); hat.rotation.x = Math.PI / 2; hat.position.set(0.05, 0, 1.03); g.add(hat);
  const cap = new T.Mesh(new T.CylinderGeometry(0.1, 0.115, 0.1, 24), mat(0xe9d6a7, "matt")); cap.rotation.x = Math.PI / 2; cap.position.set(0.05, 0, 1.08); g.add(cap);
  g.add(slab([[-0.27, 0.42], [-0.12, 0.42], [-0.12, 0.84], [-0.25, 0.8]], 0.24, 0xe8743b, { bevel: 0.03, kind: "matt" }));
  for (const [y, k] of [[0.07, 1], [-0.07, -1]]) g.add(tube([[-0.02, y, 0.44], [0.05 * k + 0.03, y, 0.22], [0.14 * k, y, 0.03]], 0.05, 0x33475f, "matt"), tube([[0.03, y * 2, 0.74], [-0.06 * k, y * 2.3, 0.58], [0.08 - 0.1 * k, y * 2.2, 0.45]], 0.035, color, "matt"));
  return g;
}
function coach(color, engine) {
  const g = new T.Group(), top = 0xf4f6f9;
  const prof = engine ? [[-0.49, 0.08], [0.44, 0.08], [0.5, 0.14], [0.46, 0.24], [-0.49, 0.24]] : [[-0.49, 0.08], [0.49, 0.08], [0.49, 0.24], [-0.49, 0.24]];
  g.add(slab(prof, 0.24, color, { bevel: 0.015 }));
  g.add(slab(engine ? [[-0.485, 0.17], [0.3, 0.17], [0.3, 0.215], [-0.485, 0.215]] : [[-0.45, 0.17], [0.45, 0.17], [0.45, 0.215], [-0.45, 0.215]], 0.246, 0x18232e, { bevel: 0.004, kind: "glass" }));
  g.add(slab(engine ? [[-0.49, 0.235], [0.45, 0.235], [0.37, 0.3], [-0.49, 0.3]] : [[-0.49, 0.235], [0.49, 0.235], [0.49, 0.3], [-0.49, 0.3]], 0.23, top, { bevel: 0.03 }));
  if (engine) { g.add(slab([[0.4, 0.2], [0.475, 0.2], [0.415, 0.275], [0.37, 0.275]], 0.2, 0x18232e, { bevel: 0.01, kind: "glass" })); for (const y of [0.075, -0.075]) g.add(box(0.012, 0.035, 0.03, 0.512, y, 0.135, 0xfff3c4, "light")); }
  g.add(box(0.2, 0.17, 0.05, -0.32, 0, 0.055, 0x272b31, "matt"), box(0.2, 0.17, 0.05, 0.3, 0, 0.055, 0x272b31, "matt"));
  return g;
}
function plane(color) {
  const g = new T.Group(), w = 0xf7f9fc;
  g.add(lathe([[-0.5, 0.004], [-0.4, 0.03], [-0.24, 0.055], [0.3, 0.058], [0.41, 0.05], [0.475, 0.028], [0.5, 0.003]], w));
  const flat = (pts, h, z, col, y = 1) => { const s = new T.Shape(pts.map(([x, yy]) => new T.Vector2(x, yy * y))), e = new T.ExtrudeGeometry(s, { depth: h, bevelSize: 0.006, bevelThickness: 0.006, bevelSegments: 2 }), m = new T.Mesh(e, mat(col)); m.position.z = z; return m; };
  for (const s of [1, -1]) {
    const wing = flat([[0.12, 0.03], [-0.13, 0.47], [-0.19, 0.47], [-0.06, 0.03]], 0.012, -0.03, w, s); wing.rotation.x = 0.09 * s; g.add(wing);
    const tip = flat([[-0.115, 0.43], [-0.13, 0.475], [-0.19, 0.475], [-0.175, 0.43]], 0.014, -0.031, color, s); tip.rotation.x = 0.09 * s; g.add(tip);
    g.add(flat([[-0.36, 0.02], [-0.45, 0.17], [-0.49, 0.17], [-0.45, 0.02]], 0.008, 0.01, w, s));
    const e = lathe([[-0.07, 0.018], [-0.02, 0.03], [0.05, 0.032], [0.07, 0.026]], color); e.position.set(0.03, 0.17 * s, -0.045); g.add(e);
  }
  g.add(slab([[-0.33, 0.04], [-0.44, 0.2], [-0.495, 0.2], [-0.46, 0.03]], 0.018, color, { bevel: 0.005 }));
  g.add(box(0.03, 0.06, 0.018, 0.43, 0, 0.03, 0x1b2733, "glass"), box(0.6, 0.119, 0.008, 0, 0, 0.018, 0x31506e, "glass"));
  return g;
}
function boat(color) {
  const g = new T.Group();
  const hull = new T.Shape([[-0.48, 0.13], [0.1, 0.15], [0.33, 0.1], [0.5, 0], [0.33, -0.1], [0.1, -0.15], [-0.48, -0.13]].map(([x, y]) => new T.Vector2(x, y)));
  const h = new T.Mesh(new T.ExtrudeGeometry(hull, { depth: 0.09, bevelSize: 0.015, bevelThickness: 0.02, bevelSegments: 3 }), mat(color)); h.position.z = 0.02; g.add(h);
  const d = new T.Mesh(new T.ExtrudeGeometry(hull, { depth: 0.012, bevelEnabled: false }), mat(0xf7f9fc)); d.position.z = 0.13; g.add(d);
  g.add(slab([[-0.36, 0.14], [0.16, 0.14], [0.1, 0.23], [-0.36, 0.23]], 0.2, 0xf7f9fc, { bevel: 0.015 }), slab([[-0.3, 0.165], [0.14, 0.165], [0.115, 0.205], [-0.3, 0.205]], 0.205, 0x1b2733, { bevel: 0.003, kind: "glass" }));
  g.add(slab([[-0.28, 0.23], [0.04, 0.23], [-0.01, 0.3], [-0.28, 0.3]], 0.15, 0xf7f9fc, { bevel: 0.012 }), box(0.05, 0.05, 0.12, -0.2, 0, 0.35, color));
  return g;
}
function ship() { // old sailing ship: wooden hull, three masts, sails leaning so they read from above
  const g = new T.Group(), wood = 0x7a4a28, deck = 0xd2a56b, sail = 0xfbf5e6;
  g.add(slab([[-0.46, 0.02], [0.34, 0.02], [0.5, 0.16], [-0.5, 0.16]], 0.2, wood, { bevel: 0.05, kind: "matt" }), box(0.84, 0.19, 0.02, -0.03, 0, 0.17, deck, "matt"), box(0.2, 0.24, 0.09, -0.39, 0, 0.2, wood, "matt"));
  g.add(tube([[0.42, 0, 0.17], [0.55, 0, 0.22], [0.66, 0, 0.27]], 0.012, wood, "matt"));
  for (const [x, w, h] of [[0.26, 0.42, 0.26], [-0.02, 0.54, 0.32], [-0.29, 0.4, 0.24]]) {
    g.add(tube([[x, 0, 0.15], [x, 0, 0.45], [x, 0, 0.28 + h * 1.5]], 0.013, wood, "matt"));
    for (const [z, k] of [[0.3, 1], [0.3 + h * 0.78, 0.7]]) { const s = box(0.022, w * k, h * 0.74, x + 0.035, 0, z + 0.02, k === 1 ? 0xf3ead2 : 0xfffaf0, "light"); s.rotation.y = -0.75; g.add(s); }
  }
  g.add(box(0.1, 0.008, 0.05, -0.34, 0, 0.67, 0xd0392b, "matt")); return g;
}
function liner() { // steamship of the 1880s: dark hull, white deck house, two masts and a tall funnel
  const g = new T.Group(), black = 0x23272e, cream = 0xf6f1e4, red = 0xb5392c, wood = 0x8a5a34;
  g.add(slab([[-0.45, 0.02], [0.42, 0.02], [0.52, 0.15], [-0.52, 0.15]], 0.15, black, { bevel: 0.045, kind: "matt" }), box(0.9, 0.16, 0.02, -0.01, 0, 0.165, 0xd9b98a, "matt"), box(0.86, 0.236, 0.022, 0, 0, 0.035, red, "matt"));
  g.add(slab([[-0.27, 0.17], [0.2, 0.17], [0.18, 0.25], [-0.27, 0.25]], 0.15, cream, { bevel: 0.012 }), box(0.12, 0.17, 0.06, 0.13, 0, 0.28, cream));
  const f = lathe([[0, 0.05], [0.2, 0.048], [0.201, 0.052], [0.26, 0.052]], red), t = lathe([[0, 0.053], [0.05, 0.053]], black); f.rotation.y = t.rotation.y = -Math.PI / 2; f.position.set(-0.05, 0, 0.24); t.position.set(-0.05, 0, 0.49); g.add(f, t);
  for (const x of [0.32, -0.36]) g.add(tube([[x, 0, 0.16], [x - 0.01, 0, 0.4], [x - 0.02, 0, 0.62]], 0.011, wood, "matt"), box(0.012, 0.2, 0.012, x - 0.013, 0, 0.5, wood, "matt")); return g;
}
function steam(color, engine) { // steam train: engine with boiler and chimney, then short coaches with a gap between them
  const g = new T.Group(), black = 0x24282e;
  if (engine) {
    const b = lathe([[-0.24, 0.02], [-0.24, 0.1], [0.4, 0.1], [0.42, 0.02]], black); b.position.z = 0.24; g.add(b, box(0.86, 0.22, 0.05, 0, 0, 0.11, color, "matt"), box(0.24, 0.26, 0.28, -0.3, 0, 0.26, color), box(0.3, 0.3, 0.03, -0.3, 0, 0.415, 0xf1e6cf, "matt"));
    const c = lathe([[0, 0.035], [0.13, 0.035], [0.15, 0.06], [0.18, 0.06]], black); c.rotation.y = -Math.PI / 2; c.position.set(0.3, 0, 0.32); g.add(c, box(0.03, 0.08, 0.08, 0.44, 0, 0.24, 0xfff3c4, "light")); wheels(g, [-0.28, -0.05, 0.18], 0.12, 0.09, 0.03); wheels(g, [0.36], 0.1, 0.055, 0.03);
  } else {
    g.add(slab([[-0.41, 0.09], [0.41, 0.09], [0.41, 0.3], [-0.41, 0.3]], 0.25, color, { bevel: 0.015 }), box(0.87, 0.2, 0.05, 0, 0, 0.32, 0xf1e6cf, "matt"), box(0.96, 0.04, 0.03, 0, 0, 0.09, black, "matt")); wheels(g, [-0.3, 0.3], 0.1, 0.055, 0.03);
    for (let i = 0; i < 5; i++) for (const y of [0.129, -0.129]) g.add(box(0.08, 0.008, 0.08, -0.3 + i * 0.15, y, 0.225, 0xffe9a8, "light"));
  }
  return g;
}
function cart(color) { // horse and cart
  const g = new T.Group(), horse = 0x8a5a34, dark = 0x3a2418;
  g.add(slab([[0.1, 0.24], [0.4, 0.24], [0.42, 0.38], [0.1, 0.38]], 0.13, horse, { bevel: 0.04, kind: "matt" }), tube([[0.38, 0, 0.34], [0.44, 0, 0.46], [0.47, 0, 0.54]], 0.045, horse, "matt"), tube([[0.45, 0, 0.55], [0.51, 0, 0.53], [0.58, 0, 0.48]], 0.036, horse, "matt"), tube([[0.36, 0, 0.42], [0.41, 0, 0.52], [0.44, 0, 0.59]], 0.022, dark, "matt"), tube([[0.09, 0, 0.36], [0.05, 0, 0.28], [0.05, 0, 0.18]], 0.02, dark, "matt"));
  for (const x of [0.15, 0.37]) for (const y of [0.05, -0.05]) g.add(tube([[x, y, 0.26], [x + 0.01, y, 0.13], [x, y, 0.01]], 0.02, horse, "matt"));
  g.add(slab([[-0.5, 0.2], [0, 0.2], [0.03, 0.34], [-0.53, 0.34]], 0.3, color, { bevel: 0.015, kind: "matt" }), box(0.42, 0.24, 0.1, -0.25, 0, 0.38, 0xd9b98a, "matt")); for (const y of [0.1, -0.1]) g.add(tube([[-0.02, y, 0.24], [0.14, y, 0.27], [0.3, y, 0.27]], 0.012, dark, "matt"));
  wheels(g, [-0.26], 0.2, 0.16, 0.035); return g;
}

const MAKE = { car, suv, camper, bus, motorbike, auto, bicycle, walk: walker, train: coach, plane, boat, ship, liner, steam, cart };
export { VEHICLES };
export function build(id, color) {
  const v = VEHICLES[id] || VEHICLES.car, n = v.parts || 1, out = [];
  for (let i = 0; i < n; i++) out.push((MAKE[id] || car)(color ?? v.color, i === 0));
  return { ...v, id, meshes: out };
}
