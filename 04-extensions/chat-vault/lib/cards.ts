// Flashcards from saved answers (feature 15): the person's question on the front, the useful part of the answer on the
// back, reviewed with the SM-2 schedule (Wozniak 1990, as used by Anki) and exportable to Anki as CSV.
import { db, uid } from "./db";
import type { Card, Chat } from "./model";

export const FREE_CARDS = 10;
const DAY = 864e5;
const clip = (s: string, n: number) => (s.length > n ? `${s.slice(0, n).replace(/\s+\S*$/, "")}…` : s);

/** The back of a card: the answer's first useful part (headings and filler dropped, code kept whole when short). */
export function backOf(answer: string, max = 600): string {
  const t = answer.replace(/^#+\s.*$/gm, "").replace(/^(sure|certainly|great question|of course|absolutely)[!,.]\s*/gim, "").replace(/\n{3,}/g, "\n\n").trim();
  const code = /```[\s\S]*?```/.exec(t)?.[0];
  if (code && code.length <= max && t.indexOf(code) < max) return clip(t.slice(0, t.indexOf(code) + code.length), max + code.length);
  return clip(t, max);
}
export function makeCard(c: Chat, i: number, now = Date.now()): Card | null {
  const a = c.messages[i];
  if (a?.role !== "assistant") return null;
  const q = [...c.messages.slice(0, i)].reverse().find((m) => m.role === "user");
  const front = clip((q?.text ?? c.title).replace(/\s+/g, " ").trim(), 300);
  const back = backOf(a.text);
  if (!front || !back) return null;
  return { id: uid(), chatId: c.id, msgKey: a.key, front, back, createdAt: now, due: now, interval: 0, ease: 2.5, reps: 0 };
}

/** SM-2. grade: 1 again, 2 hard, 3 good, 4 easy. */
export function review(card: Card, grade: 1 | 2 | 3 | 4, now = Date.now()): Card {
  const q = { 1: 1, 2: 3, 3: 4, 4: 5 }[grade];
  let { ease, interval, reps } = card;
  if (q < 3) { reps = 0; interval = 0; }
  else { reps += 1; interval = reps === 1 ? 1 : reps === 2 ? 6 : Math.round(interval * ease); if (grade === 4) interval = Math.ceil(interval * 1.3); if (grade === 2) interval = Math.max(1, Math.round(interval * 0.6)); }
  ease = Math.max(1.3, ease + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)));
  const due = interval === 0 ? now + 10 * 60_000 : now + interval * DAY;
  return { ...card, ease: Math.round(ease * 100) / 100, interval, reps, due };
}

const cell = (s: string) => `"${s.replace(/"/g, '""')}"`;
/** Anki import format: one card per line, front;back, quoted, UTF-8 with BOM. Line breaks become <br>. */
export const toAnkiCsv = (cards: Card[]) => `\uFEFF${cards.map((k) => `${cell(k.front.replace(/\n/g, "<br>"))};${cell(k.back.replace(/\n/g, "<br>"))}`).join("\n")}\n`;
export const toCsv = (cards: Card[]) => `\uFEFFfront,back\n${cards.map((k) => `${cell(k.front)},${cell(k.back)}`).join("\n")}\n`;

export const allCards = async () => (await db()).getAll("cards");
export const putCard = async (k: Card) => { await (await db()).put("cards", k); };
export const removeCard = async (id: string) => (await db()).delete("cards", id);
export const dueCards = (cards: Card[], now = Date.now()) => cards.filter((k) => k.due <= now).sort((a, b) => a.due - b.due);
