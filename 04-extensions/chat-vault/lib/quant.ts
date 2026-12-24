// Vectors kept small: each 384-number vector is stored as 384 signed bytes plus one scale (symmetric int8 quantisation),
// 4x smaller than float32. For normalised sentence vectors the ranking barely moves (int8 keeps cosine within ~0.01;
// the quantisation round-trip test checks this), and a scan over 100,000 passages stays a few tens of milliseconds.
export const DIM = 384;

export interface QVec { q: Int8Array; s: number }

export function quantize(v: Float32Array): QVec {
  let max = 0;
  for (let i = 0; i < v.length; i++) { const a = Math.abs(v[i]!); if (a > max) max = a; }
  const s = max > 0 ? max / 127 : 1;
  const q = new Int8Array(v.length);
  for (let i = 0; i < v.length; i++) q[i] = Math.max(-127, Math.min(127, Math.round(v[i]! / s)));
  return { q, s };
}
export function dequantize({ q, s }: QVec): Float32Array {
  const v = new Float32Array(q.length);
  for (let i = 0; i < q.length; i++) v[i] = q[i]! * s;
  return v;
}

/** Every learned passage in one block of memory, so a search is one tight loop. */
export interface Matrix { ids: string[]; data: Int8Array; scales: Float32Array; dim: number }
export function toMatrix(rows: { id: string; q: Int8Array; s: number }[], dim = DIM): Matrix {
  const data = new Int8Array(rows.length * dim), scales = new Float32Array(rows.length);
  rows.forEach((r, n) => { data.set(r.q.subarray(0, dim), n * dim); scales[n] = r.s; });
  return { ids: rows.map((r) => r.id), data, scales, dim };
}

/** The `k` passages closest to the (normalised) query, by cosine, best first. Brute force: exact, and fast enough for a
 *  personal archive (no approximate index to build, keep in step or get wrong). */
export function topK(m: Matrix, query: Float32Array, k = 100, min = 0): { id: string; s: number }[] {
  const n = m.ids.length, d = m.dim, best: { n: number; s: number }[] = [];
  let floor = min;
  for (let r = 0; r < n; r++) {
    let acc = 0;
    const o = r * d;
    for (let j = 0; j < d; j++) acc += m.data[o + j]! * query[j]!;
    const s = acc * m.scales[r]!;
    if (s < floor) continue;
    best.push({ n: r, s });
    if (best.length > k * 2) { best.sort((a, b) => b.s - a.s); best.length = k; floor = Math.max(min, best[k - 1]!.s); }
  }
  best.sort((a, b) => b.s - a.s);
  return best.slice(0, k).map((x) => ({ id: m.ids[x.n]!, s: x.s }));
}
