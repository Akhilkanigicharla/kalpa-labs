// The simple solids every vehicle is put together from: paint, side outlines, boxes, wheels, tubes and turned shapes.
import * as T from "three";

const V = (pts) => new T.Shape(pts.map(([x, z]) => new T.Vector2(x, z)));
const mats = new Map();
export function mat(color, kind = "paint") {
  const id = color + kind;
  if (!mats.has(id))
    mats.set(
      id,
      kind === "glass"
        ? new T.MeshPhongMaterial({ color, shininess: 160, specular: 0xbfd8ff })
        : kind === "light"
          ? new T.MeshBasicMaterial({ color })
          : new T.MeshPhongMaterial({
              color,
              shininess: kind === "matt" ? 8 : 70,
              specular: kind === "matt" ? 0x111111 : 0x666666,
            }),
    );
  return mats.get(id);
}
// Side outline pushed out to a width, with rounded edges.
export function slab(pts, width, color, { bevel = 0.02, y = 0, kind } = {}) {
  const g = new T.ExtrudeGeometry(V(pts), {
    depth: Math.max(0.001, width - 2 * bevel),
    bevelSize: bevel,
    bevelThickness: bevel,
    bevelSegments: 3,
    steps: 1,
    curveSegments: 6,
  });
  g.translate(0, 0, -(width - 2 * bevel) / 2);
  g.rotateX(Math.PI / 2);
  const m = new T.Mesh(g, mat(color, kind));
  m.position.y = y;
  return m;
}
export function box(l, w, h, x, y, z, color, kind) {
  const m = new T.Mesh(new T.BoxGeometry(l, w, h), mat(color, kind));
  m.position.set(x, y, z);
  return m;
}
function wheel(x, y, r, w = 0.07) {
  const g = new T.Group(),
    c = (rr, ww, col) => {
      const m = new T.Mesh(new T.CylinderGeometry(rr, rr, ww, 20), mat(col, "matt"));
      return m;
    };
  g.add(c(r, w, 0x16181d), c(r * 0.55, w * 1.08, 0xcfd6df));
  g.position.set(x, y, r);
  return g;
}
export const wheels = (g, xs, y, r, w) =>
  xs.forEach((x) => {
    g.add(wheel(x, y, r, w), wheel(x, -y, r, w));
  });
export function tube(pts, r, color, kind, sides = 12) {
  const c = new T.CatmullRomCurve3(pts.map((p) => new T.Vector3(...p)));
  return new T.Mesh(new T.TubeGeometry(c, 24, r, sides, false), mat(color, kind));
}
export function lathe(pts, color, kind, seg = 28) {
  const g = new T.LatheGeometry(
    pts.map(([x, r]) => new T.Vector2(r, x)),
    seg,
  );
  g.rotateZ(-Math.PI / 2);
  return new T.Mesh(g, mat(color, kind));
}
