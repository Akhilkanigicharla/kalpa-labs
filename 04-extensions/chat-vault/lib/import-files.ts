// One dropped file (zip, tgz, json, csv or html) into chats, with a plain account of what was inside: which AI it came
// from, which files were passed over and why, and a fixable hint when the file is not the one we need. Zips are read
// through their table of contents (lib/zip-stream.ts): pictures and other media are counted, never unpacked.
import { strFromU8, unzipSync } from "fflate";
import type { Imported } from "./import-base";
import { isObj } from "./import-base";
import { copilot, csvRows, geminiHtml } from "./import-takeout";
import { detect, OTHER_GOOGLE } from "./importers";
import { readTgz } from "./tar-stream";
import { type Entry, fromBytes, kindOf, listEntries, readEntry, type Source } from "./zip-stream";

/** Something about a file the person can act on; the import screen turns each into one plain sentence. */
export type Hint = "claude-manifest" | "archive-browser" | "account-file" | "chatgpt-viewer" | "no-gemini" | "media-only"
  | "encrypted" | "damaged" | "too-big" | "not-export" | "other-google" | "split-chatgpt";
export interface FileReport {
  file: string; formats: string[]; format: string; chats: Imported[];
  /** Files inside that could not be read as chats, each with the reason. */
  skippedFiles: { name: string; why: string }[]; skipped: number;
  /** Pictures, audio, PDFs and the like inside a zip: counted, not unpacked. */
  media: number; hints: Hint[];
}
export type Progress = (done: number, total: number) => void;

/** Files in the export zips that hold no chats (ChatGPT, Claude, Perplexity, DeepSeek account and settings files). */
const NOT_CHATS = /(?:^|\/)(?:user|users|user_settings|message_feedback|shared_conversations|projects|memories|model_comparisons|export_manifest|account|search_history|saved_items|conversation_templates)\.json$|prod-mc-[^/]*\.json$|user-data[^/]*\.xlsx$/i;
const MEDIA = /\.(?:png|jpe?g|gif|webp|heic|heif|bmp|svg|avif|tiff?|mp4|mov|webm|mkv|mp3|m4a|wav|ogg|opus|aac|flac|pdf|docx?|xlsx?|pptx?|odt|ods|txt|md|zip|rtf|epub|ico)$/i;
export const MAX_TEXT = 512 * 1024 * 1024;   // one json or html file inside: past this a browser tab cannot read it as text
export type Kind = "chat" | "html" | "media" | "account" | "viewer" | "index" | "other";

/** What a file inside an export is, from its path alone (so unwanted files are never read). */
export function classify(path: string): Kind {
  const p = path.replace(/\\/g, "/"), base = p.split("/").pop()!.toLowerCase();
  if (!base || p.endsWith("/") || /(?:^|\/)__MACOSX\//.test(p) || base.startsWith("._")) return "other";
  if (base === "archive_browser.html") return "index";
  if (NOT_CHATS.test(p)) return "account";
  if (/\.(?:json|csv)$/.test(base)) return "chat";
  if (/\.html?$/.test(base)) {
    if (base === "chat.html" || (base === "index.html" && !/gemini|bard/i.test(p))) return "viewer";
    return /gemini|bard/i.test(p) ? "html" : "other";   // Google translates folder names but not the product's name
  }
  return MEDIA.test(base) ? "media" : "other";
}

export const emptyReport = (file: string): FileReport => ({ file, formats: [], format: "unknown", chats: [], skippedFiles: [], skipped: 0, media: 0, hints: [] });
const add = (r: FileReport, h: Hint) => { if (!r.hints.includes(h)) r.hints.push(h); };
const skip = (r: FileReport, name: string, why: string) => { r.skippedFiles.push({ name, why }); r.skipped++; };

/** One text file into chats (or a hint). `alone`: the person dropped this file by itself, not inside a zip. */
export function readText(r: FileReport, name: string, raw: string, alone: boolean) {
  const text = raw.replace(/^\uFEFF/, "");
  const kind = classify(name);
  if (kind === "index") { add(r, "archive-browser"); return; }
  if (kind === "viewer") { if (alone) add(r, "chatgpt-viewer"); return; }
  if (kind === "account") { if (alone) add(r, "account-file"); return; }
  if (/^\s*</.test(text)) {
    const got = /Gemini|Bard/.test(text) ? geminiHtml(text) : [];
    if (got.length) { r.formats.push("Gemini (Google Takeout)"); r.chats.push(...got); }
    else if (/takeout|archive_browser/i.test(text.slice(0, 4000)) && /archive/i.test(name)) add(r, "archive-browser");
    else skip(r, name, "a web page with no AI chats in it");
    return;
  }
  if (/\.csv$/i.test(name) || /^(?:Conversation,Time,Author,Message|Author,ChatName,)/i.test(text)) {
    const rows = csvRows(text);
    const got = rows.length > 1 && rows[0]!.some((c) => /^(conversation|chatname)$/i.test(c.trim())) ? copilot(rows) : [];
    if (got.length) { r.formats.push("Copilot"); r.chats.push(...got); } else skip(r, name, "a table, but not Copilot's activity history");
    return;
  }
  let data: unknown;
  try { data = JSON.parse(text); } catch { skip(r, name, "not readable (cut short or damaged?)"); return; }
  if (isObj(data) && Array.isArray(data.data_files)) { add(r, "claude-manifest"); return; }   // Claude's list of download links
  if (isObj(data) && isObj(data.logical_files)) return;                                       // ChatGPT's list of its own files
  const d = detect(data);
  if (!d) { skip(r, name, "not a chat export we know"); return; }
  if (d.format === OTHER_GOOGLE) { add(r, "other-google"); return; }
  r.formats.push(d.format);
  r.chats.push(...d.chats);
  if (d.format === "ChatGPT" && /conversations-\d+\.json$/i.test(name)) add(r, "split-chatgpt");
}

/** After every file inside was read: the hints that depend on the whole zip. */
function finish(r: FileReport, takeout: boolean): FileReport {
  r.formats = [...new Set(r.formats)];
  r.format = r.formats.join(", ") || "unknown";
  if (r.chats.length) { r.hints = r.hints.filter((h) => h !== "archive-browser" && h !== "other-google"); return r; }
  if (takeout && !r.hints.includes("archive-browser")) add(r, r.media ? "media-only" : "no-gemini");
  else if (r.media && !r.hints.length) add(r, "media-only");
  if (!r.hints.length && !r.skipped) add(r, "not-export");
  return r;
}

/** The same, all in memory and at once: for tests and small files. Zips: only json, csv and Gemini pages are unpacked. */
export function importFile(name: string, bytes: Uint8Array): FileReport {
  const r = emptyReport(name);
  if (kindOf(bytes) !== "zip") { readText(r, name, new TextDecoder().decode(bytes), true); return finish(r, false); }
  let takeout = false;
  const got = unzipSync(bytes, { filter: (f) => {
    const k = classify(f.name);
    takeout ||= /^Takeout\b/i.test(f.name);
    if (k === "media") r.media++;
    return (k === "chat" || k === "html" || k === "index") && f.originalSize < MAX_TEXT;
  } });
  for (const [n, b] of Object.entries(got)) readText(r, n, strFromU8(b), false);
  return finish(r, takeout);
}

/** A file from the person's computer, read piece by piece so big exports never freeze the page. */
export async function importSource(name: string, src: Source, onProgress?: Progress): Promise<FileReport> {
  const r = emptyReport(name);
  const kind = kindOf(await src.read(0, 4));
  if (kind === "gzip") {
    let takeout = false;
    const { files, names } = await readTgz(src, (n, size) => {
      const k = classify(n);
      takeout ||= /^Takeout\b/i.test(n);
      if (k === "media") r.media++;
      return (k === "chat" || k === "html" || k === "index") && size < MAX_TEXT;
    }, (n) => onProgress?.(n, src.size));
    for (const f of files) readText(r, f.name, new TextDecoder().decode(f.bytes), false);
    if (!names.length) add(r, "damaged");
    return finish(r, takeout);
  }
  if (kind !== "zip") {
    if (src.size > MAX_TEXT) { add(r, "too-big"); return r; }
    readText(r, name, new TextDecoder().decode(await src.read(0, src.size)), true);
    onProgress?.(src.size, src.size);
    return finish(r, false);
  }
  let entries: Entry[];
  try { entries = await listEntries(src); } catch { add(r, "damaged"); return r; }
  const takeout = entries.some((e) => /^Takeout\b/i.test(e.name));
  const wanted = entries.filter((e) => {
    const k = classify(e.name);
    if (k === "media") r.media++;
    if ((k === "chat" || k === "html") && e.size >= MAX_TEXT) { skip(r, e.name, "too big to read in a browser tab"); return false; }
    return k === "chat" || k === "html" || k === "index";
  });
  const total = wanted.reduce((n, e) => n + e.compSize, 0) || 1;
  let before = 0;
  for (const e of wanted) {
    try {
      const bytes = await readEntry(src, e, (n) => onProgress?.(before + n, total));
      readText(r, e.name, new TextDecoder().decode(bytes), false);
    } catch (err) {
      if ((err as Error).message === "encrypted") add(r, "encrypted"); else skip(r, e.name, "couldn't be unpacked (damaged?)");
    }
    before += e.compSize;
    onProgress?.(before, total);
  }
  return finish(r, takeout);
}

/** importSource for bytes already in memory (tests). */
export const importBytes = (name: string, bytes: Uint8Array, onProgress?: Progress) => importSource(name, fromBytes(bytes), onProgress);
