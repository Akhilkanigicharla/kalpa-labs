// Smart tags: topic words suggested from each chat, worked out on this computer.
// Method: TF-IDF over the person's own vault (each chat's words weighed against how common they are across all chats),
// the classic idea behind keyword extraction (and the class-based TF-IDF step of BERTopic, arXiv 2203.05794). No model,
// no download, nothing leaves the browser. Code inside chats is skipped so tags describe the topic, not variable names.
import type { Chat } from "./model";
import { STOP_WORDS } from "./stopwords";

const STOP = STOP_WORDS;

export function words(text: string): string[] {
  return text.replace(/```[\s\S]*?```/g, " ").replace(/`[^`]*`/g, " ").replace(/https?:\/\/\S+/g, " ").toLowerCase()
    .split(/[^\p{L}\p{N}+#-]+/u).map((w) => w.replace(/^[-#]+|[-]+$/g, ""))
    .filter((w) => w.length >= 3 && w.length <= 30 && !STOP.has(w.replace(/['’]/g, "")) && !/^\d+$/.test(w));
}

/** Up to `n` suggested tags for each chat, best first. */
export function suggestTags(chats: Chat[], n = 4): Map<string, string[]> {
  const docs = chats.map((c) => {
    const tf = new Map<string, number>();
    const titleWords = new Set(words(c.title));
    for (const w of [...words(c.title), ...words(c.title), ...c.messages.flatMap((m) => words(m.text))]) tf.set(w, (tf.get(w) ?? 0) + 1);
    return { c, tf, titleWords };
  });
  const df = new Map<string, number>();
  for (const d of docs) for (const w of d.tf.keys()) df.set(w, (df.get(w) ?? 0) + 1);
  const N = docs.length;
  const out = new Map<string, string[]>();
  for (const d of docs) {
    const total = [...d.tf.values()].reduce((a, b) => a + b, 0) || 1;
    const scored = [...d.tf].filter(([w, f]) => f >= 2 || d.titleWords.has(w))
      .map(([w, f]) => [w, (f / total) * Math.log(1 + N / (df.get(w) ?? 1)) * (d.titleWords.has(w) ? 1.5 : 1)] as const)
      .sort((a, b) => b[1] - a[1]);
    out.set(d.c.id, scored.slice(0, n).map(([w]) => w).filter((w) => !d.c.tags.includes(w)));
  }
  return out;
}
