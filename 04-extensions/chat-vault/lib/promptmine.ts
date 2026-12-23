// Prompt mining (feature 6): the questions a person asks again and again across their saved chats, offered as prompts.
// Questions are grouped by word overlap (Jaccard on word sets); where the copies differ in one short stretch, that
// stretch becomes a {{blank}}. On this computer only.
import type { Chat } from "./model";

export interface Mined { text: string; uses: number; chats: string[]; examples: string[] }
const norm = (s: string) => s.toLowerCase().replace(/\s+/g, " ").trim();
const toks = (s: string) => s.split(/\s+/).filter(Boolean);
const wordset = (s: string) => new Set(norm(s).split(/[^\p{L}\p{N}]+/u).filter((w) => w.length > 1));
export function jaccard(a: Set<string>, b: Set<string>): number {
  let n = 0;
  for (const x of a) if (b.has(x)) n++;
  return n / (a.size + b.size - n || 1);
}

/** Turns copies that share a start and an end into one template with a blank in the middle. */
export function templateOf(copies: string[]): string {
  const ts = copies.map(toks);
  const shortest = Math.min(...ts.map((t) => t.length));
  let pre = 0;
  while (pre < shortest && ts.every((t) => t[pre]?.toLowerCase() === ts[0]![pre]?.toLowerCase())) pre++;
  let suf = 0;
  while (suf < shortest - pre && ts.every((t) => t[t.length - 1 - suf]?.toLowerCase() === ts[0]![ts[0]!.length - 1 - suf]?.toLowerCase())) suf++;
  const first = ts[0]!;
  if (ts.every((t) => t.length === pre)) return first.join(" ");
  const varies = ts.some((t) => t.length - pre - suf > 0) && pre + suf >= 3;
  if (!varies) return copies.reduce((a, b) => (b.length < a.length ? b : a));
  return [...first.slice(0, pre), "{{topic}}", ...first.slice(first.length - suf)].join(" ").replace(/\s+([,.?!:;])/g, "$1");
}

/** Repeated questions (at least `min` times, in at least 2 chats), most used first. Prompts already saved are skipped. */
export function minePrompts(chats: Chat[], saved: string[] = [], min = 3, threshold = 0.6): Mined[] {
  const qs = chats.flatMap((c) => c.messages.filter((m) => m.role === "user" && m.text.length >= 12 && m.text.length <= 1500).map((m) => ({ c: c.id, t: m.text.trim(), w: wordset(m.text) })));
  const groups: { items: typeof qs; w: Set<string> }[] = [];
  for (const q of qs) {
    const g = groups.find((x) => jaccard(x.w, q.w) >= threshold);
    if (g) g.items.push(q); else groups.push({ items: [q], w: q.w });
  }
  const have = saved.map(wordset);
  return groups
    .filter((g) => g.items.length >= min && new Set(g.items.map((i) => i.c)).size >= 2)
    .map((g) => ({ text: templateOf(g.items.map((i) => i.t)), uses: g.items.length, chats: [...new Set(g.items.map((i) => i.c))], examples: [...new Set(g.items.map((i) => i.t))].slice(0, 3) }))
    .filter((m) => !have.some((s) => jaccard(s, wordset(m.text)) >= threshold))
    .sort((a, b) => b.uses - a.uses)
    .slice(0, 12);
}
