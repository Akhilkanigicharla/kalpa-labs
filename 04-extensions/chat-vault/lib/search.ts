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

interface Doc { id: string; chatId: string; i: number; title: string; user: string; assistant: string; site: string; date: string }

export interface Hit { chat: Chat; i: number; score: number; prompt: string; answer: string; terms: string[] }
/** exact: every word was found (prefix and small typos allowed). false: no message has them all, so these are the closest
 *  (some of the words) and must be shown as such, never as matches. */
export interface Found { hits: Hit[]; exact: boolean }

const MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const dateWords = (t: number) => { const d = new Date(t); return `${MONTH_NAMES[d.getMonth()]} ${d.getFullYear()}`; };
const tokenize = MiniSearch.getDefault("tokenize") as (s: string) => string[];
const processTerm = MiniSearch.getDefault("processTerm") as (t: string) => string | string[] | null | undefined | false;
/** The words of a query as the index sees them (lower case, split the same way). */
const queryTerms = (q: string) => tokenize(q).flatMap((t) => processTerm(t) || []).filter(Boolean);
const msgText = (m: Chat["messages"][number]) => m.parts?.length ? `${m.text}\n${m.parts.map((p) => `${p.title ?? ""} ${(p.text ?? "").slice(0, 20000)}`).join("\n")}` : m.text;

/** An index over every message of every chat. Built in memory from the vault (a few thousand chats take well under a second).
 *  Fields: the chat's title (on every message, so "sourdough fridge" finds the fridge question in the sourdough chat),
 *  your words, the AI's words, the site's name and the month. */
export class VaultIndex {
  private ms = new MiniSearch<Doc>({
    fields: ["title", "user", "assistant", "site", "date"],
    storeFields: ["chatId", "i"],
    searchOptions: { boost: { title: 2, user: 1.2, assistant: 1, site: 0.5, date: 0.5 }, fuzzy: (term) => (term.length > 4 ? 0.2 : false), prefix: (term) => term.length > 2, combineWith: "AND" },
  });
  private chats = new Map<string, Chat>();
  private memo = new Map<string, Found>();

  constructor(chats: Chat[] = []) { for (const c of chats) this.add(c); }

  get size() { return this.chats.size; }
  add(c: Chat) {
    if (this.chats.has(c.id)) this.remove(c.id);
    this.memo.clear();
    this.chats.set(c.id, c);
    const site = SITE_NAMES[c.site] ?? c.site;
    this.ms.addAll(c.messages.map((m, i) => ({ id: `${c.id}#${i}`, chatId: c.id, i, title: c.title, user: m.role === "user" ? msgText(m) : "", assistant: m.role === "assistant" ? msgText(m) : "", site, date: dateWords(m.ts ?? c.updatedAt) })));
    if (!c.messages.length) this.ms.add({ id: `${c.id}#t`, chatId: c.id, i: -1, title: c.title, user: "", assistant: "", site, date: dateWords(c.updatedAt) });
  }
  remove(id: string) {
    const c = this.chats.get(id);
    if (!c) return;
    this.memo.clear();
    const ids = c.messages.length ? c.messages.map((_, i) => `${id}#${i}`) : [`${id}#t`];
    for (const d of ids) if (this.ms.has(d)) this.ms.discard(d);
    this.chats.delete(id);
  }
  chat(id: string) { return this.chats.get(id); }
  /** Every chat in the index (for related chats and meaning search). */
  all() { return [...this.chats.values()]; }

  /** Every message in one chat that matches the words, in reading order, with the words that matched. Inside one open
   *  chat, any of the words is enough (this only marks words on the page). */
  matchesIn(chatId: string, query: string): InChat[] {
    if (!query.trim() || !this.chats.has(chatId)) return [];
    const filter = (r: { [k: string]: unknown }) => r.chatId === chatId;
    let res = this.ms.search(query, { filter });
    if (!res.length) res = this.ms.search(query, { filter, combineWith: "OR" });
    return res.filter((r) => (r.i as number) >= 0).map((r) => ({ i: r.i as number, terms: r.terms })).sort((a, b) => a.i - b.i);
  }

  /** Whether message `i` of a chat passes the filters read from the query (site, date, code, stars, my prompts). */
  passes(c: Chat, i: number, filters: Filters): boolean {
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
  }

  /** A hit for message `i`: the place is its prompt/answer pair, shown with the prompt and the answer. */
  hitAt(c: Chat, i: number, score: number, terms: string[]): Hit {
    const [p] = pairOf(c, i);
    const prompt = c.messages[p]?.role === "user" ? c.messages[p].text : "";
    const ai = c.messages[p]?.role === "user" ? p + 1 : p;
    return { chat: c, i: Math.max(0, i), score, prompt, answer: c.messages[ai]?.text ?? "", terms };
  }

  /** Places (prompt/answer pairs) that hold every word between them and the chat's title (prefix and small typos
   *  allowed), best first, at most `limit`, each pointing at its best-matching message. With `loose`, places with any
   *  of the words instead. Never mixes the two. */
  search(query: string, filters: Filters = emptyFilters(), limit = 50, opts: { loose?: boolean } = {}): Hit[] {
    if (!query.trim()) return this.newest(filters, limit);
    const { pairs, want } = this.pairs(query, filters);
    return this.top(opts.loose ? pairs : pairs.filter((p) => p.q.size >= want.size && [...want].every((t) => p.q.has(t))), limit);
  }

  /** The search box: messages with every word; when none has them all, the closest ones, labelled as such. One pass
   *  over the index serves both, and the last few answers are kept (typing back and forth, a redraw when meaning
   *  results arrive) until the vault changes. */
  find(query: string, filters: Filters = emptyFilters(), limit = 100): Found {
    const key = `${limit}\u0000${query}\u0000${JSON.stringify(filters)}`;
    const hit = this.memo.get(key);
    if (hit) { this.memo.delete(key); this.memo.set(key, hit); return hit; }
    let out: Found;
    if (!query.trim()) out = { hits: this.newest(filters, limit), exact: true };
    else {
      const { pairs, want } = this.pairs(query, filters);
      const all = pairs.filter((p) => p.q.size >= want.size && [...want].every((t) => p.q.has(t)));
      out = all.length ? { hits: this.top(all, limit), exact: true } : { hits: this.top(pairs, limit), exact: false };
    }
    this.memo.set(key, out);
    if (this.memo.size > 24) this.memo.delete(this.memo.keys().next().value as string);
    return out;
  }

  /** No words: newest first, so filters alone ("from claude last week") still list chats. */
  private newest(filters: Filters, limit: number): Hit[] {
    const hits: Hit[] = [];
    for (const c of [...this.chats.values()].sort((a, b) => b.updatedAt - a.updatedAt)) {
      const i = c.messages.findIndex((_, j) => this.passes(c, j, filters));
      if (i >= 0 || (!c.messages.length && this.passes(c, -1, filters))) hits.push(this.hitAt(c, Math.max(0, i), 0, []));
      if (hits.length >= limit) break;
    }
    return hits;
  }

  /** Every place with any of the words: one any-word pass over the index, messages folded into their prompt/answer pair. */
  private pairs(query: string, filters: Filters): { pairs: Pair[]; want: Set<string> } {
    const want = new Set(queryTerms(query));
    const pairs = new Map<string, Pair>();
    for (const r of this.ms.search(query, { combineWith: "OR" })) {
      const c = this.chats.get(r.chatId as string);
      const i = r.i as number;
      if (!c || !this.passes(c, i, filters)) continue;
      const k = `${c.id}#${i >= 0 ? pairOf(c, i)[0] : -1}`;   // a prompt and its answer are one place
      let p = pairs.get(k);
      if (!p) { p = { c, i, best: r.score, score: 0, q: new Set(), terms: new Set() }; pairs.set(k, p); }
      p.score += r.score;
      if (r.score > p.best) { p.best = r.score; p.i = i; }
      for (const t of r.queryTerms) p.q.add(t);
      for (const t of r.terms) p.terms.add(t);
    }
    return { pairs: [...pairs.values()], want };
  }
  /** The best `limit` places, best first (a partial selection: only the kept ones are sorted). */
  private top(pairs: Pair[], limit: number): Hit[] {
    let keep = pairs;
    if (pairs.length > limit * 4) {
      // the limit-th best score by sampling is overkill here; a threshold from a sorted copy of the scores is cheap enough
      const cut = pairs.map((p) => p.score).sort((a, b) => b - a)[limit - 1] ?? 0;
      keep = pairs.filter((p) => p.score >= cut);
    }
    return keep.sort((a, b) => b.score - a.score).slice(0, limit).map((p) => this.hitAt(p.c, p.i, p.score, [...p.terms]));
  }
}

interface Pair { c: Chat; i: number; best: number; score: number; q: Set<string>; terms: Set<string> }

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

export { snippet } from "./snippet";
