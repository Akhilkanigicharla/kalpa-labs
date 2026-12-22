// One search box across every AI site. Keyword search with BM25+ ranking, typo tolerance and prefix match (MiniSearch, MIT).
// Research (research/papers-and-terms-2026-12-19.md): BM25 is a strong baseline (BEIR, arXiv 2104.08663) and beat fancier
// memory systems on chat archives (ReFind, arXiv 2608.12888). People re-find answers by remembered dates and sites and want
// those read straight from the query as removable chips ("Somewhere in the Chat", arXiv 2612.08625); that is parseQuery below.
import MiniSearch from "minisearch";
import { type Chat, type Role, SITE_IDS, SITE_NAMES, type SiteId } from "./model";

export interface Filters { sites: SiteId[]; code: boolean; starred: boolean; role: Role | null; from: number | null; to: number | null; folderId: string | null; tag: string | null }
export interface Chip { kind: "site" | "code" | "starred" | "date" | "role"; label: string; raw: string }
export interface Parsed { text: string; filters: Filters; chips: Chip[] }

const DAY = 864e5;
const MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"];
const startOfDay = (t: number) => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); };
const startOfWeek = (t: number) => { const d = new Date(startOfDay(t)); const wd = (d.getDay() + 6) % 7; return d.getTime() - wd * DAY; };   // Monday
const startOfMonth = (t: number) => { const d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), 1).getTime(); };

export const emptyFilters = (): Filters => ({ sites: [], code: false, starred: false, role: null, from: null, to: null, folderId: null, tag: null });

const siteWord = (w: string): SiteId | null => {
  const x = w.toLowerCase().replace(/[^a-z]/g, "");
  if (x === "gpt" || x === "openai") return "chatgpt";
  if (x === "bard") return "gemini";
  return (SITE_IDS as string[]).includes(x) ? (x as SiteId) : null;
};

/**
 * Reads filters out of plain words, so "python error from claude last week with code" searches "python error" on Claude,
 * last week, in answers with code. A site name alone ("claude") stays a search word unless written as in/from/on/site:.
 */
export function parseQuery(q: string, now = Date.now()): Parsed {
  const f = emptyFilters();
  const chips: Chip[] = [];
  let s = ` ${q.replace(/\s+/g, " ").trim()} `;
  // fn returns false to leave the words in the search text (e.g. "in march" is not a site)
  const take = (re: RegExp, fn: (m: RegExpMatchArray) => unknown) => { s = s.replace(re, (...args) => (fn(args as unknown as RegExpMatchArray) === false ? args[0] as string : " ")); };

  take(/\s(?:site:|in:|from:|on:|(?:in|from|on)\s+)([a-z.]+)(?=\s)/gi, (m) => {
    const id = siteWord(m[1] ?? "");
    if (!id) return false;
    if (!f.sites.includes(id)) { f.sites.push(id); chips.push({ kind: "site", label: SITE_NAMES[id], raw: m[0].trim() }); }
  });
  take(/\s(?:has:code|with code|code blocks?|has code)(?=\s)/gi, (m) => { f.code = true; chips.push({ kind: "code", label: "Has code", raw: m[0].trim() }); });
  take(/\s(?:is:starred|starred|my stars|saved answers?)(?=\s)/gi, (m) => { f.starred = true; chips.push({ kind: "starred", label: "Starred", raw: m[0].trim() }); });
  take(/\s(?:i asked|my prompts?|by me)(?=\s)/gi, (m) => { f.role = "user"; chips.push({ kind: "role", label: "My prompts", raw: m[0].trim() }); });
  const date = (from: number, to: number, label: string, raw: string) => { f.from = from; f.to = to; chips.push({ kind: "date", label, raw }); };
  take(/\stoday(?=\s)/gi, (m) => date(startOfDay(now), now + 1, "Today", m[0].trim()));
  take(/\syesterday(?=\s)/gi, (m) => date(startOfDay(now) - DAY, startOfDay(now), "Yesterday", m[0].trim()));
  take(/\sthis week(?=\s)/gi, (m) => date(startOfWeek(now), now + 1, "This week", m[0].trim()));
  take(/\slast week(?=\s)/gi, (m) => date(startOfWeek(now) - 7 * DAY, startOfWeek(now), "Last week", m[0].trim()));
  take(/\sthis month(?=\s)/gi, (m) => date(startOfMonth(now), now + 1, "This month", m[0].trim()));
  take(/\slast month(?=\s)/gi, (m) => { const t = startOfMonth(now); date(startOfMonth(t - 1), t, "Last month", m[0].trim()); });
  take(/\s(?:last|past) (\d{1,3}) days(?=\s)/gi, (m) => date(startOfDay(now) - Number(m[1]) * DAY, now + 1, `Last ${Number(m[1])} days`, m[0].trim()));
  take(new RegExp(`\\s(?:in\\s+)?(${MONTHS.join("|")}|${MONTHS.map((x) => x.slice(0, 3)).join("|")})(?:\\s+(20\\d\\d))?(?=\\s)`, "gi"), (m) => {
    const mi = MONTHS.findIndex((x) => x.startsWith((m[1] ?? "").toLowerCase().slice(0, 3)));
    const nowD = new Date(now);
    let y = m[2] ? Number(m[2]) : nowD.getFullYear();
    if (!m[2] && mi > nowD.getMonth()) y--;   // "in March" in December means this year; "in December" in March means last year
    const from = new Date(y, mi, 1).getTime(), to = new Date(y, mi + 1, 1).getTime();
    date(from, to, `${MONTHS[mi]![0]!.toUpperCase()}${MONTHS[mi]!.slice(1)} ${y}`, m[0].trim());
  });
  take(/\s(?:in\s+)?(20\d\d)(?=\s)/g, (m) => date(new Date(Number(m[1]), 0, 1).getTime(), new Date(Number(m[1]) + 1, 0, 1).getTime(), m[1]!, m[0].trim()));
  return { text: s.replace(/\s+/g, " ").trim(), filters: f, chips };
}

/** Removes one chip's words from the query text (the chip's × button). */
export const dropChip = (q: string, chip: Chip) => q.replace(new RegExp(`(^|\\s)${chip.raw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?=\\s|$)`, "i"), " ").replace(/\s+/g, " ").trim();

interface Doc { id: string; chatId: string; i: number; role: Role; site: SiteId; ts: number; title: string; text: string; code: boolean }

export interface Hit { chat: Chat; i: number; score: number; prompt: string; answer: string; terms: string[] }

/** An index over every message of every chat. Built in memory from the vault (a few thousand chats take well under a second). */
export class VaultIndex {
  private ms = new MiniSearch<Doc>({
    fields: ["title", "text"],
    storeFields: ["chatId", "i"],
    searchOptions: { boost: { title: 2 }, fuzzy: (term) => (term.length > 4 ? 0.2 : false), prefix: (term) => term.length > 2, combineWith: "AND" },
  });
  private chats = new Map<string, Chat>();

  constructor(chats: Chat[] = []) { for (const c of chats) this.add(c); }

  get size() { return this.chats.size; }
  add(c: Chat) {
    if (this.chats.has(c.id)) this.remove(c.id);
    this.chats.set(c.id, c);
    this.ms.addAll(c.messages.map((m, i) => ({ id: `${c.id}#${i}`, chatId: c.id, i, role: m.role, site: c.site, ts: m.ts ?? c.updatedAt, title: i === 0 ? c.title : "", text: m.parts?.length ? `${m.text}\n${m.parts.map((p) => `${p.title ?? ""} ${(p.text ?? "").slice(0, 20000)}`).join("\n")}` : m.text, code: m.code.length > 0 })));
    if (!c.messages.length) this.ms.add({ id: `${c.id}#t`, chatId: c.id, i: -1, role: "user", site: c.site, ts: c.updatedAt, title: c.title, text: "", code: false });
  }
  remove(id: string) {
    const c = this.chats.get(id);
    if (!c) return;
    const ids = c.messages.length ? c.messages.map((_, i) => `${id}#${i}`) : [`${id}#t`];
    for (const d of ids) if (this.ms.has(d)) this.ms.discard(d);
    this.chats.delete(id);
  }
  chat(id: string) { return this.chats.get(id); }
  /** Every chat in the index (for related chats and meaning search). */
  all() { return [...this.chats.values()]; }

  /** Every message in one chat that matches the words, in reading order, with the words that matched. */
  matchesIn(chatId: string, query: string): InChat[] {
    if (!query.trim() || !this.chats.has(chatId)) return [];
    const filter = (r: { [k: string]: unknown }) => r.chatId === chatId;
    let res = this.ms.search(query, { filter });
    if (!res.length) res = this.ms.search(query, { filter, combineWith: "OR" });
    return res.filter((r) => (r.i as number) >= 0).map((r) => ({ i: r.i as number, terms: r.terms })).sort((a, b) => a.i - b.i);
  }

  /** Best matching messages, at most `limit`, each shown with the prompt before it and the answer after it. */
  search(query: string, filters: Filters = emptyFilters(), limit = 50): Hit[] {
    const pass = (c: Chat, i: number) => {
      const m = c.messages[i];
      if (filters.sites.length && !filters.sites.includes(c.site)) return false;
      if (filters.folderId && c.folderId !== filters.folderId) return false;
      if (filters.tag && !c.tags.includes(filters.tag)) return false;
      if (!m) return !filters.code && !filters.starred && !filters.role;
      if (filters.code && !m.code.length && !(c.messages[i + 1]?.code.length)) return false;
      if (filters.starred && !m.starred && !c.messages[i + 1]?.starred) return false;
      if (filters.role && m.role !== filters.role) return false;
      const ts = m.ts ?? c.updatedAt;
      if (filters.from !== null && ts < filters.from) return false;
      if (filters.to !== null && ts >= filters.to) return false;
      return true;
    };
    const hits: Hit[] = [];
    const seen = new Set<string>();
    const push = (c: Chat, i: number, score: number, terms: string[]) => {
      // one hit per prompt/answer pair: an answer hit and its prompt hit are the same place
      const p = i >= 0 && c.messages[i]?.role === "assistant" ? i - 1 : i;
      const k = `${c.id}#${p}`;
      if (seen.has(k)) return;
      seen.add(k);
      const pi = Math.max(0, p);
      const prompt = c.messages[pi]?.role === "user" ? c.messages[pi].text : "";
      const ai = c.messages[pi]?.role === "user" ? pi + 1 : pi;
      hits.push({ chat: c, i: Math.max(0, i), score, prompt, answer: c.messages[ai]?.text ?? "", terms });
    };
    if (!query.trim()) {
      // no words: newest first, so filters alone ("from claude last week") still list chats
      for (const c of [...this.chats.values()].sort((a, b) => b.updatedAt - a.updatedAt)) {
        const i = c.messages.findIndex((_, j) => pass(c, j));
        if (i >= 0 || (!c.messages.length && pass(c, -1))) push(c, Math.max(0, i), 0, []);
        if (hits.length >= limit) break;
      }
      return hits;
    }
    let res = this.ms.search(query);
    if (!res.length) res = this.ms.search(query, { combineWith: "OR" });   // nothing has every word: show the closest
    for (const r of res) {
      const c = this.chats.get(r.chatId as string);
      if (!c || !pass(c, r.i as number)) continue;
      push(c, r.i as number, r.score, r.terms);
      if (hits.length >= limit) break;
    }
    return hits;
  }
}

/** In one chat, every message that matches the words, in reading order (the "match 2 of 7" bar). */
export interface InChat { i: number; terms: string[] }

/** Results grouped by chat (ReFind, arXiv 2608.12888: group by session, best session first). */
export interface ChatGroup { chat: Chat; hits: Hit[]; score: number; total: number }

/** One card per chat, best chat first, with up to `perChat` matching places inside it (best first). */
export function groupHits(hits: Hit[], perChat = 3): ChatGroup[] {
  const by = new Map<string, ChatGroup>();
  for (const h of hits) {
    const g = by.get(h.chat.id);
    if (!g) { by.set(h.chat.id, { chat: h.chat, hits: [h], score: h.score, total: 1 }); continue; }
    g.total++;
    if (g.hits.length < perChat) g.hits.push(h);
    if (h.score > g.score) g.score = h.score;
  }
  // a chat that matches in many places is a little more likely the one: a small bonus on top of its best hit
  const rank = (g: ChatGroup) => g.score * (1 + Math.log(g.total) / 10);
  return [...by.values()].sort((a, b) => rank(b) - rank(a));
}

/** The prompt/answer pair a message belongs to: [first, last] message index. */
export function pairOf(c: Chat, i: number): [number, number] {
  const m = c.messages[i];
  if (!m) return [Math.max(0, i), Math.max(0, i)];
  if (m.role === "assistant" && c.messages[i - 1]?.role === "user") return [i - 1, i];
  if (m.role === "user" && c.messages[i + 1]?.role === "assistant") return [i, i + 1];
  return [i, i];
}

/** The messages around a match: `n` before its pair and `n` after (ReFind: neighbouring turns were the biggest gain). */
export function around(c: Chat, i: number, n = 2): { i: number; role: Role; text: string; hit: boolean }[] {
  const [a, b] = pairOf(c, i);
  const out = [];
  for (let j = Math.max(0, a - n); j <= Math.min(c.messages.length - 1, b + n); j++) {
    const m = c.messages[j]!;
    out.push({ i: j, role: m.role, text: m.text, hit: j >= a && j <= b });
  }
  return out;
}

/** A short piece of text around the first matching word, for result lists. */
export function snippet(text: string, terms: string[], len = 180): string {
  // plain words for a result line: no code fences, bold/italic marks, inline code ticks, headings or list dashes
  const flat = text.replace(/```[^\n]*\n/g, "").replace(/```/g, "").replace(/(\*\*|__)(?=\S)|(?<=\S)(\*\*|__)/g, "").replace(/`([^`\n]*)`/g, "$1")
    .replace(/^\s{0,3}(#{1,6}\s+|[-*+]\s+|>\s?)/gm, "").replace(/\s+/g, " ").trim();
  const lower = flat.toLowerCase();
  let at = -1;
  for (const t of terms) { const k = lower.indexOf(t.toLowerCase()); if (k >= 0 && (at < 0 || k < at)) at = k; }
  if (at < 0 || flat.length <= len) return flat.length > len ? `${flat.slice(0, len - 1)}…` : flat;
  const start = Math.max(0, Math.min(at - Math.floor(len / 3), flat.length - len));
  return `${start > 0 ? "…" : ""}${flat.slice(start, start + len).trim()}${start + len < flat.length ? "…" : ""}`;
}
