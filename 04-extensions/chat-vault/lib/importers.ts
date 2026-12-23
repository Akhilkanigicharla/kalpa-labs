// Brings in the official "export my data" files each AI site gives its users (the lowest-risk way to get a full history:
// the person downloads their own data from the site, then hands the file to the vault). Formats read 19 Dec 2026 from
// MIT-licensed readers of those files (research/site-selectors-2026-12-19.md). Nothing here contacts any site.
import { unzipSync, strFromU8 } from "fflate";
import { hash, makeMsg, type Msg, type Role, type SiteId } from "./model";

export interface Imported { site: SiteId; siteChatId: string; title: string; url: string; createdAt: number; updatedAt: number; messages: Msg[] }
export interface ImportReport { chats: Imported[]; format: string; skipped: number; hints: string[] }

type J = Record<string, unknown>;
const isObj = (v: unknown): v is J => !!v && typeof v === "object" && !Array.isArray(v);
const str = (v: unknown) => (typeof v === "string" ? v : "");
/** Seconds, milliseconds, ISO text or Mongo-style {$date} into ms UTC (0 if unknown). */
export function toMs(v: unknown): number {
  if (isObj(v) && "$date" in v) return toMs((v as J).$date);
  if (isObj(v) && "$numberLong" in v) return toMs(Number((v as J).$numberLong));
  if (typeof v === "number" && Number.isFinite(v)) return v < 1e11 ? Math.round(v * 1000) : Math.round(v);
  if (typeof v === "string" && v) { const t = Date.parse(v); return Number.isFinite(t) ? t : 0; }
  return 0;
}
const htmlToText = (h: string) => h.replace(/<br\s*\/?>/gi, "\n").replace(/<\/(p|div|li|h\d)>/gi, "\n").replace(/<li[^>]*>/gi, "- ").replace(/<[^>]+>/g, "")
  .replace(/&nbsp;/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&").trim();
const done = (site: SiteId, id: string, title: string, url: string, msgs: Msg[], created: number, updated: number): Imported | null => {
  const messages = msgs.filter((m) => m.text);
  if (!id || !messages.length) return null;
  const ts = messages.map((m) => m.ts ?? 0).filter(Boolean);
  const createdAt = created || (ts.length ? Math.min(...ts) : 0) || Date.now();
  return { site, siteChatId: id, title: title.trim() || messages[0]!.text.slice(0, 80), url, createdAt, updatedAt: updated || (ts.length ? Math.max(...ts) : createdAt), messages };
};

/** ChatGPT conversations.json: a tree (mapping); the active branch is current_node walked back through parent. */
function chatgpt(list: J[]): Imported[] {
  return list.map((c) => {
    const map = isObj(c.mapping) ? (c.mapping as Record<string, J>) : {};
    const chain: J[] = [];
    let id = str(c.current_node);
    if (!map[id]) {   // no current_node: the newest message that nothing answers
      const parents = new Set(Object.values(map).map((n) => str(n.parent)));
      id = Object.keys(map).filter((k) => !parents.has(k)).sort((a, b) => toMs((map[a]?.message as J | null)?.create_time) - toMs((map[b]?.message as J | null)?.create_time)).at(-1) ?? "";
    }
    for (let guard = 0; id && map[id] && guard < 100000; guard++) { const n: J = map[id]!; chain.push(n); id = str(n.parent); }
    const msgs = chain.reverse().flatMap((n) => {
      const m = isObj(n.message) ? n.message : null;
      const role = m && isObj(m.author) ? str(m.author.role) : "";
      if (!m || (role !== "user" && role !== "assistant")) return [];
      const content = isObj(m.content) ? m.content : {};
      const type = str(content.content_type);
      if (type && type !== "text" && type !== "multimodal_text" && type !== "code") return [];   // thoughts, reasoning recaps, tool output
      const parts = Array.isArray(content.parts) ? content.parts : [content.text];
      const text = parts.map((p) => (typeof p === "string" ? p : isObj(p) && typeof p.text === "string" ? p.text : "")).join("\n").trim();
      return text ? [makeMsg(role as Role, type === "code" ? `\`\`\`\n${text}\n\`\`\`` : text, toMs(m.create_time))] : [];
    });
    const cid = str(c.conversation_id) || str(c.id);
    return done("chatgpt", cid, str(c.title), cid ? `https://chatgpt.com/c/${cid}` : "", msgs, toMs(c.create_time), toMs(c.update_time));
  }).filter((x): x is Imported => !!x);
}

/** Claude conversations.json: [{uuid, name, chat_messages:[{uuid, parent_message_uuid?, sender:"human"|"assistant", text, content:[…]}]}].
 *  Since about March 2026 messages can come out of order with parent_message_uuid set: follow that chain (newest branch). */
function claudeOrder(list: J[]): J[] {
  const byTime = (a: J, b: J) => toMs(a.created_at) - toMs(b.created_at);
  if (!list.some((m) => typeof m.parent_message_uuid === "string")) return list.every((m) => toMs(m.created_at)) ? [...list].sort(byTime) : list;
  const ids = new Set(list.map((m) => str(m.uuid)));
  const kids = new Map<string, J[]>();
  for (const m of list) { const p = ids.has(str(m.parent_message_uuid)) ? str(m.parent_message_uuid) : ""; kids.set(p, [...(kids.get(p) ?? []), m]); }
  const out: J[] = [];
  let level = kids.get("") ?? [];
  for (let guard = 0; level.length && guard < 100000; guard++) {
    const next = [...level].sort(byTime).at(-1)!;   // when a message was edited or regenerated, the newest branch is the one shown
    out.push(next);
    level = kids.get(str(next.uuid)) ?? [];
  }
  return out.length ? out : [...list].sort(byTime);
}
function claude(list: J[]): Imported[] {
  return list.map((c) => {
    const msgs = claudeOrder((Array.isArray(c.chat_messages) ? c.chat_messages : []).filter(isObj)).map((m) => {
      const parts = Array.isArray(m.content) ? m.content.filter(isObj) : [];
      const fromParts = parts.map((p) => {
        if (p.type === "text") return str(p.text);
        if (p.type === "tool_use" && isObj(p.input) && typeof p.input.content === "string") {
          const i = p.input as J;
          return `**${str(i.title) || "Artifact"}**\n\n\`\`\`${str(i.language)}\n${str(i.content)}\n\`\`\``;
        }
        return "";   // thinking and other parts are not part of the answer
      }).filter(Boolean).join("\n\n");
      return makeMsg(m.sender === "human" ? "user" : "assistant", fromParts || str(m.text), toMs(m.created_at));
    });
    const id = str(c.uuid);
    return done("claude", id, str(c.name), id ? `https://claude.ai/chat/${id}` : "", msgs, toMs(c.created_at), toMs(c.updated_at));
  }).filter((x): x is Imported => !!x);
}

/** DeepSeek conversations.json: mapping tree with fragments REQUEST / RESPONSE / THINK / SEARCH. There is no current_node,
 *  so the conversation as last shown is the newest leaf walked back to the root. */
function deepseek(list: J[]): Imported[] {
  return list.map((c) => {
    const map = isObj(c.mapping) ? (c.mapping as Record<string, J>) : {};
    const nodes = Object.values(map).filter(isObj);
    const parents = new Set(nodes.map((n) => str(n.parent)).filter(Boolean));
    const leaves = nodes.filter((n) => !parents.has(str(n.id)) && isObj(n.message));
    const leaf = leaves.sort((a, b) => toMs((a.message as J).inserted_at) - toMs((b.message as J).inserted_at)).at(-1);
    const chain: J[] = [];
    for (let n = leaf, guard = 0; n && guard < 100000; guard++) { chain.push(n); n = map[str(n.parent)]; }
    const msgs: Msg[] = [];
    for (const node of chain.reverse()) {
      const m = isObj(node.message) ? node.message : null;
      for (const f of m && Array.isArray(m.fragments) ? m.fragments.filter(isObj) : []) {
        const t = str(f.type).toUpperCase();
        if (t === "REQUEST") msgs.push(makeMsg("user", str(f.content), toMs(m?.inserted_at)));
        else if (t === "RESPONSE" || t === "TEMPLATE_RESPONSE") msgs.push(makeMsg("assistant", str(f.content), toMs(m?.inserted_at)));
      }
    }
    const id = str(c.id);
    return done("deepseek", id, str(c.title), id ? `https://chat.deepseek.com/a/chat/s/${id}` : "", msgs, toMs(c.inserted_at), toMs(c.updated_at));
  }).filter((x): x is Imported => !!x);
}

/** Grok prod-grok-backend.json: {conversations:[{conversation:{id,title}, responses:[{response:{sender, message}}]}]} */
function grok(list: J[]): Imported[] {
  return list.map((w) => {
    const c = isObj(w.conversation) ? w.conversation : {};
    const rs = (Array.isArray(w.responses) ? w.responses : []).filter(isObj).map((r) => (isObj(r.response) ? r.response : r));
    const human = (r: J) => String(r.sender).toLowerCase() === "human";
    rs.sort((a, b) => toMs(a.create_time) - toMs(b.create_time) || Number(human(b)) - Number(human(a)));
    const clean = (t: string) => t.replace(/<grok:render[\s\S]*?<\/grok:render>/g, "").replace(/<\/?grok:[^>]*>/g, "").trim();
    const msgs = rs.map((r) => makeMsg(human(r) ? "user" : "assistant", clean(str(r.message)), toMs(r.create_time)));
    const id = str(c.id);
    return done("grok", id, str(c.title), id ? `https://grok.com/c/${id}` : "", msgs, toMs(c.create_time), toMs(c.modify_time));
  }).filter((x): x is Imported => !!x);
}

/** Perplexity export (account › Export my data, zip by email): {conversations:[{context_uuid, context_title, entries:[{entry_uuid, query, answer}]}]}.
 *  The export has no thread link; a thread opens at /search/<uuid of its first entry> (one source, 2026: check on a real export). */
function perplexity(list: J[]): Imported[] {
  const noCites = (t: string) => t.replace(/(?:\s?\[\d{1,3}\])+/g, "").trim();
  return list.map((c) => {
    const entries = (Array.isArray(c.entries) ? c.entries : []).filter(isObj);
    const msgs = entries.flatMap((e) => [makeMsg("user", str(e.query), toMs(e.created_at)), makeMsg("assistant", noCites(str(e.answer)), toMs(e.created_at))]);
    const id = str(c.context_uuid);
    const first = entries.map((e) => str(e.entry_uuid)).find(Boolean);
    return done("perplexity", id, str(c.context_title), first ? `https://www.perplexity.ai/search/${first}` : "https://www.perplexity.ai/library", msgs, toMs(c.created_at), toMs(c.updated_at));
  }).filter((x): x is Imported => !!x);
}

/** One Gemini prompt and answer from Google Takeout, before it is put into a chat. */
interface Turn { ts: number; prompt: string; answer: string; id: string }
const GEMINI_ID = /gemini\.google\.com\/(?:u\/\d+\/)?(?:app\/(?:c\/)?|gem\/[^/]+\/)([A-Za-z0-9_-]{4,})/;
/** Turns into chats: by the chat's own id where the export gives its link; otherwise by sitting (turns less than 30 minutes apart),
 *  and those chats link to the Gemini app, because Google's file does not say which chat a turn belonged to. */
function geminiChats(turns: Turn[]): Imported[] {
  const groups = new Map<string, { title: string; msgs: Msg[]; ts: number[]; linked: boolean }>();
  let sitting = "", last = 0;
  for (const t of [...turns].sort((a, b) => a.ts - b.ts)) {
    let key = t.id;
    if (!key) {
      if (!sitting || t.ts - last > 30 * 60e3 || !t.ts) sitting = `t${hash(`${t.ts}|${t.prompt}`)}`;
      key = sitting; last = t.ts;
    }
    const g = groups.get(key) ?? { title: "", msgs: [], ts: [], linked: !!t.id };
    g.title ||= t.prompt.split("\n")[0]!.slice(0, 80);
    g.msgs.push(makeMsg("user", t.prompt, t.ts));
    if (t.answer) g.msgs.push(makeMsg("assistant", t.answer, t.ts));
    if (t.ts) g.ts.push(t.ts);
    groups.set(key, g);
  }
  return [...groups].map(([id, g]) => done("gemini", id, g.title, g.linked ? `https://gemini.google.com/app/${id}` : "https://gemini.google.com/app", g.msgs,
    g.ts.length ? Math.min(...g.ts) : 0, g.ts.length ? Math.max(...g.ts) : 0)).filter((x): x is Imported => !!x);
}
const PROMPT_VERB = /^(?:Prompted|Asked|Said|Wrote)\s+/;
const NOT_A_PROMPT = /^(?:Gave feedback|Selected|Deleted|Shared|Used|Created|Canceled|Cancelled|Viewed|Searched|Visited)\b/;

/** Gemini via Google Takeout, JSON (My Activity › Gemini Apps › MyActivity.json): one record per prompt, newest first. */
function gemini(list: J[]): Imported[] {
  const turns: Turn[] = [];
  for (const r of list) {
    const title = str(r.title);
    if (!title || NOT_A_PROMPT.test(title)) continue;
    const urls = [str(r.titleUrl), ...[r.details, r.subtitles].flatMap((a) => (Array.isArray(a) ? a.filter(isObj).map((d) => str(d.url)) : []))];
    const id = urls.map((u) => u.match(GEMINI_ID)?.[1]).find(Boolean) ?? "";
    const html = (Array.isArray(r.safeHtmlItem) ? r.safeHtmlItem : []).filter(isObj).map((x) => htmlToText(str(x.html))).join("\n\n");
    const said = (Array.isArray(r.subtitles) ? r.subtitles : []).filter(isObj).map((x) => str(x.name)).filter((t) => /^Gemini said:/i.test(t)).map((t) => t.replace(/^Gemini said:\s*/i, "")).join("\n\n");
    turns.push({ ts: toMs(r.time), prompt: title.replace(PROMPT_VERB, "").trim(), answer: html || said, id });
  }
  return geminiChats(turns.filter((t) => t.prompt));
}

/** Gemini via Google Takeout, HTML (Takeout's default format): the same records as boxes on a web page. */
function geminiHtml(html: string): Imported[] {
  const turns: Turn[] = [];
  for (const box of html.split(/<div class="outer-cell/).slice(1)) {
    const header = htmlToText(box.match(/header-cell[^>]*>([\s\S]*?)<\/div>/)?.[1] ?? "");
    if (!/Gemini|Bard/i.test(header)) continue;
    const body = box.match(/content-cell mdl-cell mdl-cell--6-col mdl-typography--body-1">([\s\S]*?)<\/div><div class="content-cell/)?.[1] ?? "";
    const cut = body.search(/<(?:p|pre|ul|ol|h\d|blockquote|table|div)[\s>]/i);
    const head = cut >= 0 ? body.slice(0, cut) : body;
    const lines = head.split(/<br\s*\/?>/i).map((l) => htmlToText(l).replace(/[\u00a0\u202f]/g, " ").trim()).filter(Boolean);
    const at = lines.findIndex((l) => /\b\d{4},? \d{1,2}:\d{2}/.test(l) || /\d{1,2}:\d{2}:\d{2}/.test(l));
    const when = at >= 0 ? lines[at]! : "";
    const promptLines = (at >= 0 ? lines.slice(0, at) : lines).filter((l) => !/^(?:Attached \d+ files?\.?|\d+ generated images?\.?|-\s.*)$/i.test(l));
    const prompt = promptLines.join("\n").replace(PROMPT_VERB, "").trim();
    if (!prompt || NOT_A_PROMPT.test(promptLines[0] ?? "")) continue;
    const rest = (cut >= 0 ? body.slice(cut) : "").replace(/<img[^>]*>/gi, "");
    const id = box.match(GEMINI_ID)?.[1] ?? "";
    turns.push({ ts: toMs(when.replace(/\s(?:PST|PDT)$/, (z) => (z.trim() === "PST" ? " GMT-0800" : " GMT-0700"))), prompt, answer: htmlToText(rest.replace(/<li[^>]*>/gi, "<li>- ")), id });
  }
  return geminiChats(turns);
}

/** A CSV file into rows (quotes, doubled quotes and line breaks inside quotes handled). */
export function csvRows(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [], cell = "", q = false;
  const t = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < t.length; i++) {
    const ch = t[i]!;
    if (q) {
      if (ch === '"') { if (t[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch;
    } else if (ch === '"') q = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n" || ch === "\r") { if (ch === "\r" && t[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
    else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows.filter((r) => r.some((c) => c.trim()));
}

/** Microsoft Copilot (account.microsoft.com › Privacy › Copilot › Export all activity history): a CSV, newest row first,
 *  columns Conversation (its title, not an id), Time (no time zone), Author (Human / AI), Message. Microsoft 365 Copilot Chat
 *  uses Author, ChatName, MessageContent, CreatedAt. No chat link is in the file, so each chat links to Copilot itself. */
function copilot(rows: string[][]): Imported[] {
  const head = rows[0]!.map((c) => c.trim().toLowerCase());
  const col = (...names: string[]) => head.findIndex((c) => names.includes(c));
  const ti = col("conversation", "chatname"), wi = col("time", "createdat"), ai = col("author"), mi = col("message", "messagecontent");
  const body = rows.slice(1).filter((r) => r.length > Math.max(ti, wi, ai, mi));
  const newestFirst = body.length > 1 && toMs(body[0]![wi]) >= toMs(body.at(-1)![wi]);
  const ordered = newestFirst ? [...body].reverse() : body;
  const open = new Map<string, { id: string; last: number }>();
  const groups = new Map<string, { title: string; msgs: Msg[]; ts: number[] }>();
  for (const r of ordered) {
    const title = r[ti]!.trim() || "Copilot chat", ts = toMs(r[wi]!.trim());
    let cur = open.get(title);
    if (!cur || (ts && cur.last && ts - cur.last > 12 * 3600e3)) { cur = { id: `t${hash(`${title}|${ts}`)}`, last: ts }; open.set(title, cur); }
    cur.last = ts || cur.last;
    const g = groups.get(cur.id) ?? { title, msgs: [], ts: [] };
    g.msgs.push(makeMsg(/^(human|user)$/i.test(r[ai]!.trim()) ? "user" : "assistant", r[mi]!.trim(), ts));
    if (ts) g.ts.push(ts);
    groups.set(cur.id, g);
  }
  return [...groups].map(([id, g]) => done("copilot", id, g.title, "https://copilot.microsoft.com/", g.msgs,
    g.ts.length ? Math.min(...g.ts) : 0, g.ts.length ? Math.max(...g.ts) : 0)).filter((x): x is Imported => !!x);
}

/** Works out which site a parsed JSON file came from. */
export function detect(data: unknown): { format: string; chats: Imported[] } | null {
  if (Array.isArray(data)) {
    const first = data.find(isObj);
    if (!first) return null;
    if ("mapping" in first) {
      const nodes = isObj(first.mapping) ? Object.values(first.mapping).filter(isObj) : [];
      const deep = "inserted_at" in first || nodes.some((n) => isObj(n.message) && Array.isArray((n.message as J).fragments));
      return deep ? { format: "DeepSeek", chats: deepseek(data.filter(isObj)) } : { format: "ChatGPT", chats: chatgpt(data.filter(isObj)) };
    }
    if ("chat_messages" in first && "uuid" in first) return { format: "Claude", chats: claude(data.filter(isObj)) };
    if ("header" in first && /Gemini|Bard/i.test(str(first.header))) return { format: "Gemini (Google Takeout)", chats: gemini(data.filter(isObj)) };
    return null;
  }
  if (isObj(data) && Array.isArray(data.conversations)) {
    const first = data.conversations.find(isObj);
    if (first && "conversation" in first && "responses" in first) return { format: "Grok", chats: grok(data.conversations.filter(isObj)) };
    if (first && "entries" in first && "context_uuid" in first) return { format: "Perplexity", chats: perplexity(data.conversations.filter(isObj)) };
  }
  return null;
}

/** Files that come in the export zips but hold no chats: passed over without counting them as skipped. */
const NOT_CHATS = /(?:^|\/)(?:user|users|message_feedback|shared_conversations|projects|memories|model_comparisons|export_manifest)\.json$|prod-mc-[^/]*\.json$|user-data[^/]*\.xlsx$/i;

export const MAX_FILE = 300 * 1024 * 1024;   // 300 MB: big ChatGPT exports with images are zips; we read only the json inside

/** One file the person chose (json, csv, html or zip). Zips: every json, csv and Gemini activity page inside is tried;
 *  images and other files are ignored. */
export function importFile(name: string, bytes: Uint8Array): ImportReport {
  if (bytes.byteLength > MAX_FILE) throw new Error("too-big");
  const files: { name: string; text: string }[] = [];
  const wanted = (n: string) => !/__MACOSX/.test(n) && !NOT_CHATS.test(n) && (/\.(json|csv)$/i.test(n) || /MyActivity\.html$|Gemini[^/]*\/[^/]*\.html$/i.test(n));
  if (bytes[0] === 0x50 && bytes[1] === 0x4b) {
    const got = unzipSync(bytes, { filter: (f) => wanted(f.name) && f.originalSize < 512 * 1024 * 1024 });
    for (const [n, b] of Object.entries(got)) files.push({ name: n, text: strFromU8(b) });
  } else files.push({ name, text: new TextDecoder().decode(bytes) });
  const chats: Imported[] = [];
  const formats = new Set<string>();
  const hints = new Set<string>();
  let skipped = 0;
  for (const f of files) {
    const text = f.text.replace(/^\uFEFF/, "");
    if (/^\s*</.test(text)) {
      const got = /Gemini Apps|Bard/.test(text) ? geminiHtml(text) : [];
      if (got.length) { formats.add("Gemini (Google Takeout)"); chats.push(...got); } else skipped++;
      continue;
    }
    if (/\.csv$/i.test(f.name) || /^(?:Conversation,Time,Author,Message|Author,ChatName,)/i.test(text)) {
      const rows = csvRows(text);
      const got = rows.length > 1 && rows[0]!.some((c) => /^(conversation|chatname)$/i.test(c.trim())) ? copilot(rows) : [];
      if (got.length) { formats.add("Copilot"); chats.push(...got); } else skipped++;
      continue;
    }
    let data: unknown;
    try { data = JSON.parse(text); } catch { skipped++; continue; }
    if (isObj(data) && Array.isArray(data.data_files)) { hints.add("claude-manifest"); continue; }   // Claude's list of download links, not the chats
    if (isObj(data) && isObj(data.logical_files)) continue;                                          // ChatGPT's list of its own files
    const d = detect(data);
    if (!d) { skipped++; continue; }
    formats.add(d.format);
    chats.push(...d.chats);
  }
  return { chats, format: [...formats].join(", ") || "unknown", skipped, hints: [...hints] };
}
