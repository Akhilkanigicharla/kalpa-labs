// The route on the ground: a line of constant screen width with a dark edge and soft glow, coloured along its length and cut at
// the vehicle. Flights leave the ground and curve over it.
import * as T from "three";
import { R, slerp } from "./geo.js";
import { LINES } from "./looks.js";

const vert = `attribute vec3 prev; attribute vec3 next; attribute float side; attribute float dist; attribute vec3 up;
uniform vec2 uView; uniform float uW; uniform vec3 uEye; varying float vD; varying float vS; varying float vSee;
vec2 px(vec4 c){ return c.xy/max(c.w,1e-3)*uView*.5; }
void main(){ mat4 m=projectionMatrix*modelViewMatrix; vec4 c=m*vec4(position,1.), a=m*vec4(prev,1.), b=m*vec4(next,1.);
 vec2 p=px(c), q=a.w>1e-3?px(a):p, r=b.w>1e-3?px(b):p; vec2 d1=p-q, d2=r-p; float l1=length(d1), l2=length(d2);
 vec2 t=l1<1e-4?d2/max(l2,1e-4):l2<1e-4?d1/l1:normalize(d1/l1+d2/l2+1e-6); vec2 n=vec2(-t.y,t.x); float k=l1<1e-4||l2<1e-4?1.:clamp(1./max(.35,dot(n,vec2(-d1.y,d1.x)/l1)),1.,1.8);
 c.xy+=n*side*uW*.5*k/uView*2.*c.w; gl_Position=c; vD=dist; vS=side; vSee=dot(up,uEye); }`;
const frag = `precision highp float; varying float vD; varying float vS; varying float vSee; uniform float uCut,uLen,uSoft,uA; uniform vec3 uC0,uC1,uC2; uniform float uFlat;
void main(){ if(vD>uCut||vSee<1.) discard; float x=vD/uLen; vec3 c=x<.5?mix(uC0,uC1,x*2.):mix(uC1,uC2,x*2.-1.); float e=abs(vS); float a=uSoft>.5?pow(1.-e,2.2):1.-smoothstep(1.-fwidth(e)*1.2,1.,e);
 float shine=uFlat<.5&&uSoft<.5?(1.-smoothstep(.0,.55,e))*.22:0.; gl_FragColor=vec4(c+shine,a*uA); }`;

export const lift = (way, length, s) => (way === "air" ? Math.sin(Math.PI * Math.max(0, Math.min(1, s))) * Math.min(length * 0.13, 620) : 0);

export class Ribbon {
  constructor(line, { way = "road", colors = LINES.electric.colors } = {}) {
    const v = line.v, n = v.length, o = v[n >> 1].map((q) => q * R), P = [];
    for (let i = 0; i < n; i++) { const r = R + 0.02 + lift(way, line.length, line.at[i] / line.length); P.push([v[i][0] * r - o[0], v[i][1] * r - o[1], v[i][2] * r - o[2]]); }
    const pos = [], prev = [], next = [], side = [], dist = [], up = [], idx = [];
    for (let i = 0; i < n; i++) for (const s of [1, -1]) {
      pos.push(...P[i]); prev.push(...P[Math.max(0, i - 1)]); next.push(...P[Math.min(n - 1, i + 1)]); side.push(s); dist.push(line.at[i]); up.push(...v[i].map((q) => q * (1 + lift(way, line.length, line.at[i] / line.length) / R)));
      if (s === 1 && i < n - 1) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    }
    const g = new T.BufferGeometry(), f = (name, arr, k) => g.setAttribute(name, new T.Float32BufferAttribute(arr, k));
    f("position", pos, 3); f("prev", prev, 3); f("next", next, 3); f("side", side, 1); f("dist", dist, 1); f("up", up, 3); g.setIndex(idx);
    const base = { uView: { value: new T.Vector2(1, 1) }, uEye: { value: new T.Vector3() }, uCut: { value: 0 }, uLen: { value: line.length } };
    const c = colors.map((x) => { const q = new T.Color(); q.setStyle(x, T.LinearSRGBColorSpace); return new T.Vector3(q.r, q.g, q.b); });
    const layer = (w, a, soft, cs, order, flat = 0) => {
      const m = new T.Mesh(g, new T.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, side: T.DoubleSide, vertexShader: vert, fragmentShader: frag, uniforms: { ...base, uW: { value: 1 }, uA: { value: a }, uSoft: { value: soft }, uFlat: { value: flat }, uC0: { value: cs[0] }, uC1: { value: cs[1] }, uC2: { value: cs[2] } } }));
      m.userData.w = w; m.frustumCulled = false; m.renderOrder = order; m.position.set(...o); return m;
    };
    const dark = [0, 0, 0].map(() => new T.Vector3(0.03, 0.05, 0.1));
    this.group = new T.Group(); this.base = base; this.g = g;
    if (way === "air") this.group.add(layer(1.5, 0.32, 1, dark, 30, 1));
    this.group.add(layer(4.6, 0.42, 1, c, 31), layer(1.62, 0.82, 0, dark, 32, 1), layer(1, 1, 0, c, 33));
  }
  update({ cut, W, H, eye, width, glow = 1 }) {
    this.group.visible = cut > 0; if (!this.group.visible) return;
    this.base.uCut.value = cut; this.base.uView.value.set(W, H); this.base.uEye.value.copy(eye).divideScalar(R);
    for (const m of this.group.children) { m.material.uniforms.uW.value = m.userData.w * width; if (m.userData.w > 4) m.material.uniforms.uA.value = 0.42 * glow; }
  }
  dispose() { this.g.dispose(); for (const m of this.group.children) m.material.dispose(); }
}
// Straight sea lanes and flights need points close enough to bend with the Earth.
export function dense(line, step, measure) {
  const out = [];
  for (let i = 0; i < line.points.length - 1; i++) { const k = Math.max(1, Math.ceil((line.at[i + 1] - line.at[i]) / step)); for (let j = 0; j < k; j++) out.push(j ? toLL(slerp(line.v[i], line.v[i + 1], j / k)) : line.points[i]); }
  out.push(line.points[line.points.length - 1]);
  return measure(out);
}
const toLL = (v) => [Math.atan2(v[1], v[0]) * 180 / Math.PI, Math.asin(v[2]) * 180 / Math.PI];
