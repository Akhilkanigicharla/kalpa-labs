// Save everything (feature 5): what sits inside an answer besides its text: Claude artifacts, ChatGPT canvas documents,
// images and the sources an answer cites. Read from the page only; nothing is fetched. Images and links are kept as
// addresses (https only), never downloaded.
import type { Part } from "./model";

export const MAX_PARTS = 40;
export const MAX_PART_TEXT = 200_000;
const KINDS = new Set(["artifact", "canvas", "image", "citation"]);
const clip = (s: string | null | undefined, n: number) => (s ?? "").replace(/\s+/g, " ").trim().slice(0, n);
const httpsUrl = (u: string | null | undefined): string | undefined => {
  try { const x = new URL(u ?? ""); return x.protocol === "https:" ? x.href.slice(0, 2000) : undefined; } catch { return undefined; }
};

/** Images and cited sources inside one message element. `host` is the AI site's own host (its own links are not sources). */
export function partsIn(el: Element, host: string, role: "user" | "assistant"): Part[] {
  const out: Part[] = [];
  const seen = new Set<string>();
  for (const img of Array.from(el.querySelectorAll("img"))) {
    const w = Number(img.getAttribute("width") ?? 0), hgt = Number(img.getAttribute("height") ?? 0);
    if ((w && w < 40) || (hgt && hgt < 40) || img.closest("a[href]")) continue;   // icons, avatars and site favicons in source chips
    const src = img.getAttribute("src") ?? "";
    const url = httpsUrl(src);
    const key = url ?? src.slice(0, 40);
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ kind: "image", title: clip(img.getAttribute("alt"), 200) || "Image", ...(url ? { url } : { text: "Made in the chat; not kept (only web images are kept, as links)" }) });
  }
  if (role === "assistant") {
    for (const a of Array.from(el.querySelectorAll("a[href]"))) {
      const url = httpsUrl(a.getAttribute("href"));
      if (!url) continue;
      const h = new URL(url).host;
      if (h === host || h.endsWith(`.${host}`) || seen.has(url)) continue;
      seen.add(url);
      const title = clip(a.getAttribute("aria-label") || a.getAttribute("title") || a.textContent, 200) || h;
      out.push({ kind: "citation", title: /^\[?\d+\]?$/.test(title) ? h : title, url });
      if (out.filter((p) => p.kind === "citation").length >= 30) break;
    }
  }
  return out.slice(0, MAX_PARTS);
}

/** Keeps only well-formed parts (used when a save arrives from a page: never trust its shape). */
export function cleanParts(x: unknown): Part[] | undefined {
  if (!Array.isArray(x)) return undefined;
  const out: Part[] = [];
  for (const p of x.slice(0, MAX_PARTS)) {
    if (!p || typeof p !== "object" || !KINDS.has((p as Part).kind)) continue;
    const q = p as Part;
    const part: Part = { kind: q.kind };
    if (typeof q.title === "string") part.title = q.title.slice(0, 300);
    if (typeof q.text === "string") part.text = q.text.slice(0, MAX_PART_TEXT);
    if (typeof q.lang === "string") part.lang = q.lang.slice(0, 24);
    if (typeof q.url === "string") { const u = httpsUrl(q.url); if (u) part.url = u; }
    if (part.title || part.text || part.url) out.push(part);
  }
  return out.length ? out : undefined;
}

/** Markdown for the parts of one message (export, Obsidian). */
export function partsToMarkdown(parts: Part[] | undefined): string {
  if (!parts?.length) return "";
  const out: string[] = [];
  for (const p of parts.filter((x) => x.kind === "artifact" || x.kind === "canvas")) {
    out.push(`**${p.kind === "canvas" ? "Canvas" : "Artifact"}: ${p.title ?? "untitled"}**`);
    if (p.text) out.push(`\`\`\`${p.lang ?? ""}\n${p.text}\n\`\`\``);
  }
  const imgs = parts.filter((x) => x.kind === "image" && x.url);
  if (imgs.length) out.push(...imgs.map((p) => `![${(p.title ?? "image").replace(/[[\]]/g, "")}](${p.url})`));
  const src = parts.filter((x) => x.kind === "citation");
  if (src.length) out.push("Sources:", ...src.map((p, i) => `${i + 1}. [${(p.title ?? p.url ?? "").replace(/[[\]]/g, "")}](${p.url})`));
  return out.join("\n\n");
}
