// Puts one moment of the film on a canvas: globe, route, vehicle, words. The preview and the export both call draw(t).
import * as T from "three";
import { Globe } from "./globe.js";
import { Ribbon, lift, dense } from "./ribbon.js";
import { LINES } from "./looks.js";
import { build } from "./vehicles.js";
import { drawOverlay } from "./overlay.js";
import { FLAT } from "./flat.js";
import { makePlan, spanFor } from "./plan.js";
import { R, measure, pointAt, soften, toVec, add, norm, cross, dot } from "./geo.js";

const vec = (a) => new T.Vector3(a[0], a[1], a[2]);

// Which way a vehicle points at d km along a leg: along the line, and nose up or down on a flight. null on a line with no direction.
function poseAt({ line, way }, d, half) {
  const p = pointAt(line, d),
    a = pointAt(line, Math.max(0, d - half)),
    z = pointAt(line, Math.min(line.length, d + half)),
    along = add(z, a, -1),
    flat = add(along, p, -dot(along, p));
  if (Math.hypot(...flat) < 1e-12) return null;
  const ground = norm(flat),
    side = norm(cross(p, ground)),
    high = (k) => lift(way, line.length, d / line.length + k),
    slope = (high(0.01) - high(-0.01)) / (line.length * 0.02), // 0 on land and water
    fwd = slope ? norm(add(ground, p, slope)) : ground,
    up = slope ? norm(cross(fwd, side)) : p;
  return { p, ground, side, fwd, up, at: vec(p).multiplyScalar(R + high(0) + 0.02) };
}
export class TripScene {
  constructor({
    canvas,
    loadTile,
    flags = () => null,
    countries = (c) => c,
    photos = () => null,
    maxZoom = 10,
    onLoad,
    glCanvas,
  }) {
    Object.assign(this, { canvas, flags, countries, photos });
    this.x = canvas.getContext("2d", { alpha: false });
    this.gl = new T.WebGLRenderer({ canvas: glCanvas, antialias: true, alpha: false, powerPreference: "high-performance" });
    this.gl.outputColorSpace = T.LinearSRGBColorSpace;
    this.gl.autoClear = false;
    T.ColorManagement.enabled = false;
    this.camera = new T.PerspectiveCamera();
    this.globe = new Globe(loadTile, { maxZoom, onLoad });
    this.top = new T.Scene();
    this.sky = new T.HemisphereLight(0xffffff, 0x9a8f80, 2.3);
    this.sun = new T.DirectionalLight(0xfff6e6, 2.5);
    this.top.add(this.sky, this.sun, this.sun.target);
    this.shadow = new T.Mesh(
      new T.PlaneGeometry(1, 1),
      new T.ShaderMaterial({
        transparent: true,
        depthTest: false,
        depthWrite: false,
        uniforms: { a: { value: 0.5 } },
        vertexShader: "varying vec2 v; void main(){v=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
        fragmentShader:
          "varying vec2 v; uniform float a; void main(){float r=length(v);gl_FragColor=vec4(0.,.02,.05,a*pow(max(0.,1.-r),1.3));}",
      }),
    );
    this.shadow.renderOrder = -1;
    this.shadow.frustumCulled = false;
    this.ribbons = [];
    this.seat = new Map();
    this.cars = new Map();
    this.size(canvas.width, canvas.height);
  }
  size(W, H) {
    this.W = W;
    this.H = H;
    if (this.canvas.width !== W) this.canvas.width = W;
    if (this.canvas.height !== H) this.canvas.height = H;
    this.gl.setPixelRatio(1);
    this.gl.setSize(W, H, false);
  }
  // legs: [{line, way, mode, color?, palette?, km?} | null]
  set(trip, legs) {
    this.trip = trip;
    this.seat.clear();
    this.legs = legs.map(
      (l) =>
        l && {
          ...l,
          line:
            l.way === "air" || l.way === "sea" || l.line.points.length < 40
              ? dense(l.line, Math.max(1, l.line.length / 160), measure)
              : soften(l.line, Math.max(0.08, spanFor(l.line.length, l.way) / 420)),
        },
    );
    this.plan = makePlan(trip, this.legs, { aspect: this.W / this.H });
    this.globe.look(trip.look);
    for (const r of [...this.ribbons, ...(this.far || [])])
      if (r) {
        this.globe.scene.remove(r.group);
        r.dispose();
      }
    const draw = (line) => (l, i) => {
      if (!l) return null;
      const r = new Ribbon(line(l, i), { way: l.way, colors: (LINES[l.palette || trip.line] || LINES.electric).colors });
      this.globe.scene.add(r.group);
      return r;
    };
    this.ribbons = this.legs.map(draw((l) => l.line));
    this.far = this.legs.map(
      draw((l) => (l.way === "air" ? l.line : soften(l.line, Math.max(l.line.length / 60, this.plan.whole.span / 260)))),
    ); // cleaner strokes for the closing view
  }
  drop() {
    return this.W < this.H ? 0.06 : 0.02;
  }
  aim(t) {
    const st = this.plan.at(t);
    this.globe.aim(this.camera, st.cam, this.W, this.H, this.drop());
    return st;
  }
  // Loads every picture frame t needs. Export awaits it, so no frame is ever drawn half loaded.
  async ready(t, sharp) {
    this.aim(t);
    await this.globe.ready(this.camera, this.H, sharp);
  }
  draw(t, { mark = "", sharp } = {}) {
    const st = this.aim(t),
      { W, H, globe, camera, gl } = this,
      short = Math.min(W, H);
    this.rider = null;
    const missing = globe.show(camera, H, sharp),
      wide = (short / 1080) * 13 * (st.kind === "recap" ? 1 - 0.38 * Math.min(1, st.sec) : 1);
    // legs much shorter than the view use their clean far stroke; the glow fades with them so a tight web of trips stays readable
    this.ribbons.forEach((r, i) => {
      if (!r) return;
      const len = this.legs[i].line.length,
        isFar = st.kind === "recap" ? st.sec > 0.45 : st.leg !== i && st.cam.span > len * 2.4,
        o = { cut: st.drawn[i] * len, W, H, eye: camera.position, width: wide, glow: isFar ? 0.45 : 1 };
      r.update(isFar ? { ...o, cut: 0 } : o);
      this.far[i].update(isFar ? o : { ...o, cut: 0 });
    });
    gl.clear();
    gl.render(globe.scene, camera);
    gl.clearDepth();
    this.vehicle(st, short);
    gl.render(this.top, camera);
    this.x.drawImage(gl.domElement, 0, 0, W, H);
    drawOverlay(this.x, {
      trip: this.trip,
      plan: this.plan,
      st,
      W,
      H,
      project: (s) => this.project(s),
      rider: this.rider,
      seat: this.seat,
      flags: this.flags,
      countries: this.countries,
      photos: this.photos,
      mark,
    });
    return { ...st, missing };
  }
  project(s) {
    const v = toVec(s.lng, s.lat),
      p = vec(v).multiplyScalar(R),
      seen = p.dot(this.camera.position) > R * R;
    p.project(this.camera);
    return {
      x: ((p.x + 1) / 2) * this.W,
      y: ((1 - p.y) / 2) * this.H,
      seen: seen && p.z < 1,
      squash: Math.cos(this.pitch ?? 0.7),
    };
  }
  model(mode, color) {
    const k = `${mode}|${color ?? ""}`;
    if (!this.cars.has(k)) {
      const b = build(mode, color);
      b.holders = b.meshes.map((m) => {
        const h = new T.Group();
        h.matrixAutoUpdate = false;
        h.add(m);
        return h;
      });
      this.cars.set(k, b);
    }
    return this.cars.get(k);
  }
  vehicle(st, short) {
    for (const o of [...this.top.children]) if (o !== this.sky && o !== this.sun && o !== this.sun.target) this.top.remove(o);
    this.pitch = (st.cam.pitch * Math.PI) / 180;
    if (!st.vehicle || st.vehicle.scale < 0.02) return;
    const v = st.vehicle,
      leg = this.legs[v.leg],
      b = this.model(v.mode, v.color),
      parts = b.holders.length,
      L = ((b.len * short) / this.globe.pxPerKm) * v.scale;
    b.holders.forEach((h, i) => {
      const d = parts > 1 ? v.d - L * 1.02 * (i + 0.5) + L * 0.5 : v.d, // the coaches of a train follow each other
        pose = d < 0 ? null : poseAt(leg, d, L * (parts > 1 ? 0.5 : 0.75));
      if (!pose) return;
      h.matrix.makeBasis(vec(pose.fwd), vec(pose.side), vec(pose.up)).scale(new T.Vector3(L, L, L));
      h.matrix.setPosition(pose.at);
      h.matrixWorldNeedsUpdate = true;
      if (!FLAT[v.mode]) this.top.add(h, this.shade(i, pose, L, (v.mode === "plane" ? 1 : 0.62) * (parts > 1 ? 0.7 : 1.05)));
      if (i === 0) this.lead(pose, b.len * short * v.scale, v.mode);
    });
  }
  // The soft shadow under part i of a vehicle.
  shade(i, { p, ground, side }, L, wide) {
    this.extra ||= [];
    const sh = i === 0 ? this.shadow : (this.extra[i] ||= this.shadow.clone());
    sh.matrixAutoUpdate = false;
    sh.matrix.makeBasis(vec(ground), vec(side), vec(p)).scale(new T.Vector3(L * 1.35, L * wide, L));
    sh.matrix.setPosition(
      vec(p)
        .multiplyScalar(R + 0.01)
        .addScaledVector(vec(side), -L * 0.05),
    );
    return sh;
  }
  // Where the vehicle is on screen (so names keep clear of it), and the light that follows it.
  lead({ p, at, fwd }, size, id) {
    const q = at.clone().project(this.camera),
      e = this.camera.matrixWorld.elements;
    const across = fwd[0] * e[0] + fwd[1] * e[1] + fwd[2] * e[2]; // how much it heads right (+) or left (-) on screen
    if (Math.abs(across) > 0.45) this.left = across < 0; // it keeps facing the same way on a course that runs up or down
    this.rider = { id, left: !!this.left, x: ((q.x + 1) / 2) * this.W, y: ((1 - q.y) / 2) * this.H, size };
    this.sun.position
      .copy(at)
      .add(new T.Vector3(e[4], e[5], e[6]).multiplyScalar(0.6))
      .add(new T.Vector3(e[0], e[1], e[2]).multiplyScalar(0.55))
      .addScaledVector(vec(p), 1.1);
    this.sun.target.position.copy(at);
    this.sky.position.copy(vec(p));
  }
  dispose() {
    this.globe.dispose();
    for (const r of [...this.ribbons, ...(this.far || [])]) if (r) r.dispose();
    this.gl.dispose();
  }
}
