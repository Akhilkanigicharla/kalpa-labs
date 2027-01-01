// The skill's map trimmed for the web: places with 50,000+ people or capitals, a bounding box on each lake.
export function webWorld(src) {
  const box = (rings, q) => {
    let w = 1e9, s = 1e9, e = -1e9, n = -1e9;
    for (const r of rings) for (let i = 0; i < r.length; i += 2) { w = Math.min(w, r[i]); e = Math.max(e, r[i]); s = Math.min(s, r[i + 1]); n = Math.max(n, r[i + 1]); }
    return [w / q, s / q, e / q, n / q].map((v) => Math.round(v * 100) / 100);
  };
  // Rings are stored as deltas (first point, then the step to each next point): 276 KB gzipped instead of 474 KB.
  const delta = (rings) => rings.map((r) => r.map((v, i) => (i < 2 ? v : v - r[i - 2])));
  const region = ({ iso, name, alt, lx, ly, bbox, rings }) => ({ iso, name, alt, lx, ly, bbox, rings: delta(rings) });
  return {
    source: "Natural Earth (public domain), India point-of-view boundaries; via the Map Story skill",
    q: src.q,
    delta: true,
    countries: src.countries.map(region),
    states: src.states.map(region),
    lakes: src.lakes.map((l) => ({ name: l.name, bbox: box(l.rings, src.q), rings: delta(l.rings) })),
    places: src.places.filter((p) => p.pop >= 50000 || p.cap).map(({ n, c, x, y, pop, cap, a }) => (a ? { n, c, x, y, pop, cap, a } : { n, c, x, y, pop, cap })),
  };
}

