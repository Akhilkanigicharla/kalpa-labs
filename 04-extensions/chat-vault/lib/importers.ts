// Brings in the official "export my data" files each AI site gives its users (the lowest-risk way to get a full history:
// the person downloads their own data from the site, then hands the file to the vault). Formats read 19 Dec 2026 from
// MIT-licensed readers of those files (research/site-selectors-2026-12-19.md). Nothing here contacts any site.
import { unzipSync, strFromU8 } from "fflate";
import { makeMsg, type Msg, type Role, type SiteId } from "./model";

export interface Imported { site: SiteId; siteChatId: string; title: string; url: string; createdAt: number; updatedAt: number; messages: Msg[] }
export interface ImportReport { chats: Imported[]; format: string; skipped: number }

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

/** Claude conversations.json: [{uuid, name, chat_messages:[{sender:"human"|"assistant", text, content:[…]}]}] */
function claude(list: J[]): Imported[] {
  return list.map((c) => {
    const msgs = (Array.isArray(c.chat_messages) ? c.chat_messages : []).filter(isObj).map((m) => {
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

/** DeepSeek conversations.json: mapping tree with fragments REQUEST / RESPONSE / THINK. */
function deepseek(list: J[]): Imported[] {
  return list.map((c) => {
    const map = isObj(c.mapping) ? (c.mapping as Record<string, J>) : {};
    const msgs: Msg[] = [];
    // follow the first child from root: the line of the conversation as it was last shown
    let node = map.root ?? Object.values(map).find((n) => n.parent == null);
    for (let guard = 0; node && guard < 100000; guard++) {
      const m = isObj(node.message) ? node.message : null;
      for (const f of m && Array.isArray(m.fragments) ? m.fragments.filter(isObj) : []) {
        const t = str(f.type).toUpperCase();
        if (t === "REQUEST") msgs.push(makeMsg("user", str(f.content), toMs(m?.inserted_at)));
        else if (t === "RESPONSE" || t === "TEMPLATE_RESPONSE") msgs.push(makeMsg("assistant", str(f.content), toMs(m?.inserted_at)));
      }
      const kids = Array.isArray(node.children) ? node.children : [];
      node = kids.length ? map[String(kids.at(-1))] : undefined;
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
    rs.sort((a, b) => toMs(a.create_time) - toMs(b.create_time));
    const msgs = rs.map((r) => makeMsg(String(r.sender).toLowerCase() === "human" ? "user" : "assistant", str(r.message), toMs(r.create_time)));
    const id = str(c.id);
    return done("grok", id, str(c.title), id ? `https://grok.com/c/${id}` : "", msgs, toMs(c.create_time), toMs(c.modify_time));
  }).filter((x): x is Imported => !!x);
}

/** Perplexity export (beta, one source): {conversations:[{context_uuid, context_title, entries:[{query, answer}]}]} */
function perplexity(list: J[]): Imported[] {
  return list.map((c) => {
    const msgs = (Array.isArray(c.entries) ? c.entries : []).filter(isObj).flatMap((e) => [makeMsg("user", str(e.query), toMs(e.created_at)), makeMsg("assistant", str(e.answer), toMs(e.created_at))]);
    const id = str(c.context_uuid);
    return done("perplexity", id, str(c.context_title), "", msgs, toMs(c.created_at), toMs(c.updated_at));
  }).filter((x): x is Imported => !!x);
}

/** Gemini via Google Takeout (My Activity › Gemini Apps › My Activity.json): one record per prompt; grouped by chat address. */
function gemini(list: J[]): Imported[] {
  const groups = new Map<string, { title: string; msgs: Msg[]; ts: number[] }>();
  const ordered = [...list].sort((a, b) => toMs(a.time) - toMs(b.time));
  for (const r of ordered) {
    const title = str(r.title);
    if (!/^Prompted\s/.test(title)) continue;
    const url = (Array.isArray(r.details) ? r.details : []).filter(isObj).map((d) => str(d.url)).find((u) => /gemini\.google\.com\/(?:u\/\d+\/)?(?:app|gem\/[^/]+)\/[0-9a-f]+/.test(u))
      || (Array.isArray(r.subtitles) ? r.subtitles : []).filter(isObj).map((d) => str(d.url)).find((u) => /gemini\.google\.com/.test(u));
    if (!url) continue;
    const id = url.match(/\/([0-9a-f]{12,})/)?.[1];
    if (!id) continue;
    const g = groups.get(id) ?? { title: "", msgs: [], ts: [] };
    const ts = toMs(r.time), prompt = title.replace(/^Prompted\s+/, "");
    const answer = (Array.isArray(r.safeHtmlItem) ? r.safeHtmlItem : []).filter(isObj).map((x) => htmlToText(str(x.html))).join("\n\n");
    g.title ||= prompt.slice(0, 80);
    g.msgs.push(makeMsg("user", prompt, ts));
    if (answer) g.msgs.push(makeMsg("assistant", answer, ts));
    g.ts.push(ts);
    groups.set(id, g);
  }
  return [...groups].map(([id, g]) => done("gemini", id, g.title, `https://gemini.google.com/app/${id}`, g.msgs, Math.min(...g.ts), Math.max(...g.ts))).filter((x): x is Imported => !!x);
}

/** Works out which site a parsed JSON file came from. */
export function detect(data: unknown): { format: string; chats: Imported[] } | null {
  if (Array.isArray(data)) {
    const first = data.find(isObj);
    if (!first) return null;
    if ("mapping" in first && ("current_node" in first || "conversation_id" in first)) return { format: "ChatGPT", chats: chatgpt(data.filter(isObj)) };
    if ("chat_messages" in first && "uuid" in first) return { format: "Claude", chats: claude(data.filter(isObj)) };
    if ("mapping" in first && ("inserted_at" in first || "title" in first)) return { format: "DeepSeek", chats: deepseek(data.filter(isObj)) };
    if ("header" in first && /Gemini|Bard/i.test(str(first.header))) return { format: "Gemini (Google Takeout)", chats: gemini(data.filter(isObj)) };
    return null;
  }
  if (isObj(data) && Array.isArray(data.conversations)) {
    const first = data.conversations.find(isObj);
    if (first && "conversation" in first && "responses" in first) return { format: "Grok", chats: grok(data.conversations.filter(isObj)) };
    if (first && "entries" in first && "context_uuid" in first) return { format: "Perplexity (beta)", chats: perplexity(data.conversations.filter(isObj)) };
  }
  return null;
}

export const MAX_FILE = 300 * 1024 * 1024;   // 300 MB: big ChatGPT exports with images are zips; we read only the json inside

/** One file the person chose (json or zip). Zips: every json inside is tried; images and other files are ignored. */
export function importFile(name: string, bytes: Uint8Array): ImportReport {
  if (bytes.byteLength > MAX_FILE) throw new Error("too-big");
  const jsons: { name: string; text: string }[] = [];
  if (bytes[0] === 0x50 && bytes[1] === 0x4b) {
    const files = unzipSync(bytes, { filter: (f) => /\.json$/i.test(f.name) && !/__MACOSX/.test(f.name) && f.originalSize < 512 * 1024 * 1024 });
    for (const [n, b] of Object.entries(files)) jsons.push({ name: n, text: strFromU8(b) });
  } else jsons.push({ name, text: new TextDecoder().decode(bytes) });
  const chats: Imported[] = [];
  const formats = new Set<string>();
  let skipped = 0;
  for (const j of jsons) {
    let data: unknown;
    try { data = JSON.parse(j.text.replace(/^\uFEFF/, "")); } catch { skipped++; continue; }
    const d = detect(data);
    if (!d) { skipped++; continue; }
    formats.add(d.format);
    chats.push(...d.chats);
  }
  return { chats, format: [...formats].join(", ") || "unknown", skipped };
}
