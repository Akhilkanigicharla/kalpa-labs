// Related chats (feature 14): other chats on the same topic, by TF-IDF cosine (lib/organise.ts vectors), with the words
// they share as the reason. Vectors are built once per vault load and reused.
import type { Chat } from "./model";
import { cosine, type Vec, vectors } from "./organise";
import { isFiller } from "./stopwords";

export interface Related { chat: Chat; score: number; shared: string[] }
let cache: { list: Chat[]; byId: Map<string, Vec> } | null = null;
function vecsFor(chats: Chat[]) {
  if (cache?.list !== chats) {
    const open = chats.filter((c) => !c.sealed);
    const { vecs } = vectors(open);
    cache = { list: chats, byId: new Map(open.map((c, i) => [c.id, vecs[i]!])) };
  }
  return cache.byId;
}
export function relatedChats(c: Chat, chats: Chat[], n = 5, min = 0.12): Related[] {
  const byId = vecsFor(chats);
  const me = byId.get(c.id);
  if (!me) return [];
  const out: Related[] = [];
  for (const o of chats) {
    if (o.id === c.id) continue;
    const v = byId.get(o.id);
    if (!v) continue;
    const s = cosine(me, v);
    if (s < min) continue;
    // the reason shown is only real topic words; a match that shares nothing but filler is not "related"
    const shared = [...me].filter(([k]) => v.has(k) && !isFiller(k)).sort((a, b) => b[1] * v.get(b[0])! - a[1] * v.get(a[0])!).slice(0, 3).map(([k]) => k);
    if (!shared.length) continue;
    out.push({ chat: o, score: s, shared });
  }
  return out.sort((a, b) => b.score - a.score).slice(0, n);
}
