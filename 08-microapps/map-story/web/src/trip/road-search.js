// Finds the quickest way through a road graph: A* with a small heap, kept apart so tests can run it on made-up roads.
import { km } from "./geo.js";

export const Q = 32768,
  SPAN = 2 ** 23; // node key = x * SPAN + y, exact in a double
export const FACTOR = [1, 1.08, 1.25, 1.55, 2.1, 2.6, 0, 0, 1]; // motorway, trunk, primary, secondary, tertiary, ferry, -, -, rail
export const pt = (xy, i) => [xy[2 * i] / Q, xy[2 * i + 1] / Q];
export const keyOf = (xy, i) => xy[2 * i] * SPAN + xy[2 * i + 1];

class Heap {
  constructor() {
    this.k = [];
    this.v = [];
  }
  push(k, v) {
    const K = this.k,
      V = this.v;
    let i = K.length;
    K.push(k);
    V.push(v);
    while (i) {
      const p = (i - 1) >> 1;
      if (K[p] <= k) break;
      K[i] = K[p];
      V[i] = V[p];
      i = p;
    }
    K[i] = k;
    V[i] = v;
  }
  pop() {
    const K = this.k,
      V = this.v,
      top = V[0],
      k = K.pop(),
      v = V.pop(),
      n = K.length;
    if (n) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && K[c + 1] < K[c]) c++;
        if (K[c] >= k) break;
        K[i] = K[c];
        V[i] = V[c];
        i = c;
      }
      K[i] = k;
      V[i] = v;
    }
    return top;
  }
  get size() {
    return this.k.length;
  }
}

const spot = (key) => {
  const x = Math.floor(key / SPAN + 0.5);
  return [x / Q, (key - x * SPAN) / Q];
};
const weight = (e) => e.d * FACTOR[e.cls] + (e.cls === 5 ? 15 : 0); // a ferry also costs the wait for it
// The road each point was reached by, from start to goal, or null when they don't join up.
function explore(g, from, to) {
  const goal = spot(to),
    cost = new Map([[from, 0]]),
    via = new Map(),
    done = new Set(),
    heap = new Heap();
  heap.push(0, from);
  while (heap.size) {
    const at = heap.pop();
    if (at === to) return via;
    if (done.has(at)) continue;
    done.add(at);
    for (const id of g.adj.get(at) || []) {
      const e = g.edges[id],
        next = e.a === at ? e.b : e.a,
        c = cost.get(at) + weight(e);
      if (cost.has(next) && c >= cost.get(next)) continue;
      cost.set(next, c);
      via.set(next, id);
      heap.push(c + km(spot(next), goal), next);
    }
  }
  return null;
}
// Returns the points from start to goal, or null.
export function search(g, from, to) {
  const via = explore(g, from, to);
  if (!via) return null;
  const legs = [];
  for (let at = to; at !== from; ) {
    const e = g.edges[via.get(at)],
      fwd = e.b === at;
    legs.push([e, fwd]);
    at = fwd ? e.a : e.b;
  }
  const out = [spot(from)];
  for (const [e, fwd] of legs.reverse()) for (let i = 1; i < e.n; i++) out.push(pt(e.xy, fwd ? i : e.n - 1 - i));
  return out;
}
