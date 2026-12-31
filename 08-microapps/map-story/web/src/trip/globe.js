// The Earth: satellite tiles bent onto a real sphere, sky and stars behind, haze at the edge. Units are km.
import * as T from "three";
import { toVec, R } from "./geo.js";
import { MAP_LOOKS as LOOKS } from "./looks.js";

const FOV = 27; // degrees across the short side of the frame
const LAT = 85.0511,
  mercator = (y, n) => (Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / n))) * 180) / Math.PI,
  latOf = (y, n) => (y <= 0 ? 90 : y >= n ? -90 : mercator(y, n)); // the outer tiles reach the poles, so there is no hole there
const tileVert = `varying vec2 vUv; varying vec3 vN; varying vec3 vP; uniform vec3 uO;
void main(){ vUv=uv; vN=normalize(uO+position); vP=(modelViewMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.); }`;
const tileFrag = `precision highp float; varying vec2 vUv; varying vec3 vN; varying vec3 vP; uniform sampler2D map; uniform vec4 uUv; uniform vec3 uCam; uniform vec4 uGrade; uniform vec3 uTint; uniform vec3 uHaze;
void main(){ vec3 c=texture2D(map,uUv.xy+vUv*uUv.zw).rgb;
 float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,uGrade.x); c=(c-.5)*uGrade.y+.5; c*=uGrade.z; c=mix(c,c*uTint,uGrade.w);
 float rim=1.-clamp(dot(normalize(uCam-vN*${R.toFixed(1)}),vN),0.,1.); c=mix(c,uHaze,pow(rim,4.5)*.8); gl_FragColor=vec4(clamp(c,0.,1.),1.); }`;
const skyFrag = `precision highp float; varying vec2 vXy; uniform vec3 uX,uY,uZ,uC; uniform vec3 uHaze;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
void main(){ vec3 d=normalize(uZ+uX*vXy.x+uY*vXy.y); float b=dot(uC,d); float h2=length(uC-d*b)/${R.toFixed(1)}; float a=max(0.,h2-1.);
 vec3 c=mix(vec3(.012,.022,.055),vec3(.03,.05,.11),exp(-a*3.)); c+=uHaze*exp(-a*26.)*.95+vec3(.10,.28,.62)*exp(-a*7.)*.55;
 vec2 g=vec2(atan(d.y,d.x)*90.,asin(d.z)*90.); vec2 i=floor(g); float s=h(i); vec2 f=fract(g)-.5; c+=step(.93,s)*smoothstep(.12,.0,length(f))*(.35+.65*h(i+7.))*(1.-exp(-a*8.));
 gl_FragColor=vec4(c,1.); }`;

function patch(z, x, y) {
  const n = 2 ** z,
    seg = z < 2 ? 32 : z < 5 ? 16 : 8,
    c = toVec(((x + 0.5) / n) * 360 - 180, latOf(y + 0.5, n)).map((q) => q * R),
    pos = [],
    uv = [],
    idx = [];
  for (let j = 0; j <= seg; j++)
    for (let i = 0; i <= seg; i++) {
      const v = toVec(((x + i / seg) / n) * 360 - 180, latOf(y + j / seg, n));
      pos.push(v[0] * R - c[0], v[1] * R - c[1], v[2] * R - c[2]);
      uv.push(i / seg, j / seg);
      if (i < seg && j < seg) {
        const a = j * (seg + 1) + i,
          b = a + seg + 1;
        idx.push(a, b, a + 1, b, b + 1, a + 1);
      }
    }
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new T.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeBoundingSphere();
  return { g, c };
}

// loadTile(z, x, y) -> ImageBitmap or canvas, or null when that tile isn't published.
export class Globe {
  constructor(loadTile, { maxZoom = 10, cache = 170, onLoad = () => {} } = {}) {
    Object.assign(this, { loadTile, maxZoom, cache, onLoad });
    this.scene = new T.Scene();
    this.tiles = new Map();
    this.shown = [];
    this.stamp = 0;
    this.camPos = new T.Vector3();
    this.u = {
      uCam: { value: this.camPos },
      uGrade: { value: new T.Vector4(1, 1, 1, 0) },
      uTint: { value: new T.Vector3(1, 1, 1) },
      uHaze: { value: new T.Vector3(0.62, 0.78, 0.95) },
    };
    this.sky = new T.Mesh(
      new T.PlaneGeometry(2, 2),
      new T.ShaderMaterial({
        depthTest: false,
        depthWrite: false,
        uniforms: {
          uX: { value: new T.Vector3() },
          uY: { value: new T.Vector3() },
          uZ: { value: new T.Vector3() },
          uC: { value: this.camPos },
          uHaze: this.u.uHaze,
        },
        vertexShader: "varying vec2 vXy; void main(){vXy=position.xy;gl_Position=vec4(position.xy,0.,1.);}",
        fragmentShader: skyFrag,
      }),
    );
    this.sky.frustumCulled = false;
    this.sky.renderOrder = -2;
    this.scene.add(this.sky);
    this.ball = new T.Mesh(
      new T.SphereGeometry(R * 0.9985, 96, 64),
      new T.MeshBasicMaterial({ color: 0x0a1f38, depthTest: false, depthWrite: false }),
    );
    this.ball.renderOrder = -1;
    this.scene.add(this.ball);
  }
  look(id) {
    const l = LOOKS[id] || LOOKS.natural;
    this.u.uGrade.value.set(...l.grade);
    this.u.uTint.value.set(...l.tint);
    this.u.uHaze.value.set(...l.haze);
    this.ball.material.color.set(id === "paper" ? 0xb9c7c4 : id === "night" ? 0x06101f : 0x0a1f38);
  }

  // Puts the camera on a shot from plan.js. `drop` moves the subject up the frame (0.08 = 8% above the middle).
  aim(camera, shot, W, H, drop = 0.05) {
    const short = Math.min(W, H),
      half = Math.tan((FOV * Math.PI) / 360),
      d = shot.span / 2 / half;
    camera.fov = (2 * Math.atan((half * H) / short) * 180) / Math.PI;
    camera.aspect = W / H;
    const up = new T.Vector3(...shot.v),
      east = new T.Vector3(0, 0, 1).cross(up).normalize(),
      north = up.clone().cross(east),
      b = (shot.bearing * Math.PI) / 180,
      fwd = north.multiplyScalar(Math.cos(b)).addScaledVector(east, Math.sin(b));
    const p = (shot.pitch * Math.PI) / 180,
      at = up.clone().multiplyScalar(R);
    camera.position
      .copy(at)
      .addScaledVector(up, d * Math.cos(p))
      .addScaledVector(fwd, -d * Math.sin(p));
    camera.up.copy(up).multiplyScalar(Math.sin(p)).addScaledVector(fwd, Math.cos(p));
    camera.lookAt(at);
    const far = camera.position.length();
    camera.near = Math.max(0.5, (far - R) * 0.05);
    camera.far = far + R;
    camera.setViewOffset(W, H, 0, Math.round(H * drop), W, H);
    camera.updateMatrixWorld(true);
    camera.updateProjectionMatrix();
    this.camPos.copy(camera.position);
    this.dist = d;
    this.pxPerKm = short / shot.span;
    const e = camera.matrixWorld.elements,
      t = Math.tan((camera.fov * Math.PI) / 360),
      k = this.sky.material.uniforms;
    k.uX.value.set(e[0], e[1], e[2]).multiplyScalar(t * camera.aspect);
    k.uY.value.set(e[4], e[5], e[6]).multiplyScalar(t);
    k.uZ.value.set(-e[8], -e[9], -e[10]).addScaledVector(k.uY.value, -2 * drop);
  }

  // Which tiles this shot needs, finest first where the ground is close.
  want(camera, H, sharp = 1.15) {
    const f = H / 2 / Math.tan((camera.fov * Math.PI) / 360),
      fr = new T.Frustum().setFromProjectionMatrix(
        new T.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
      ),
      out = [],
      cam = camera.position,
      ball = new T.Sphere(),
      c2 = cam.length();
    const go = (z, x, y) => {
      const t = this.tile(z, x, y),
        c = t.c,
        r = t.g.boundingSphere.radius;
      ball.center.set(...c);
      ball.radius = r;
      if (z > 1) {
        if (!fr.intersectsSphere(ball)) return;
        const cos = (cam.x * c[0] + cam.y * c[1] + cam.z * c[2]) / c2 / R; // behind the horizon?
        if (Math.acos(Math.min(1, Math.max(-1, cos))) - r / R > Math.acos(Math.min(1, R / c2))) return;
      }
      const d = Math.max(1, cam.distanceTo(ball.center) - r * 0.75),
        px = ((r * 1.414) / d) * f;
      out.push(t);
      if (z < this.maxZoom && (z < 2 || px > 512 * sharp))
        for (let i = 0; i < 4; i++) go(z + 1, 2 * x + (i & 1), 2 * y + (i >> 1));
    };
    go(0, 0, 0);
    return out;
  }
  tile(z, x, y) {
    const k = `${z}/${x}/${y}`;
    let t = this.tiles.get(k);
    if (!t) {
      t = { k, z, x, y, ...patch(z, x, y), state: "new", used: 0 };
      this.tiles.set(k, t);
    }
    return t;
  }
  fetch(t) {
    if (t.state !== "new") return t.job;
    t.state = "busy";
    t.job = Promise.resolve(this.loadTile(t.z, t.x, t.y))
      .then((img) => {
        if (!img) {
          t.state = "none";
          return;
        }
        const tex = new T.Texture(img);
        tex.flipY = false;
        tex.colorSpace = T.NoColorSpace;
        tex.anisotropy = 8;
        tex.minFilter = T.LinearMipmapLinearFilter;
        tex.needsUpdate = true;
        const px = img.width || 512,
          h = 0.5 / px;
        const m = new T.Mesh(
          t.g,
          new T.ShaderMaterial({
            depthTest: false,
            depthWrite: false,
            vertexShader: tileVert,
            fragmentShader: tileFrag,
            uniforms: {
              ...this.u,
              map: { value: tex },
              uO: { value: new T.Vector3(...t.c) },
              uUv: { value: new T.Vector4(h, h, 1 - 2 * h, 1 - 2 * h) },
            },
          }),
        );
        m.position.set(...t.c);
        m.renderOrder = t.z;
        m.frustumCulled = false;
        t.mesh = m;
        t.tex = tex;
        t.state = "ready";
        this.onLoad();
      })
      .catch(() => {
        t.state = "new";
        t.fails = (t.fails || 0) + 1;
        if (t.fails > 3) t.state = "none";
      });
    return t.job;
  }
  // Shows what is loaded for this shot (coarse under fine, so there are no holes) and asks for the rest. Resolves when all is in.
  async ready(camera, H, sharp) {
    for (let i = 0; i < 4; i++) {
      const w = this.want(camera, H, sharp).filter((t) => t.state === "new" || t.state === "busy");
      if (!w.length) return;
      await Promise.all(w.map((t) => this.fetch(t)));
    }
  }
  show(camera, H, sharp) {
    this.stamp++;
    const list = this.want(camera, H, sharp);
    for (const t of list) {
      t.used = this.stamp;
      if (t.state === "new") this.fetch(t);
    }
    const now = list.filter((t) => t.state === "ready");
    for (const t of this.shown) if (t.used !== this.stamp) this.scene.remove(t.mesh);
    for (const t of now) if (t.mesh.parent !== this.scene) this.scene.add(t.mesh);
    this.shown = now;
    const ready = [...this.tiles.values()].filter((t) => t.state === "ready");
    if (ready.length > this.cache)
      for (const t of ready
        .filter((q) => q.used !== this.stamp && q.z > 2)
        .sort((a, b) => a.used - b.used)
        .slice(0, ready.length - this.cache))
        this.drop(t);
    return list.length - now.length - list.filter((t) => t.state === "none").length;
  }
  drop(t) {
    this.scene.remove(t.mesh);
    t.tex.dispose();
    if (t.tex.image && t.tex.image.close) t.tex.image.close();
    t.mesh.material.dispose();
    t.g.dispose();
    this.tiles.delete(t.k);
  }
  dispose() {
    for (const t of [...this.tiles.values()]) if (t.mesh) this.drop(t);
    this.tiles.clear();
    this.shown = [];
  }
}
export { LAT, FOV };
