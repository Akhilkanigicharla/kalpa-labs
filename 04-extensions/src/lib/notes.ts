// v2.3 (13–17 Dec 2026): a note and tags on any saved session, so a list of sessions reads like a filing cabinet
// ("Q4 launch research · #work #launch"). Rivals with it: Tab Session Manager and TabXpert (tags), tabExtend and Tag my Tab
// (notes) (research/v2-wide-search-2026-12-12.md §7). Everything stays on this computer and travels in backups.
import type { Session } from "./model";

export const NOTE_MAX = 500;
export const TAG_MAX = 8;
export const TAG_LEN = 30;

/** A note as typed, trimmed, control characters out (line breaks kept), at most 500 characters. Empty = no note. */
export function cleanNote(v: unknown): string {
  if (typeof v !== "string") return "";
  // biome-ignore lint/suspicious/noControlCharactersInRegex: removing control characters is the point
  return v.replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000B-\u001F\u007F\u2028\u2029]/g, " ").replace(/\n{3,}/g, "\n\n").trim().slice(0, NOTE_MAX);
}

/** Tags from "work, #Launch , work" or a list: a leading # dropped, spaces squeezed, no commas inside, each at most
 *  30 characters, duplicates (any case) once, at most 8. The first spelling of a tag is kept. */
export function cleanTags(v: unknown): string[] {
  const parts = Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : typeof v === "string" ? v.split(/[,\n]/) : [];
  const out: string[] = []; const seen = new Set<string>();
  for (const p of parts) {
    // biome-ignore lint/suspicious/noControlCharactersInRegex: removing control characters is the point
    const t = p.replace(/[\u0000-\u001F\u007F\u2028\u2029]/g, " ").replace(/^[\s#]+/, "").replace(/\s+/g, " ").trim().slice(0, TAG_LEN).trim();
    if (!t || seen.has(t.toLowerCase())) continue;
    seen.add(t.toLowerCase()); out.push(t);
    if (out.length >= TAG_MAX) break;
  }
  return out;
}

/** The session with this note and these tags; empty ones are removed, not stored as "" or []. */
export function withNote(s: Session, note: unknown, tags: unknown): Session {
  const next: Session = { ...s }; const n = cleanNote(note); const t = cleanTags(tags);
  if (n) next.note = n; else delete next.note;
  if (t.length) next.tags = t; else delete next.tags;
  return next;
}

/** Search box on the settings page: every word must match the name, the note or a tag; "#work" matches only a tag. */
export function sessionMatches(s: { name: string; note?: string; tags?: string[] }, q: string): boolean {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean); if (!words.length) return true;
  const tags = (s.tags ?? []).map((t) => t.toLowerCase()); const text = `${s.name}\n${s.note ?? ""}\n${tags.join("\n")}`.toLowerCase();
  return words.every((w) => (w.startsWith("#") && w.length > 1 ? tags.some((t) => t.startsWith(w.slice(1))) : text.includes(w)));
}

/** Every tag in use, most used first, then A to Z, for the chips above the list. */
export function allTags(rows: { tags?: string[] }[]): { tag: string; count: number }[] {
  const m = new Map<string, { tag: string; count: number }>();
  for (const r of rows) for (const t of r.tags ?? []) { const k = t.toLowerCase(); const e = m.get(k); if (e) e.count++; else m.set(k, { tag: t, count: 1 }); }
  return [...m.values()].sort((a, b) => b.count - a.count || a.tag.localeCompare(b.tag));
}
