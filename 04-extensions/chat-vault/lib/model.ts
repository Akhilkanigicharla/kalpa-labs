// The shapes the vault stores. Everything stays in this browser (IndexedDB), nothing is sent anywhere.

export type SiteId = "chatgpt" | "claude" | "gemini" | "deepseek" | "grok" | "perplexity" | "copilot";
export type Role = "user" | "assistant";
/** history = only the title and link, found in this browser's own history (no page was read). */
export type Source = "page" | "import" | "demo" | "history";

export interface Code { lang: string; code: string }
/** Things inside an answer that are not plain text: Claude artifacts, ChatGPT canvas, images, cited sources (feature 5). */
export interface Part { kind: "artifact" | "canvas" | "image" | "citation"; title?: string; text?: string; lang?: string; url?: string }
export interface Msg {
  /** Stable within a chat: a hash of role + text, so saving the same chat twice never doubles a message. */
  key: string;
  role: Role;
  /** Markdown text (code blocks kept as fenced blocks). */
  text: string;
  code: Code[];
  /** When the message was written, if the site or export says (ms UTC). */
  ts?: number;
  starred?: boolean;
  /** Artifacts, canvas, images and sources kept with the answer (feature 5). */
  parts?: Part[];
  /** Earlier answers this one replaced when the person regenerated it (feature 13), oldest first. */
  versions?: { text: string; at: number }[];
}
export interface Chat {
  /** `${site}:${siteChatId}` */
  id: string;
  site: SiteId;
  siteChatId: string;
  title: string;
  url: string;
  createdAt: number;
  updatedAt: number;
  savedAt: number;
  source: Source;
  folderId: string | null;
  tags: string[];
  pinned: boolean;
  messages: Msg[];
  /** Short summary made on this computer (feature 9). */
  summary?: string;
  /** When the person last opened it in the vault (feature 2: "hide chats I've seen"). */
  seenAt?: number;
  /** Private folder lock (feature 12): title, messages, tags and summary sealed with the folder's passphrase
   *  (AES-256-GCM). While sealed, the plain fields hold nothing private ("Locked chat", no messages, no tags). */
  sealed?: string;
}
export interface Folder {
  id: string; name: string; createdAt: number;
  /** Nested folders (feature 3). null or missing = top level. */
  parentId?: string | null;
  /** Private folder lock (feature 12): chats inside are sealed with a passphrase only the person knows. */
  lock?: { salt: string; iter: number; check: string };
}
/** A smart folder is a saved search (feature 3). */
export interface SavedSearch { id: string; name: string; query: string; createdAt: number; pinned?: boolean }
/** One flashcard (feature 15). */
export interface Card { id: string; chatId: string; msgKey: string; front: string; back: string; createdAt: number; due: number; interval: number; ease: number; reps: number }
export interface Prompt { id: string; title: string; text: string; createdAt: number; usedAt?: number }

export const SITE_NAMES: Record<SiteId, string> = {
  chatgpt: "ChatGPT", claude: "Claude", gemini: "Gemini", deepseek: "DeepSeek", grok: "Grok", perplexity: "Perplexity", copilot: "Copilot",
};
export const SITE_IDS = Object.keys(SITE_NAMES) as SiteId[];

/** FNV-1a 32-bit, as 8 hex characters. Not for security: only to recognise the same message again. */
export function hash(s: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return (h >>> 0).toString(16).padStart(8, "0");
}
export const msgKey = (role: Role, text: string) => `${role[0]}${hash(text.trim().replace(/\s+/g, " "))}`;

/** Fenced code blocks inside markdown text: ```lang\ncode\n``` */
export function codeFrom(text: string): Code[] {
  const out: Code[] = [];
  const re = /```([^\n`]*)\n([\s\S]*?)```/g;
  for (let m = re.exec(text); m; m = re.exec(text)) {
    const code = (m[2] ?? "").replace(/\n$/, "");
    if (code.trim()) out.push({ lang: ((m[1] ?? "").trim().split(/\s+/)[0] || "text").toLowerCase().slice(0, 24), code });
  }
  return out;
}

export function makeMsg(role: Role, text: string, ts?: number): Msg {
  const t = text.replace(/\r\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim();
  return { key: msgKey(role, t), role, text: t, code: codeFrom(t), ...(ts ? { ts } : {}) };
}

/**
 * Saving the same chat again: the newest page is the truth for order and text, but nothing the person saved earlier is
 * lost. Sites that only keep the visible part of a long chat in the page (Gemini, DeepSeek, Grok) can give us a part;
 * so older messages missing from the new save are kept in front, stars are kept by key, and duplicates are dropped.
 */
export function mergeMessages(old: Msg[], fresh: Msg[], now = Date.now()): Msg[] {
  if (!old.length) return fresh;
  if (!fresh.length) return old;
  const stars = new Set(old.filter((m) => m.starred).map((m) => m.key));
  const freshKeys = new Set(fresh.map((m) => m.key));
  // Regenerated answers (feature 13): an old answer to the same question that the page no longer shows becomes an
  // earlier version of the new answer, instead of being lost or piling up at the end.
  const oldByKey = new Map(old.map((m) => [m.key, m]));
  const versions = new Map<string, { text: string; at: number }[]>();
  const superseded = new Set<string>();
  const freshAfter = new Map<string, Msg>();   // question key -> the answer that follows it now
  fresh.forEach((m, i) => { const nx = fresh[i + 1]; if (m.role === "user" && nx?.role === "assistant") freshAfter.set(m.key, nx); });
  old.forEach((m, j) => {
    const q = old[j - 1];
    if (m.role !== "assistant" || q?.role !== "user" || freshKeys.has(m.key)) return;
    const now2 = freshAfter.get(q.key);
    if (!now2 || now2.key === m.key) return;
    const list = versions.get(now2.key) ?? [];
    list.push(...(m.versions ?? []), { text: m.text, at: m.ts ?? now });
    versions.set(now2.key, list);
    superseded.add(m.key);
    if (m.starred) stars.add(now2.key);   // a starred answer keeps its star on the new version
  });
  const firstFresh = old.findIndex((m) => freshKeys.has(m.key));
  let merged: Msg[];
  if (firstFresh === -1) {
    // no overlap: the fresh part is newer (the site only showed the end), so the old ones go first
    merged = [...old, ...fresh];
  } else {
    const before = old.slice(0, firstFresh).filter((m) => !freshKeys.has(m.key));
    const after = old.slice(firstFresh).filter((m) => !freshKeys.has(m.key) && !superseded.has(m.key));
    merged = [...before, ...fresh, ...after];
  }
  const seen = new Set<string>();
  return merged.filter((m) => { if (seen.has(m.key)) return false; seen.add(m.key); return true; }).map((m) => {
    const carried = [...(oldByKey.get(m.key)?.versions ?? []), ...(m.versions ?? []), ...(versions.get(m.key) ?? [])];
    const uniq = carried.filter((v, i) => v.text !== m.text && carried.findIndex((x) => x.text === v.text) === i).slice(-10);
    const out = stars.has(m.key) ? { ...m, starred: true } : m;
    return uniq.length ? { ...out, versions: uniq } : out;
  });
}

export const firstLine = (s: string, n = 80) => {
  const t = s.replace(/```[\s\S]*?```/g, " ").replace(/[#*_>`[\]]/g, "").replace(/\s+/g, " ").trim();
  return t.length > n ? `${t.slice(0, n - 1).trimEnd()}…` : t;
};

/** "#work #250731 Q3 plan" → title "Q3 plan", tags ["work"]. People tag chats in the AI site's own title; numbers-only
 *  tags (often dates) are dropped from the title but not kept as tags. (Idea from revivalstack/ai-chat-exporter, MIT.) */
export function titleTags(raw: string): { title: string; tags: string[] } {
  const tags: string[] = [];
  const title = (raw || "").replace(/(^|\s)#([\p{L}\p{N}_-]{1,30})(?=\s|$)/gu, (_m, _sp, t: string) => {
    const tag = t.toLowerCase();
    if (!/^\d+$/.test(tag) && !tags.includes(tag)) tags.push(tag);
    return " ";
  }).replace(/\s+/g, " ").trim();
  return title ? { title, tags: tags.slice(0, 10) } : { title: (raw || "").trim(), tags: [] };
}
