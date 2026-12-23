// Cuts each message into overlapping passages for meaning search. A passage of about 500 characters holds one idea, so a
// long answer about three things can be found by any of them; ~75 characters of overlap keep a sentence that falls on a
// cut findable from both sides. Cuts fall on a sentence or word end where one is near, never inside a word.
import type { Chat } from "./model";

export const CHUNK = 500;
export const OVERLAP = 75;

/** Plain text for embedding: code fences, markdown marks and runs of spaces removed; code itself is kept as words. */
export const plain = (s: string) => s.replace(/```[^\n]*\n?/g, " ").replace(/(\*\*|__|`)/g, "").replace(/^\s{0,3}(#{1,6}\s+|[-*+]\s+|>\s?)/gm, "")
  .replace(/\s+/g, " ").trim();

/** Splits text into passages of at most `size` characters, each starting `overlap` characters before the last ended. */
export function chunkText(text: string, size = CHUNK, overlap = OVERLAP): string[] {
  const t = plain(text);
  if (!t) return [];
  if (t.length <= size) return [t];
  const out: string[] = [];
  let start = 0;
  while (start < t.length) {
    let end = Math.min(t.length, start + size);
    if (end < t.length) {
      // prefer a sentence end in the last third of the window, then a space
      const win = t.slice(start, end);
      const sentence = Math.max(win.lastIndexOf(". "), win.lastIndexOf("? "), win.lastIndexOf("! "), win.lastIndexOf("। "));
      const space = win.lastIndexOf(" ");
      if (sentence > size * 0.6) end = start + sentence + 1;
      else if (space > size * 0.6) end = start + space;
    }
    out.push(t.slice(start, end).trim());
    if (end >= t.length) break;
    let next = end - overlap;
    const sp = t.indexOf(" ", next);   // start the overlap on a word
    if (sp >= 0 && sp < end) next = sp + 1;
    start = Math.max(next, start + 1);
  }
  return out.filter(Boolean);
}

export interface Chunk { id: string; chatId: string; i: number; k: number; key: string; text: string }
export const chunkId = (chatId: string, i: number, k: number) => `${chatId}|${i}|${k}`;
export function parseChunkId(id: string): { chatId: string; i: number; k: number } {
  const b = id.lastIndexOf("|"), a = id.lastIndexOf("|", b - 1);
  return { chatId: id.slice(0, a), i: Number(id.slice(a + 1, b)), k: Number(id.slice(b + 1)) };
}

/** The passages of one message, each with the chat's title in front so a short reply ("12 to 16 hours") keeps its topic. */
export function messageChunks(c: Chat, i: number): Chunk[] {
  const m = c.messages[i];
  if (!m) return [];
  return chunkText(m.text).map((text, k) => ({ id: chunkId(c.id, i, k), chatId: c.id, i, k, key: m.key, text: `${c.title}\n${text}` }));
}

/** What a chat looked like when its passages were made: one key per message (a hash of role + text). */
export interface Learned { chatId: string; keys: string[]; model: string }

/** Which messages need new passages and which old passages to drop, comparing each chat with what was learned. Locked
 *  chats are skipped (their text is sealed) and anything learned from them is dropped. */
export function plan(chats: Chat[], learned: Map<string, Learned>, model: string): { add: Chunk[]; drop: { chatId: string; i: number }[]; gone: string[]; state: Learned[] } {
  const add: Chunk[] = [], drop: { chatId: string; i: number }[] = [], state: Learned[] = [];
  const live = new Set<string>();
  for (const c of chats) {
    if (c.sealed) continue;
    live.add(c.id);
    const old = learned.get(c.id);
    const same = old?.model === model ? old.keys : [];
    const keys = c.messages.map((m) => m.key);
    if (same.length === keys.length && same.every((k, j) => k === keys[j])) continue;
    for (let i = 0; i < Math.max(keys.length, same.length); i++) {
      if (same[i] === keys[i]) continue;
      if (same[i] !== undefined) drop.push({ chatId: c.id, i });
      if (keys[i] !== undefined) add.push(...messageChunks(c, i));
    }
    state.push({ chatId: c.id, keys, model });
  }
  const gone = [...learned.keys()].filter((id) => !live.has(id));
  return { add, drop, gone, state };
}
