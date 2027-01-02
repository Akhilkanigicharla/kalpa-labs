// Road and rail routes worked out in the browser from small static tiles, so no routing server, key or daily cap is involved.
// Tiles come from tools/trip/roads_build.py (Overture / OpenStreetMap, ODbL): l/ = 1 degree, every road down to tertiary;
// m/ = 4 degrees, motorways to primary plus ferries; r/ = 4 degrees, railways.
import { km, measure } from "./geo.js";
import { Q, keyOf, pt, search } from "./road-search.js";

export { FACTOR, search } from "./road-search.js";

const NEAR_ROAD = 0.18; // degrees of detailed roads loaded round each stop
export class NoRoute extends Error {
  constructor(why) {
    super(why);
    this.name = "NoRoute";
  }
}

export function decode(bytes) {
  if (String.fromCharCode(...bytes.subarray(0, 4)) !== "KRT1") throw new Error("Not a road tile.");
  let p = 4;
  const vi = () => {
    let r = 0,
      m = 1,
      b;
    do {
      b = bytes[p++];
      r += (b & 127) * m;
      m *= 128;
    } while (b > 127);
    return r;
  };
  const zz = () => {
    const n = vi();
    return n % 2 ? -(n + 1) / 2 : n / 2;
  };
  const edges = [];
  for (let n = vi(); n > 0; n--) {
    const cls = bytes[p++],
      c = vi(),
      xy = new Int32Array(c * 2);
    let x = 0,
      y = 0;
    for (let i = 0; i < c; i++) {
      xy[2 * i] = x += zz();
      xy[2 * i + 1] = y += zz();
    }
    edges.push({ cls, xy });
  }
  return edges;
}

export class Graph {
  constructor() {
    this.adj = new Map();
    this.edges = [];
    this.seen = new Set();
  }
  add(edges) {
    for (const e of edges) {
      const n = e.xy.length / 2,
        a = keyOf(e.xy, 0),
        b = keyOf(e.xy, n - 1),
        id = `${a}|${b}|${n}|${e.xy[2]}`;
      if (this.seen.has(id)) continue; // the main and detailed layers overlap
      this.seen.add(id);
      let d = 0;
      for (let i = 1; i < n; i++) d += km(pt(e.xy, i - 1), pt(e.xy, i));
      this.push({ ...e, a, b, n, d });
    }
  }
  push(e) {
    const i = this.edges.push(e) - 1;
    for (const k of [e.a, e.b]) {
      const l = this.adj.get(k);
      if (l) l.push(i);
      else this.adj.set(k, [i]);
    }
  }
  // Which roads hang together: every junction gets the key of its island.
  islands() {
    const up = new Map(),
      root = (k) => {
        let r = k;
        while (up.get(r) !== r) r = up.get(r);
        while (up.get(k) !== r) {
          const n = up.get(k);
          up.set(k, r);
          k = n;
        }
        return r;
      };
    for (const k of this.adj.keys()) up.set(k, k);
    for (const e of this.edges) {
      const a = root(e.a),
        b = root(e.b);
      if (a !== b) up.set(a, b);
    }
    return root;
  }
  // Nearest drawn point to p on each island. Small roads count as a little further away, so a stop joins the road a driver would use.
  near(p, root) {
    const X = p[0] * Q,
      Y = p[1] * Q,
      c = Math.cos((p[1] * Math.PI) / 180),
      best = new Map();
    this.edges.forEach((e, id) => {
      const k = 1 + e.cls * 0.06,
        isle = root(e.a);
      let bd = best.has(isle) ? best.get(isle).d : Infinity,
        hit = null;
      for (let i = 0; i < e.n; i++) {
        const dx = (e.xy[2 * i] - X) * c,
          dy = e.xy[2 * i + 1] - Y,
          d = (dx * dx + dy * dy) * k;
        if (d < bd) {
          bd = d;
          hit = { id, i, d };
        }
      }
      if (hit) best.set(isle, hit);
    });
    return best;
  }
  // The pair of road points (one by each stop) that a route can join, closest to both stops. A cut-off lane beside a stop is skipped.
  join(a, b) {
    const root = this.islands(),
      A = this.near(a, root),
      B = this.near(b, root),
      away = (h, p) => km(p, pt(this.edges[h.id].xy, h.i));
    let best = null;
    for (const [isle, s] of A) {
      const t = B.get(isle);
      if (!t) continue;
      const c = { s: { ...s, km: away(s, a) }, t: { ...t, km: away(t, b) } };
      if (!best || c.s.km + c.t.km < best.s.km + best.t.km) best = c;
    }
    return best;
  }
  // Makes the snapped vertex a real junction and returns its key.
  open({ id, i }) {
    const e = this.edges[id];
    if (i === 0) return e.a;
    if (i === e.n - 1) return e.b;
    const cut = (from, to) => {
      const g = new Graph();
      g.add([{ cls: e.cls, xy: e.xy.slice(2 * from, 2 * to + 2) }]);
      return g.edges[0];
    };
    this.push(cut(0, i));
    this.push(cut(i, e.n - 1));
    return keyOf(e.xy, i);
  }
}

const cells = (w, s, e, n, size) => {
  const out = [];
  for (let x = Math.floor(w / size); x <= Math.floor(e / size); x++)
    for (let y = Math.floor(s / size); y <= Math.floor(n / size); y++) out.push(`${x}_${y}`);
  return out;
};

// load(path) -> Uint8Array (unzipped) or null when the tile doesn't exist (open sea). Keep one router: it remembers tiles.
export function createRouter(load, { maxTiles = 400 } = {}) {
  const memo = new Map();
  const tile = (path) => {
    if (!memo.has(path))
      memo.set(
        path,
        load(path).then(
          (b) => (b ? decode(b) : []),
          (e) => {
            memo.delete(path);
            throw e;
          },
        ),
      );
    return memo.get(path);
  };
  async function graph(paths) {
    if (paths.length > maxTiles) throw new NoRoute("That is too far for one road leg. Add a stop on the way, or fly.");
    const g = new Graph();
    for (const t of await Promise.all(paths.map(tile))) g.add(t);
    return g;
  }
  function need(a, b, rail, wide) {
    const far = km(a, b),
      pad = (rail ? 0.6 : 0.35) + (far / 111) * 0.16 * wide;
    const box = [Math.min(a[0], b[0]) - pad, Math.min(a[1], b[1]) - pad, Math.max(a[0], b[0]) + pad, Math.max(a[1], b[1]) + pad];
    if (rail) return cells(...box, 4).map((c) => `r/${c}`);
    if (far < 110) return cells(...box, 1).map((c) => `l/${c}`);
    const near = [a, b].flatMap((p) =>
      cells(p[0] - NEAR_ROAD, p[1] - NEAR_ROAD, p[0] + NEAR_ROAD, p[1] + NEAR_ROAD, 1).map((c) => `l/${c}`),
    );
    return [...new Set(near), ...cells(...box, 4).map((c) => `m/${c}`)];
  }
  // mode "road" | "rail". Resolves to a measured line; .gapKm says how far the stops are from the road or track.
  async function route(a, b, mode = "road") {
    const rail = mode === "rail";
    for (const wide of [1, 3]) {
      const g = await graph(need(a, b, rail, wide)),
        hit = g.join(a, b),
        far = rail ? 40 : 60;
      if (!hit || hit.s.km > far || hit.t.km > far) continue;
      const from = g.open(hit.s),
        to = g.open(hit.s.id === hit.t.id ? g.join(a, b).t : hit.t),
        found = search(g, from, to);
      if (found) return Object.assign(measure(tidy([a, ...found, b])), { gapKm: Math.max(hit.s.km, hit.t.km) });
    }
    throw new NoRoute(rail ? "No railway joins these two stops." : "No road joins these two stops.");
  }
  return { route };
}

// Drops repeated points so every step of the line has a length.
export function tidy(points) {
  return points.filter((p, i) => !i || km(points[i - 1], p) > 0.002);
}
