// Hybrid search: keyword matches (BM25, instant) and meaning matches (on-device model, when ready) merged by reciprocal
// rank fusion over the top 100 of each (k = 60; Cormack et al. 2009; the usual way to merge BM25 with dense retrieval,
// e.g. BEIR arXiv 2104.08663), then grouped from passages up to chats, with a small boost for recent chats.
// Honest labels: when no message has every word, the results are "closest matches", never presented as exact ones.
import { parseChunkId } from "./chunk";
import type { Chat } from "./model";
import { emptyFilters, type Filters, type Found, type Hit, pairOf, type VaultIndex } from "./search";
import { rrf } from "./semantic";

export type Why = "words" | "meaning" | "both";
export interface ResultHit extends Hit { why: Why; passage?: string }
export interface ResultGroup { chat: Chat; hits: ResultHit[]; score: number; total: number; why: Why }
/** exact: chats with every word (and, merged in, chats that mean the same). closest: no chat has every word. */
export interface Results { groups: ResultGroup[]; mode: "exact" | "closest" | "none"; meaning: boolean }

export const TOP = 100;
const DAY = 864e5;
/** Up to +3% for a chat from today, fading by half every 90 days: about one rank step at the top of the list, so it
 *  breaks near-ties but never buries a better match. */
export const recency = (updatedAt: number, now = Date.now()) => 1 + 0.03 * 0.5 ** (Math.max(0, now - updatedAt) / DAY / 90);
/** Meaning matches this far below the best one are dropped (they are rarely about the same thing). */
export const MEANING_SPREAD = 0.2;

const why = (a: Why | undefined, b: Why): Why => (!a || a === b ? b : "both");

/**
 * Merges keyword results with meaning results (passage ids `chatId|message|passage` with cosine scores, best first).
 * `passages` gives a passage's text, for the result line of a meaning match.
 */
export function fuse(index: VaultIndex, kw: Found, meaning: { id: string; s: number }[] | null, filters: Filters = emptyFilters(), opts: { perChat?: number; now?: number; passage?: (id: string) => string | undefined } = {}): Results {
  const perChat = opts.perChat ?? 3;
  const byKey = new Map<string, ResultHit>();
  const kwKeys: string[] = [];
  for (const h of kw.hits.slice(0, TOP)) {
    const k = `${h.chat.id}#${pairOf(h.chat, h.i)[0]}`;
    if (byKey.has(k)) continue;
    byKey.set(k, { ...h, why: "words" });
    kwKeys.push(k);
  }
  const mKeys: string[] = [];
  const top = meaning?.[0]?.s ?? 0;
  for (const r of (meaning ?? []).slice(0, TOP)) {
    if (r.s < top - MEANING_SPREAD) break;
    const { chatId, i } = parseChunkId(r.id);
    const c = index.chat(chatId);
    if (!c?.messages[i] || !index.passes(c, i, filters)) continue;
    const k = `${chatId}#${pairOf(c, i)[0]}`;
    if (mKeys.includes(k)) continue;   // a message's best passage stands for it
    mKeys.push(k);
    const known = byKey.get(k);
    if (known) { known.why = why(known.why, "meaning"); known.passage ??= opts.passage?.(r.id); continue; }
    byKey.set(k, { ...index.hitAt(c, i, r.s, []), why: "meaning", passage: opts.passage?.(r.id) });
  }
  const fused = rrf([kwKeys, mKeys]);
  const groups = new Map<string, ResultGroup>();
  for (const { id, score } of fused) {
    const h = byKey.get(id)!;
    h.score = score;
    const g = groups.get(h.chat.id);
    if (!g) { groups.set(h.chat.id, { chat: h.chat, hits: [h], score, total: 1, why: h.why }); continue; }
    g.total++;
    g.why = why(g.why, h.why);
    if (g.hits.length < perChat) g.hits.push(h);
  }
  // best place in the chat, a little more for a chat that matches in several places, a little more if recent
  const rank = (g: ResultGroup) => g.score * (1 + Math.log(g.total) / 10) * recency(g.chat.updatedAt, opts.now);
  const out = [...groups.values()].sort((a, b) => rank(b) - rank(a));
  const mode = !out.length ? "none" : kw.exact && kw.hits.length ? "exact" : "closest";
  return { groups: out, mode, meaning: meaning !== null };
}
