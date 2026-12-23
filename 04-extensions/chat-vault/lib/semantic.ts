// Meaning search (feature 10, Pro, opt-in): finds "that chat about speeding up my database" when the words differ.
// Each message becomes a 384-number vector with all-MiniLM-L6-v2 (Apache-2.0, sentence-transformers) running on this
// computer; a search blends word matches (BM25) and meaning matches by reciprocal rank fusion (Cormack et al., 2009).
import type { Chat } from "./model";

export const MODEL = "Xenova/all-MiniLM-L6-v2";
export const MODEL_FILES = ["config.json", "tokenizer.json", "tokenizer_config.json", "onnx/model_quantized.onnx"];
export const modelUrl = (f: string) => `https://huggingface.co/${MODEL}/resolve/main/${f}`;
export const vecId = (chatId: string, key: string) => `${chatId}|${key}`;

/** What one message is embedded as: its chat's title for context, then its own text, cut to a sensible length. */
export const textFor = (c: Chat, i: number) => `${c.title}. ${(c.messages[i]?.text ?? "").replace(/```[\s\S]*?```/g, " [code] ").replace(/\s+/g, " ").slice(0, 1200)}`;

/** Messages that still need a vector (new or never done). Locked chats are skipped. */
export function todo(chats: Chat[], have: Set<string>): { id: string; chatId: string; i: number; text: string }[] {
  const out = [];
  for (const c of chats) {
    if (c.sealed) continue;
    for (let i = 0; i < c.messages.length; i++) {
      const id = vecId(c.id, c.messages[i]!.key);
      if (!have.has(id) && c.messages[i]!.text.trim()) out.push({ id, chatId: c.id, i, text: textFor(c, i) });
    }
  }
  return out;
}
export function dot(a: Float32Array, b: Float32Array): number { let s = 0; for (let i = 0; i < a.length; i++) s += a[i]! * b[i]!; return s; }
/** Top `n` by cosine (vectors are normalised, so a dot product). */
export function nearest(q: Float32Array, vecs: { id: string; v: Float32Array }[], n = 100, min = 0.25): { id: string; s: number }[] {
  return vecs.map((x) => ({ id: x.id, s: dot(q, x.v) })).filter((x) => x.s >= min).sort((a, b) => b.s - a.s).slice(0, n);
}
/** Reciprocal rank fusion of ranked id lists (k = 60, as in the original paper). */
export function rrf(lists: string[][], k = 60): { id: string; score: number }[] {
  const m = new Map<string, number>();
  for (const l of lists) l.forEach((id, r) => { m.set(id, (m.get(id) ?? 0) + 1 / (k + r + 1)); });
  return [...m].map(([id, score]) => ({ id, score })).sort((a, b) => b.score - a.score);
}
export type Embedder = (texts: string[]) => Promise<Float32Array[]>;
/** Embeds in batches, saving as it goes so it can stop and resume; reports progress. */
export async function embedAll(items: { id: string; chatId: string; text: string }[], embed: Embedder, save: (rows: { id: string; chatId: string; v: Float32Array }[]) => Promise<void>, opts: { batch?: number; stop?: () => boolean; progress?: (done: number) => void } = {}) {
  const b = opts.batch ?? 16;
  let done = 0;
  for (let i = 0; i < items.length; i += b) {
    if (opts.stop?.()) break;
    const part = items.slice(i, i + b);
    const vs = await embed(part.map((x) => x.text));
    await save(part.map((x, j) => ({ id: x.id, chatId: x.chatId, v: vs[j]! })));
    done += part.length;
    opts.progress?.(done);
  }
  return done;
}
