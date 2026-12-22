// Exports made on this computer: no server ever sees a chat (ChatGPT Exporter, a rival, makes its PDFs on its own server).
import { BRAND } from "./brand";
import { partsToMarkdown } from "./parts";
import { strToU8, zipSync } from "fflate";
import { type Chat, type Folder, SITE_NAMES } from "./model";

const iso = (t: number) => new Date(t).toISOString();
const day = (t: number) => iso(t).slice(0, 10);
/** A file name every system accepts (Windows, macOS, Android), at most 80 characters. */
export function safeName(s: string): string {
  const n = s.normalize("NFKC").replace(/[\\/:*?"<>|]/g, " ").replace(/\p{Cc}/gu, " ").replace(/\s+/g, " ").replace(/^[.\s]+|[.\s]+$/g, "").slice(0, 80).trim();
  return /^(con|prn|aux|nul|com\d|lpt\d)$/i.test(n) || !n ? `chat ${n}`.trim() : n;
}
const yamlStr = (s: string) => JSON.stringify(s);   // a JSON string is a valid YAML double-quoted string

/** Markdown with front-matter, ready for Obsidian, Logseq or any notes app. */
export function chatToMarkdown(c: Chat, folder?: Folder | null): string {
  const who = SITE_NAMES[c.site];
  const head = [
    "---",
    `title: ${yamlStr(c.title)}`,
    `site: ${who}`,
    c.url ? `url: ${yamlStr(c.url)}` : null,
    `created: ${iso(c.createdAt)}`,
    `updated: ${iso(c.updatedAt)}`,
    folder ? `folder: ${yamlStr(folder.name)}` : null,
    c.tags.length ? `tags: [${c.tags.map(yamlStr).join(", ")}]` : null,
    `source: ${BRAND.name}`,
    "---",
    "",
    `# ${c.title}`,
    "",
  ].filter((l) => l !== null);
  const body = c.messages.map((m) => `## ${m.role === "user" ? "You" : who}${m.starred ? " ⭐" : ""}\n\n${m.text}\n${m.parts?.length ? `\n${partsToMarkdown(m.parts)}\n` : ""}`);
  return `${head.join("\n")}\n${body.join("\n")}`;
}

export const chatToJson = (c: Chat) => JSON.stringify({ title: c.title, site: c.site, url: c.url, created: iso(c.createdAt), updated: iso(c.updatedAt), tags: c.tags, messages: c.messages.map((m) => ({ role: m.role, text: m.text, ...(m.ts ? { time: iso(m.ts) } : {}), ...(m.starred ? { starred: true } : {}) })) }, null, 2);

const esc = (s: string) => s.replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch] as string);
/** Small safe Markdown → HTML for the printable page: code, headings, lists, bold, italics, links (http/https only). */
export function mdToHtml(md: string): string {
  const parts = md.split(/(```[^\n]*\n[\s\S]*?\n?```)/g);
  return parts.map((p, i) => {
    if (i % 2) {
      const m = /^```([^\n]*)\n([\s\S]*?)\n?```$/.exec(p);
      return `<pre><code${m?.[1] ? ` data-lang="${esc(m[1].trim())}"` : ""}>${esc(m?.[2] ?? p)}</code></pre>`;
    }
    return p.split(/\n{2,}/).map((block) => {
      const b = block.trim();
      if (!b) return "";
      const inline = (t: string) => esc(t)
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
        .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" rel="noopener noreferrer">$1</a>');
      const h = /^(#{1,6})\s+(.*)$/.exec(b);
      if (h && !b.includes("\n")) return `<h${Math.min(6, h[1]!.length + 1)}>${inline(h[2]!)}</h${Math.min(6, h[1]!.length + 1)}>`;
      if (/^([-*]|\d+\.)\s/.test(b)) {
        const ordered = /^\d+\./.test(b);
        const items = b.split(/\n(?=\s*(?:[-*]|\d+\.)\s)/).map((li) => `<li>${inline(li.replace(/^\s*(?:[-*]|\d+\.)\s+/, ""))}</li>`).join("");
        return ordered ? `<ol>${items}</ol>` : `<ul>${items}</ul>`;
      }
      if (/^>\s?/.test(b)) return `<blockquote>${inline(b.replace(/^>\s?/gm, ""))}</blockquote>`;
      return `<p>${inline(b).replace(/\n/g, "<br>")}</p>`;
    }).join("\n");
  }).join("\n");
}

/** A printable page: the person chooses "Save as PDF" in Chrome's print window, so the PDF is made on their computer. */
export function chatToHtml(c: Chat): string {
  const who = SITE_NAMES[c.site];
  const msgs = c.messages.map((m) => `<section class="${m.role}"><h2>${m.role === "user" ? "You" : esc(who)}${m.starred ? " ⭐" : ""}</h2>${mdToHtml(m.text)}</section>`).join("\n");
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${esc(c.title)}</title>
<style>body{font:15px/1.6 system-ui,sans-serif;max-width:760px;margin:32px auto;padding:0 20px;color:#1E2A1F}h1{font-size:26px;margin:0 0 4px}.meta{color:#5A6152;margin:0 0 24px}
section{border-top:1px solid #DCD5C3;padding:12px 0}section.user{background:#F2EEE3;border-radius:10px;padding:12px 16px;border:0;margin:12px 0}h2{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:#5A6152;margin:0 0 6px}
pre{background:#16231A;color:#ECE7D8;padding:12px;border-radius:8px;overflow:auto;white-space:pre-wrap;font:13px/1.5 ui-monospace,Menlo,monospace}code{font-family:ui-monospace,Menlo,monospace}p code{background:#E9E3D3;padding:1px 4px;border-radius:4px}
@media print{body{margin:0}pre{white-space:pre-wrap;break-inside:avoid}}</style></head><body>
<h1>${esc(c.title)}</h1><p class="meta">${esc(who)} · ${day(c.createdAt)}${c.url ? ` · <a href="${esc(c.url)}">open original</a>` : ""}</p>
${msgs}</body></html>`;
}

/** Everything as a zip of Markdown files: one folder per vault folder, one file per chat (Obsidian/Notes ready). */
export function vaultZip(chats: Chat[], folders: Folder[]): Uint8Array {
  const byId = new Map(folders.map((f) => [f.id, f]));
  const files: Record<string, Uint8Array> = {};
  const used = new Set<string>();
  for (const c of chats) {
    const f = c.folderId ? byId.get(c.folderId) : null;
    const dir = f ? safeName(f.name) : "No folder";
    let path = `${BRAND.name}/${dir}/${day(c.createdAt)} ${safeName(c.title)} (${SITE_NAMES[c.site]}).md`;
    for (let n = 2; used.has(path.toLowerCase()); n++) path = path.replace(/( \d+)?\.md$/, ` ${n}.md`);
    used.add(path.toLowerCase());
    files[path] = strToU8(chatToMarkdown(c, f));
  }
  files[`${BRAND.name}/README.md`] = strToU8(`# ${BRAND.name} export\n\nMade ${iso(Date.now())} on your own computer. ${chats.length} chats.\nEach file is Markdown with front-matter (title, site, url, dates, tags).\n`);
  return zipSync(files, { level: 6 });
}
