// Prompt kit (feature 6): prompts with blanks the person fills in before using them.
//   {{name}}              a blank
//   {{name: default}}     a blank that starts filled in
//   {{name|option a|b}}   a blank with choices
// \{{ is a literal "{{" (text pasted from code or a chat keeps its braces).
// Everything here is plain text work on this computer; storage is the vault's own `prompts` store.
import { db, uid } from "./db";
import type { Prompt } from "./model";

export interface Blank { name: string; default?: string; options?: string[] }
/** A saved prompt with the kit's extra fields (older prompts simply have none of them). */
export interface KitPrompt extends Prompt { category?: string; tags?: string[]; uses?: number }

// One blank: optional backslash (escape), name, then either ": default" or "|a|b".
const BLANK = /(\\?)\{\{\s*([^{}|:\n]{1,40}?)\s*(?::\s*([^{}\n]*?)\s*|((?:\|[^{}|\n]*)+))?\}\}/g;
const key = (name: string) => name.trim().toLowerCase().replace(/\s+/g, " ");

/** The blanks in a prompt, in order of first appearance, one per name (case does not matter). */
export function parseBlanks(text: string): Blank[] {
  const out = new Map<string, Blank>();
  for (const m of text.matchAll(BLANK)) {
    if (m[1]) continue;   // escaped
    const name = (m[2] ?? "").trim().replace(/\s+/g, " ");
    if (!name) continue;
    const k = key(name);
    const b = out.get(k) ?? { name };
    if (m[3] !== undefined && b.default === undefined && m[3].trim()) b.default = m[3].trim();
    if (m[4] !== undefined && !b.options) {
      const opts = [...new Set(m[4].split("|").map((o) => o.trim()).filter(Boolean))].slice(0, 20);
      if (opts.length) b.options = opts;
    }
    out.set(k, b);
  }
  return [...out.values()];
}

export type Values = Record<string, string>;
const valueFor = (b: Blank, values: Values): string => {
  const v = values[b.name] ?? Object.entries(values).find(([n]) => key(n) === key(b.name))?.[1];
  if (v !== undefined && v.trim() !== "") return v;
  return b.default ?? b.options?.[0] ?? "";
};

/** Names of blanks still empty (no value, no default, no choices). */
export function missing(text: string, values: Values): string[] {
  return parseBlanks(text).filter((b) => !valueFor(b, values).trim()).map((b) => b.name);
}
export function validate(text: string, values: Values): { ok: boolean; missing: string[] } {
  const m = missing(text, values);
  return { ok: m.length === 0, missing: m };
}

/** The finished prompt: every blank replaced, escaped braces turned back into plain "{{". */
export function fill(text: string, values: Values): string {
  const blanks = new Map(parseBlanks(text).map((b) => [key(b.name), b]));
  return text.replace(BLANK, (all, esc: string, name: string) => {
    if (esc) return all.slice(1);
    const b = blanks.get(key(name));
    return b ? valueFor(b, values) : all;
  });
}

/** Pieces for the live preview: plain text, or a blank with what will go there. */
export type Piece = { text: string } | { blank: string; value: string; filled: boolean };
export function preview(text: string, values: Values): Piece[] {
  const blanks = new Map(parseBlanks(text).map((b) => [key(b.name), b]));
  const out: Piece[] = [];
  let last = 0;
  for (const m of text.matchAll(BLANK)) {
    const at = m.index ?? 0;
    if (at > last) out.push({ text: text.slice(last, at) });
    if (m[1]) out.push({ text: m[0].slice(1) });
    else {
      const b = blanks.get(key(m[2] ?? ""));
      const v = b ? valueFor(b, values) : "";
      out.push({ blank: (m[2] ?? "").trim(), value: v, filled: !!v.trim() });
    }
    last = at + m[0].length;
  }
  if (last < text.length) out.push({ text: text.slice(last) });
  // join neighbouring plain text
  return out.reduce<Piece[]>((acc, p) => {
    const prev = acc.at(-1);
    if (prev && "text" in prev && "text" in p) prev.text += p.text; else acc.push({ ...p });
    return acc;
  }, []);
}

/** Makes any "{{" in ordinary text literal, so it is never read as a blank. */
export const escapeBlanks = (text: string) => text.replace(/\\?\{\{/g, (m) => (m.startsWith("\\") ? m : `\\${m}`));

// ---------- storage (the vault's `prompts` store; extra fields ride along and are kept by backups)
export const tidyTags = (tags: unknown): string[] => (Array.isArray(tags) ? tags : [])
  .map((t) => String(t).trim().toLowerCase().replace(/\s+/g, "-").slice(0, 30)).filter(Boolean).filter((t, i, a) => a.indexOf(t) === i).slice(0, 10);

export function tidyPrompt(p: Partial<KitPrompt> & { text: string }, now = Date.now()): KitPrompt {
  const text = String(p.text).slice(0, 20000);
  const v: KitPrompt = {
    id: p.id && /^[\w.-]{1,64}$/.test(p.id) ? p.id : uid(),
    title: String(p.title || (text.split("\n")[0] ?? "")).replace(/\s+/g, " ").trim().slice(0, 80) || "Untitled prompt",
    text,
    createdAt: Number.isFinite(p.createdAt) ? Number(p.createdAt) : now,
  };
  if (Number.isFinite(p.usedAt)) v.usedAt = Number(p.usedAt);
  const cat = String(p.category ?? "").replace(/\s+/g, " ").trim().slice(0, 40);
  if (cat) v.category = cat;
  const tags = tidyTags(p.tags);
  if (tags.length) v.tags = tags;
  if (Number.isFinite(p.uses) && Number(p.uses) > 0) v.uses = Math.floor(Number(p.uses));
  return v;
}

export async function listPrompts(): Promise<KitPrompt[]> { return sortPrompts(await (await db()).getAll("prompts") as KitPrompt[], "recent"); }
export async function putPrompt(p: Partial<KitPrompt> & { text: string }): Promise<KitPrompt> {
  const v = tidyPrompt(p);
  await (await db()).put("prompts", v);
  return v;
}
export async function deletePrompt(id: string) { await (await db()).delete("prompts", id); }
/** Called when a prompt is copied or put into an AI site: it moves to the top of "recently used". */
export async function markUsed(p: KitPrompt, now = Date.now()) { return putPrompt({ ...p, usedAt: now, uses: (p.uses ?? 0) + 1 }); }

export type Sort = "recent" | "most" | "az" | "new";
export function sortPrompts(list: KitPrompt[], by: Sort): KitPrompt[] {
  const l = [...list];
  if (by === "recent") l.sort((a, b) => (b.usedAt ?? b.createdAt) - (a.usedAt ?? a.createdAt));
  else if (by === "most") l.sort((a, b) => (b.uses ?? 0) - (a.uses ?? 0) || (b.usedAt ?? b.createdAt) - (a.usedAt ?? a.createdAt));
  else if (by === "az") l.sort((a, b) => a.title.localeCompare(b.title));
  else l.sort((a, b) => b.createdAt - a.createdAt);
  return l;
}
/** Every word must appear in the title, text, category or tags. */
export function searchPrompts(list: KitPrompt[], q: string, category = ""): KitPrompt[] {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  return list.filter((p) => (!category || p.category === category) && words.every((w) =>
    `${p.title}\n${p.text}\n${p.category ?? ""}\n${(p.tags ?? []).join(" ")}`.toLowerCase().includes(w)));
}
export const categories = (list: KitPrompt[]) => [...new Set(list.map((p) => p.category).filter((c): c is string => !!c))].sort((a, b) => a.localeCompare(b));

// ---------- import / export as a JSON file
export const PROMPTS_FILE_KIND = "ai-chat-vault-prompts";
export function exportPrompts(list: KitPrompt[], now = Date.now()): string {
  return JSON.stringify({ kind: PROMPTS_FILE_KIND, v: 1, at: now, prompts: list.map((p) => tidyPrompt(p)) }, null, 2);
}
export interface ImportPlan { add: KitPrompt[]; same: number; overLimit: number; bad: number }
/**
 * Reads a prompts file (ours, or a plain list of {title,text} / strings) and works out what to add. A prompt whose text
 * is already in the vault is skipped; `room` is how many more the person can keep (Infinity on Pro).
 */
export function planImport(raw: string, existing: KitPrompt[], room = Number.POSITIVE_INFINITY): ImportPlan {
  let data: unknown;
  try { data = JSON.parse(raw); } catch { throw new Error("not-json"); }
  const items: unknown[] = Array.isArray(data) ? data : Array.isArray((data as { prompts?: unknown })?.prompts) ? (data as { prompts: unknown[] }).prompts : (() => { throw new Error("no-prompts"); })();
  const have = new Set(existing.map((p) => p.text.trim()));
  const ids = new Set(existing.map((p) => p.id));
  const plan: ImportPlan = { add: [], same: 0, overLimit: 0, bad: 0 };
  for (const it of items.slice(0, 5000)) {
    const o = (typeof it === "string" ? { text: it } : it) as Partial<KitPrompt> | null;
    const text = typeof o?.text === "string" ? o.text.trim() : typeof (o as { prompt?: unknown })?.prompt === "string" ? String((o as { prompt: string }).prompt).trim() : "";
    if (!text) { plan.bad++; continue; }
    if (have.has(text)) { plan.same++; continue; }
    if (plan.add.length >= room) { plan.overLimit++; continue; }
    const p = tidyPrompt({ ...(o ?? {}), text, id: o?.id && !ids.has(o.id) ? o.id : undefined });
    have.add(text); ids.add(p.id);
    plan.add.push(p);
  }
  return plan;
}
