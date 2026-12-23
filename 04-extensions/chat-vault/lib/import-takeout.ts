// Google Takeout (Gemini) and Microsoft Copilot exports. Neither says reliably which chat a message belonged to, so turns
// are grouped by the chat's link where the file gives one, otherwise by sitting. Formats checked 23 Dec 2026 (CLAIMS-AUDIT.md);
// Gemini field names re-checked the same day against two open-source Takeout readers (named at gemini() below).
import { done, htmlToText, type Imported, isObj, type J, str, toMs } from "./import-base";
import { hash, makeMsg, type Msg } from "./model";

/** One Gemini prompt and answer from Google Takeout, before it is put into a chat. `follow` = a Canvas made by the turn
 *  before it (Takeout gives Canvas entries no chat link; they come right after the prompt that made them). */
interface Turn { ts: number; prompt: string; answer: string; id: string; files: string[]; follow?: boolean }
const GEMINI_ID = /gemini\.google\.com\/(?:u\/\d+\/)?(?:app\/(?:c\/)?|gem\/[^/]+\/)([A-Za-z0-9_-]{4,})/;
const IMAGE = /\.(?:png|jpe?g|gif|webp|heic|heif|bmp|svg|avif)$/i;
/** "1 image: a.jpg" / "2 files: a.pdf, b.txt": what was attached, kept as a short note (the files stay in the zip). */
export function filesNote(files: string[]): string {
  if (!files.length) return "";
  const imgs = files.filter((f) => IMAGE.test(f)), other = files.filter((f) => !IMAGE.test(f));
  const say = (list: string[], w: string) => list.length ? `${list.length} ${w}${list.length === 1 ? "" : "s"}: ${list.slice(0, 5).join(", ")}${list.length > 5 ? ", …" : ""}` : "";
  return `(${[say(imgs, "image"), say(other, "file")].filter(Boolean).join("; ")})`;
}
function turnMsg(t: Turn): Msg {
  const note = filesNote(t.files);
  const m = makeMsg("user", [t.prompt, note].filter(Boolean).join("\n\n"), t.ts);
  return t.files.length ? { ...m, parts: t.files.slice(0, 20).map((f) => ({ kind: "image" as const, title: f })).filter((p) => IMAGE.test(p.title)) } : m;
}
/** Turns into chats: by the chat's own id where the export gives its link; otherwise by sitting (turns less than 30 minutes apart),
 *  and those chats link to the Gemini app, because Google's file does not say which chat a turn belonged to. */
function geminiChats(turns: Turn[]): Imported[] {
  const groups = new Map<string, { title: string; msgs: Msg[]; ts: number[]; linked: boolean }>();
  let sitting = "", last = 0, prev = "";
  for (const t of [...turns].sort((a, b) => a.ts - b.ts)) {
    let key = t.id;
    if (!key && t.follow && prev) key = prev;
    if (!key) {
      if (!sitting || t.ts - last > 30 * 60e3 || !t.ts) sitting = `t${hash(`${t.ts}|${t.prompt}`)}`;
      key = sitting; last = t.ts;
    }
    prev = key;
    const g = groups.get(key) ?? { title: "", msgs: [], ts: [], linked: !!t.id };
    if (!t.follow) g.title ||= t.prompt.split("\n")[0]!.slice(0, 80);
    if (t.follow) g.msgs.push(makeMsg("assistant", `**Canvas: ${t.prompt}**\n\n${t.answer.replace(/^#+\s*(.*)\n/, (m, head: string) => (head.trim() === t.prompt.trim() ? "" : m))}`.trim(), t.ts));
    else {
      g.msgs.push(turnMsg(t));
      if (t.answer) g.msgs.push(makeMsg("assistant", t.answer, t.ts));
    }
    if (t.ts) g.ts.push(t.ts);
    groups.set(key, g);
  }
  return [...groups].map(([id, g]) => done("gemini", id, g.title, g.linked ? `https://gemini.google.com/app/${id}` : "https://gemini.google.com/app", g.msgs,
    g.ts.length ? Math.min(...g.ts) : 0, g.ts.length ? Math.max(...g.ts) : 0)).filter((x): x is Imported => !!x);
}
const PROMPT_VERB = /^(?:Prompted|Asked|Said|Wrote)\s+/;
const CANVAS = /^Created Gemini Canvas titled\s+/;
const NOT_A_PROMPT = /^(?:Gave feedback|Selected|Deleted|Shared|Used|Created|Canceled|Cancelled|Viewed|Searched|Visited)\b|^(?:Gemini Apps|Used Gemini)$/;
/** A My Activity record that belongs to Gemini (or its old name, Bard). Google translates the header ("Applications
 *  Gemini", "Gemini-Apps"...) but keeps the product's name, so the name is what we look for. */
export const isGeminiRecord = (r: J) => /gemini|bard/i.test(str(r.header)) || (Array.isArray(r.products) && r.products.some((p) => /gemini|bard/i.test(String(p)))) || /gemini\.google\.com/.test(str(r.titleUrl));
const strs = (v: unknown): string[] => (Array.isArray(v) ? v.flatMap((x) => (typeof x === "string" ? [x] : isObj(x) && typeof x.name === "string" ? [x.name] : [])) : typeof v === "string" && v ? [v] : []);

/** Gemini via Google Takeout, JSON (My Activity › Gemini Apps › MyActivity.json): one record per prompt, newest first.
 *  Fields (checked against matthewmcneill/gemini-takeout-viewer and EfeTunc/memferry, Dec 2026): title "Prompted …",
 *  time, titleUrl or details[].url with the chat link, safeHtmlItem[].html (the answer), attachedFiles[] and imageFile
 *  (names of files in the same folder), subtitles[] (older answers, Canvas text); some exports use details Request/Response. */
export function gemini(list: J[]): Imported[] {
  const turns: Turn[] = [];
  for (const r of list.filter(isGeminiRecord)) {
    const title = str(r.title).trim();
    const urls = [str(r.titleUrl), ...[r.details, r.subtitles].flatMap((a) => (Array.isArray(a) ? a.filter(isObj).map((d) => str(d.url)) : []))];
    const id = urls.map((u) => u.match(GEMINI_ID)?.[1]).find(Boolean) ?? "";
    const pairs = (Array.isArray(r.details) ? r.details : []).filter(isObj);
    const asked = str(pairs.find((d) => /^(?:request|prompt)$/i.test(str(d.name)))?.value);
    const said = str(pairs.find((d) => /^(?:response|answer)$/i.test(str(d.name)))?.value);
    const html = (Array.isArray(r.safeHtmlItem) ? r.safeHtmlItem : []).filter(isObj).map((x) => htmlToText(str(x.html))).join("\n\n");
    const subs = (Array.isArray(r.subtitles) ? r.subtitles : []).filter(isObj).map((x) => str(x.name));
    const answer = said || html || subs.filter((t) => /^Gemini said:/i.test(t)).map((t) => t.replace(/^Gemini said:\s*/i, "")).join("\n\n");
    const files = [...strs(r.attachedFiles), ...strs(r.imageFile)];
    const ts = toMs(r.time);
    if (CANVAS.test(title)) { turns.push({ ts, prompt: title.replace(CANVAS, ""), answer: subs.join("\n\n"), id, files: [], follow: true }); continue; }
    if (!asked && (!title || NOT_A_PROMPT.test(title))) continue;
    if (!asked && !PROMPT_VERB.test(title) && !answer && !files.length) continue;   // another language's non-prompt line
    turns.push({ ts, prompt: asked || title.replace(PROMPT_VERB, "").trim(), answer, id, files });
  }
  return geminiChats(turns.filter((t) => t.prompt || t.files.length));
}

/** Gemini via Google Takeout, HTML (Takeout's default format): the same records as boxes on a web page. */
export function geminiHtml(html: string): Imported[] {
  const turns: Turn[] = [];
  for (const box of html.split(/<div class="outer-cell/).slice(1)) {
    const header = htmlToText(box.match(/header-cell[^>]*>([\s\S]*?)<\/div>/)?.[1] ?? "");
    if (!/Gemini|Bard/i.test(header)) continue;
    const body = box.match(/content-cell mdl-cell mdl-cell--6-col mdl-typography--body-1">([\s\S]*?)<\/div><div class="content-cell/)?.[1] ?? "";
    const cut = body.search(/<(?:p|pre|ul|ol|h\d|blockquote|table|div)[\s>]/i);
    const head = cut >= 0 ? body.slice(0, cut) : body;
    const files = [...head.matchAll(/<a href="([^"#:?]+\.[A-Za-z0-9]{2,5})"/g)].map((m) => decodeURIComponent(m[1]!).split("/").pop()!);   // the stored file's name, as MyActivity.json gives it
    const lines = head.split(/<br\s*\/?>/i).map((l) => htmlToText(l).replace(/[\u00a0\u202f]/g, " ").trim()).filter(Boolean);
    const at = lines.findIndex((l) => /\b\d{4},? \d{1,2}:\d{2}/.test(l) || /\d{1,2}:\d{2}:\d{2}/.test(l));
    const when = at >= 0 ? lines[at]! : "";
    const promptLines = (at >= 0 ? lines.slice(0, at) : lines).filter((l) => !/^(?:Attached \d+ files?\.?|\d+ generated images?\.?|-\s.*)$/i.test(l) && !files.includes(l));
    const prompt = promptLines.join("\n").replace(PROMPT_VERB, "").trim();
    if ((!prompt && !files.length) || NOT_A_PROMPT.test(promptLines[0] ?? "")) continue;
    const rest = (cut >= 0 ? body.slice(cut) : "").replace(/<img[^>]*>/gi, "");
    const id = box.match(GEMINI_ID)?.[1] ?? "";
    turns.push({ ts: toMs(when.replace(/\s(?:PST|PDT)$/, (z) => (z.trim() === "PST" ? " GMT-0800" : " GMT-0700"))), prompt, answer: htmlToText(rest.replace(/<li[^>]*>/gi, "<li>- ")), id, files });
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
export function copilot(rows: string[][]): Imported[] {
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
