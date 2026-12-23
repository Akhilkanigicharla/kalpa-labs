// Auto-organise (feature 4): group chats that have no folder by topic, on this computer, and suggest a folder for each
// group (an existing folder when one clearly fits). Method: TF-IDF vectors (title words count 3x, tags 4x), cosine
// similarity, average-link agglomerative clustering with a threshold; names from the group's most distinctive words.
import type { Chat, Folder } from "./model";
import { isFiller } from "./stopwords";
import { words } from "./tags";

/** A group is shown only with at least this many chats and one word that sets it apart (see `distinctive`). */
export const MIN_GROUP = 3;

export type Vec = Map<string, number>;
export interface Group { name: string; folderId: string | null; chatIds: string[]; terms: string[] }

export function vectors(chats: Chat[]): { vecs: Vec[]; idf: Map<string, number> } {
  const tfs = chats.map((c) => {
    const tf: Vec = new Map();
    const add = (w: string, n: number) => tf.set(w, (tf.get(w) ?? 0) + n);
    for (const w of words(c.title)) add(w, 3);
    for (const t of c.tags) add(t.toLowerCase(), 4);
    for (const m of c.messages) for (const w of words(m.text)) add(w, 1);
    return tf;
  });
  const df = new Map<string, number>();
  for (const tf of tfs) for (const w of tf.keys()) df.set(w, (df.get(w) ?? 0) + 1);
  const N = chats.length;
  const idf = new Map([...df].map(([w, d]) => [w, Math.log((N + 1) / (d + 0.5))]));
  const vecs = tfs.map((tf) => {
    const v: Vec = new Map();
    for (const [w, n] of tf) { const i = idf.get(w)!; if (i > 0.05 && (df.get(w)! < N || N < 3)) v.set(w, (1 + Math.log(n)) * i); }
    return normalise(v);
  });
  return { vecs, idf };
}
export function normalise(v: Vec): Vec {
  const n = Math.sqrt([...v.values()].reduce((s, x) => s + x * x, 0)) || 1;
  return new Map([...v].map(([k, x]) => [k, x / n]));
}
export function cosine(a: Vec, b: Vec): number {
  const [s, l] = a.size < b.size ? [a, b] : [b, a];
  let d = 0;
  for (const [k, x] of s) { const y = l.get(k); if (y) d += x * y; }
  return d;
}
function centroid(vs: Vec[]): Vec {
  const c: Vec = new Map();
  for (const v of vs) for (const [k, x] of v) c.set(k, (c.get(k) ?? 0) + x / vs.length);
  return normalise(c);
}
const title = (s: string) => s.replace(/(^|[\s-])\p{L}/gu, (m) => m.toUpperCase());

/** Proposed groups, biggest first. Only chats without a folder unless `all` is set. Chats in locked folders never move. */
/** Words that most of the group's chats use and that are much rarer outside it, best first; never filler words. */
export function distinctive(idx: number[], vecs: Vec[], centroidTerms: string[]): string[] {
  const inGroup = new Set(idx);
  const others = vecs.length - idx.length;
  return centroidTerms.filter((t) => {
    if (isFiller(t)) return false;
    let g = 0, o = 0;
    vecs.forEach((v, i) => { if (v.has(t)) { if (inGroup.has(i)) g++; else o++; } });
    const share = g / idx.length;
    return share >= 0.5 && g >= 2 && (others === 0 || o / others <= share / 2);
  });
}

export function proposeGroups(chats: Chat[], folders: Folder[], opts: { all?: boolean; threshold?: number; max?: number; min?: number } = {}): Group[] {
  const locked = new Set(folders.filter((f) => f.lock).map((f) => f.id));
  const pool = chats.filter((c) => !c.sealed && !(c.folderId && locked.has(c.folderId)) && (opts.all || !c.folderId));
  const min = opts.min ?? MIN_GROUP;
  if (pool.length < min) return [];
  const { vecs } = vectors(pool);
  const th = opts.threshold ?? 0.07;
  const clusters = pool.map((_, i) => [i]);
  const sim = (a: number[], b: number[]) => { let s = 0; for (const i of a) for (const j of b) s += cosine(vecs[i]!, vecs[j]!); return s / (a.length * b.length); };
  for (;;) {   // average-link merging until nothing is similar enough (fine for a few thousand chats)
    let best = th, bi = -1, bj = -1;
    for (let i = 0; i < clusters.length; i++) for (let j = i + 1; j < clusters.length; j++) {
      const s = sim(clusters[i]!, clusters[j]!);
      if (s > best) { best = s; bi = i; bj = j; }
    }
    if (bi < 0) break;
    clusters[bi] = [...clusters[bi]!, ...clusters[bj]!];
    clusters.splice(bj, 1);
  }
  // existing folders as targets: their chats' centroid
  const all = vectors(chats);
  const byId = new Map(chats.map((c, i) => [c.id, i]));
  const fCent = folders.filter((f) => !f.lock).map((f) => ({ f, v: centroid(chats.filter((c) => c.folderId === f.id).map((c) => all.vecs[byId.get(c.id)!]!)) })).filter((x) => x.v.size);
  const groups: Group[] = clusters.filter((c) => c.length >= min).flatMap((idx) => {
    const cv = centroid(idx.map((i) => vecs[i]!));
    const terms = distinctive(idx, vecs, [...cv].sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k]) => k)).slice(0, 3);
    if (!terms.length) return [];   // nothing sets this group apart: it would be a junk folder
    const gAll = centroid(idx.map((i) => all.vecs[byId.get(pool[i]!.id)!]!));
    const fit = fCent.map((x) => ({ f: x.f, s: cosine(gAll, x.v) })).sort((a, b) => b.s - a.s)[0];
    const useFolder = fit && fit.s >= 0.15 ? fit.f : null;
    return [{ name: useFolder?.name ?? title(terms.slice(0, 2).join(" ")), folderId: useFolder?.id ?? null, chatIds: idx.map((i) => pool[i]!.id), terms }];
  });
  return groups.sort((a, b) => b.chatIds.length - a.chatIds.length).slice(0, opts.max ?? 30);
}
