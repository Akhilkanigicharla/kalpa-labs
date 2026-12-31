// How each AI site shows a chat, read only from the page the person is looking at (no private APIs, no extra requests).
// Selectors are facts gathered 19 Dec 2026 from recently updated open-source exporters (research/site-selectors-2026-12-19.md):
// newest markup first, older markup as a fallback, because sites change their pages often (the top complaint about rivals).
import { toMarkdown } from "./md";
import { makeMsg, type Msg, type Part, type Role, type SiteId, titleTags } from "./model";
import { MAX_PARTS, MAX_PART_TEXT, partsIn } from "./parts";

export interface Turn { role: Role; el: Element; parts?: Part[] }
export interface SiteDef {
  id: SiteId;
  hosts: string[];
  /** The chat's id from the page address, or null on a page that is not a saved chat (new chat, settings…). */
  chatId(url: URL): string | null;
  title(doc: Document): string;
  turns(doc: Document): Turn[];
}

const outermost = (els: Element[]) => els.filter((e) => !els.some((o) => o !== e && o.contains(e)));
const all = (root: ParentNode, sel: string) => Array.from(root.querySelectorAll(sel));
const firstOf = (root: ParentNode, sels: string[]) => { for (const s of sels) { const e = root.querySelector(s); if (e) return e; } return null; };
const cleanTitle = (t: string, ...suffixes: RegExp[]) => suffixes.reduce((s, r) => s.replace(r, ""), (t || "").trim()).trim();
const byOrder = (a: Element, b: Element) => (a.compareDocumentPosition(b) & 4 ? -1 : 1);   // DOCUMENT_POSITION_FOLLOWING
/** On the page but hidden (ChatGPT keeps chats you opened earlier loaded and hidden; nuncaeslupus/ai-chat-exporter 1.4.2, MIT, 15 Dec 2026). */
const hidden = (el: Element) => !!el.closest("[hidden], [aria-hidden='true'] [data-turn-key], [style*='display: none'], [style*='display:none']");
const shown = (els: Element[]) => els.filter((e) => !hidden(e));
/** A copy of an answer without screen-reader labels, buttons and "thinking" blocks. Works on a copy, never the page. */
function strip(el: Element, sels: string[]): Element {
  const c = el.cloneNode(true) as Element;
  for (const x of Array.from(c.querySelectorAll(sels.join(", ")))) x.remove();
  return c.textContent?.trim() ? c : el;
}
const COMMON_STRIP = [".sr-only", ".cdk-visually-hidden", "[data-testid='message-actions']"];

/** Claude's answer without its "thinking" block; an artifact becomes one line naming it. Works on a copy, never the page.
 *  (Which blocks to skip: revivalstack/ai-chat-exporter, MIT, Dec 2026.) */
function claudeAnswer(el: Element): Element {
  const c = el.cloneNode(true) as Element;
  for (const ch of Array.from(c.children)) {
    if (/(^|\s)transition-all(\s|$)/.test(ch.getAttribute("class") ?? "")) { ch.remove(); continue; }
    const art = ch.matches(".artifact-block-cell") ? ch : ch.querySelector(".artifact-block-cell");
    if (art) {
      const name = (art.textContent ?? "").replace(/\s+/g, " ").trim().slice(0, 80);
      const p = c.ownerDocument.createElement("p"); p.textContent = name ? `(Artifact: ${name})` : "(Artifact)";
      ch.replaceWith(p);
    }
  }
  return c.textContent?.trim() ? c : el;
}

/** Claude artifact cards inside an answer: their names (the code itself is in the side panel, added in extract). */
function claudeArtifacts(el: Element): Part[] {
  return Array.from(el.querySelectorAll(".artifact-block-cell")).map((a) => ({
    kind: "artifact" as const,
    title: (a.querySelector(".leading-tight, [class*='title']")?.textContent ?? a.textContent ?? "").replace(/\s+/g, " ").trim().slice(0, 120) || "Artifact",
  }));
}

/** The open side panel (Claude artifact or ChatGPT canvas), if any: its title, text and language. */
export function openPanel(doc: Document, site: SiteId): Part | null {
  const sel = site === "claude"
    ? ["#markdown-artifact", "[data-testid='artifact-view'] pre", "[data-testid='artifact-view']"]
    : site === "chatgpt" ? ["[data-testid='textdoc-editor'] .ProseMirror", "#prosemirror-editor-container .ProseMirror", "section[aria-label*='canvas' i] .ProseMirror", "[data-testid='canvas'] pre", "[data-testid='canvas']"] : [];
  const el = firstOf(doc, sel);
  if (!el) return null;
  const text = ((el as HTMLElement).innerText ?? el.textContent ?? "").trim().slice(0, MAX_PART_TEXT);
  if (!text) return null;
  const head = el.closest("[data-testid='artifact-view'], section, aside, [role='dialog']")?.querySelector("h1, h2, h3, header [class*='title'], [data-testid*='title']");
  const code = el.matches("pre") ? el : el.querySelector("code[class*='language-']");
  const lang = /language-([\w+#-]+)/.exec(code?.querySelector?.("code")?.className ?? code?.className ?? "")?.[1];
  return { kind: site === "claude" ? "artifact" : "canvas", title: (head?.textContent ?? "").trim().slice(0, 120) || (site === "claude" ? "Artifact" : "Canvas"), text, ...(lang ? { lang } : {}) };
}

/** Turns from two selectors (user, assistant), merged in page order, keeping only the outermost match. */
function pair(doc: Document, user: string, assistant: string): Turn[] {
  const u = outermost(all(doc, user)).map((el) => ({ role: "user" as Role, el }));
  const a = outermost(all(doc, assistant)).map((el) => ({ role: "assistant" as Role, el }));
  const both = [...u, ...a].filter((t) => !([...u, ...a].some((o) => o !== t && o.el.contains(t.el))));
  return both.sort((x, y) => byOrder(x.el, y.el));
}

export const SITES: SiteDef[] = [
  {
    id: "chatgpt",
    hosts: ["chatgpt.com", "chat.openai.com"],
    chatId: (u) => u.pathname.match(/^(?:\/u\/[^/]+)?(?:\/g\/[^/]+)?\/c\/([^/?#]+)/)?.[1] ?? null,
    title: (d) => cleanTitle(firstOf(d, ["nav a[aria-current='page']"])?.textContent || d.title, /\s*[-|]\s*ChatGPT$/i, /^ChatGPT$/i),
    turns: (d) => {
      // November 2026 rebuild: one [data-turn-key] per turn holding [data-content-search-unit-key="…:user|:assistant"] units
      // (nuncaeslupus/ai-chat-exporter 1.3.1, MIT, 13 Nov 2026; not yet seen by us on a signed-in page)
      const units = outermost(shown(all(d, "[data-content-search-unit-key$=':user'], [data-content-search-unit-key$=':assistant']")));
      if (units.length) return units.map((el) => {
        const user = /:user$/.test(el.getAttribute("data-content-search-unit-key") ?? "");
        const body = user ? el : firstOf(el, ["[data-assistant-markdown]", "[data-markdown-text-style]", ".markdown"]) ?? el;
        return { role: user ? "user" as Role : "assistant" as Role, el: strip(body, COMMON_STRIP) };
      });
      const msgs = outermost(shown(all(d, "[data-message-author-role]")));
      if (msgs.length) return msgs.map((el) => ({ role: el.getAttribute("data-message-author-role") === "user" ? "user" : "assistant", el: el.querySelector(".markdown") ?? el }));
      // newer layout: one section per turn; the role is in data-turn or in its hidden "You said:" / "ChatGPT said:" heading
      // (heading rule from revivalstack/ai-chat-exporter, MIT, Dec 2026)
      const sec = outermost(shown(all(d, "section[data-turn], [data-testid^='conversation-turn-'], [data-turn-key]")));
      if (sec.length) return sec.map((el) => {
        const turn = el.getAttribute("data-turn");
        const user = turn ? turn === "user" : /^\s*you said/i.test(el.querySelector("h4, h5")?.textContent ?? "");
        return { role: user ? "user" as Role : "assistant" as Role, el: el.querySelector(".markdown, .whitespace-pre-wrap") ?? el };
      });
      return pair(d, "[data-user-message-bubble]", "[data-response-body]");
    },
  },
  {
    id: "claude",
    hosts: ["claude.ai"],
    chatId: (u) => u.pathname.match(/^\/chat\/([^/?#]+)/)?.[1] ?? null,
    title: (d) => cleanTitle(d.title, /\s+[-|]\s+Claude$/i, /^Claude$/i),
    turns: (d) => pair(d, "[data-testid='user-message']", "[data-testid='assistant-message'], [data-cds='AssistantMessage'], .font-claude-response:not(#markdown-artifact), .font-claude-message")
      .map((t) => (t.role === "assistant" ? { ...t, el: strip(claudeAnswer(t.el), [...COMMON_STRIP, "[data-cds='TurnStatus']"]), parts: claudeArtifacts(t.el) } : t)),
  },
  {
    id: "gemini",
    hosts: ["gemini.google.com"],
    chatId: (u) => u.pathname.match(/^(?:\/u\/\d+)?\/(?:app|gem\/[^/]+)\/([0-9a-f]{12,})/)?.[1] ?? null,
    title: (d) => cleanTitle(firstOf(d, ["a[data-test-id='conversation'].selected .conversation-title", "conversation-actions .conversation-title"])?.textContent || d.title, /\s*[-|]\s*Gemini$/i, /^Gemini$/i, /^Google Gemini$/i),
    turns: (d) => all(d, "user-query, model-response").sort(byOrder).map((el) => el.tagName.toLowerCase() === "user-query"
      ? { role: "user" as Role, el: firstOf(el, [".query-text", "user-query-content", ".query-content"]) ?? el }
      : { role: "assistant" as Role, el: strip(firstOf(el, ["message-content .markdown", "message-content", ".markdown"]) ?? el, [...COMMON_STRIP, "model-thoughts", ".thoughts-container"]) }),
  },
  {
    id: "deepseek",
    hosts: ["chat.deepseek.com"],
    chatId: (u) => u.pathname.match(/^\/a\/chat\/s\/([^/?#]+)/)?.[1] ?? null,
    title: (d) => cleanTitle(d.title, /\s+[-|]\s+(?:DeepSeek|DSeek)$/i, /^DeepSeek$/i),
    turns: (d) => outermost(all(d, ".ds-message")).map((el) => {
      const ai = el.querySelector(".ds-assistant-message-main-content, .ds-think-content, .ds-markdown");
      if (!ai) return { role: "user" as Role, el };
      // the answer only, not the reasoning ("thinking") block
      const answer = all(el, ".ds-markdown").find((m) => !m.closest(".ds-think-content"));
      return { role: "assistant" as Role, el: answer ?? el };
    }),
  },
  {
    id: "grok",
    hosts: ["grok.com"],
    chatId: (u) => u.pathname.match(/^\/c\/([0-9a-f-]{8,})/)?.[1] ?? u.searchParams.get("chat"),
    title: (d) => cleanTitle(firstOf(d, ["[data-testid='conversation-title']"])?.textContent || d.title, /\s*[-|]\s*Grok$/i, /^Grok$/i),
    turns: (d) => {
      const t = pair(d, "div[data-testid='user-message']", "div[data-testid='assistant-message']");
      if (t.length) return t.map((x) => ({ ...x, el: strip(x.el.querySelector(".response-content-markdown") ?? x.el, [...COMMON_STRIP, ".thinking-container"]) }));
      return all(d, "div[id^='response-']").map((el) => ({ role: el.classList.contains("items-end") ? "user" as Role : "assistant" as Role, el: el.querySelector(".response-content-markdown, .message-bubble") ?? el }));
    },
  },
  {
    id: "perplexity",
    hosts: ["www.perplexity.ai"],
    chatId: (u) => u.pathname.match(/^\/(?:search|page|thread)\/([A-Za-z0-9._-]+)/)?.[1] ?? null,
    title: (d) => cleanTitle(firstOf(d, ["h1"])?.textContent || d.title, /\s*[-|]\s*Perplexity$/i),
    turns: (d) => {
      const q = all(d, "[class*='group/query'], [class*='group/user-bubble']").map((el) => ({ role: "user" as Role, el: el.querySelector(".whitespace-pre-line, span[data-lexical-text='true']") ?? el }));
      const a = all(d, "div[id^='markdown-content-']").map((el) => ({ role: "assistant" as Role, el: outermost(all(el, ".prose")).at(-1) ?? el }));
      return [...q, ...a].sort((x, y) => byOrder(x.el, y.el));
    },
  },
  {
    id: "copilot",
    hosts: ["copilot.microsoft.com", "www.copilot.com"],
    chatId: (u) => u.pathname.match(/^\/chats\/([A-Za-z0-9_-]+)/)?.[1] ?? null,
    title: (d) => cleanTitle(d.title, /^Microsoft Copilot:\s*/i, /\s*[-|]\s*(?:Microsoft )?Copilot$/i, /^(?:Microsoft )?Copilot$/i),
    turns: (d) => {
      let t = pair(d, "[class*='group/user-message']", "[class*='group/ai-message']");
      if (!t.length) t = pair(d, "[data-content='user-message']", "[data-content='ai-message']");
      return t.map((x) => ({ ...x, el: strip(x.el.querySelector(x.role === "user" ? "[data-content='user-message'], .fai-UserMessage__message" : "[class*='group/ai-message-item'], [data-content='ai-message'], [data-testid='markdown-reply'], [data-testid='ai-message-body'], .fai-CopilotMessage__content") ?? x.el, [...COMMON_STRIP, "[class*='__accessibleHeading']"]) }));
    },
  },
];

export const siteFor = (host: string) => SITES.find((s) => s.hosts.includes(host.toLowerCase())) ?? null;

export interface Extracted { site: SiteId; siteChatId: string; title: string; url: string; messages: Msg[]; tags?: string[] }
export type ExtractResult = { ok: true; chat: Extracted } | { ok: false; reason: "not-a-site" | "no-chat" | "empty" };

/** Reads the chat on this page. Pure: give it a document and its address (tests pass saved pages). */
export function extract(doc: Document, href: string): ExtractResult {
  const url = new URL(href);
  const site = siteFor(url.hostname);
  if (!site) return { ok: false, reason: "not-a-site" };
  const id = site.chatId(url);
  if (!id) return { ok: false, reason: "no-chat" };
  const messages = site.turns(doc)
    .map((t) => {
      const m = makeMsg(t.role, t.role === "user" ? ((t.el as HTMLElement).innerText ?? t.el.textContent ?? "").replace(/^\s*You said:?\s*/i, "") : toMarkdown(t.el));
      const parts = [...(t.parts ?? []), ...partsIn(t.el, url.hostname, t.role)].slice(0, MAX_PARTS);
      return parts.length ? { ...m, parts } : m;
    })
    .filter((m) => m.text || m.parts?.length);
  // the open artifact / canvas panel belongs to the last answer that names it (or the last answer)
  const panel = openPanel(doc, site.id);
  if (panel) {
    const answers = messages.filter((m) => m.role === "assistant");
    const named = [...answers].reverse().find((m) => m.parts?.some((p) => p.kind === panel.kind && p.title && panel.title && p.title.toLowerCase() === panel.title.toLowerCase()));
    const target = named ?? answers.at(-1);
    if (target) {
      const same = target.parts?.find((p) => p.kind === panel.kind && (!panel.title || p.title?.toLowerCase() === panel.title.toLowerCase()) && !p.text);
      if (same) Object.assign(same, panel); else target.parts = [...(target.parts ?? []), panel].slice(0, MAX_PARTS);
    }
  }
  if (!messages.length) return { ok: false, reason: "empty" };
  const firstUser = messages.find((m) => m.role === "user")?.text ?? "";
  const raw = titleTags(site.title(doc));
  const title = raw.title || firstUser.slice(0, 80) || "Untitled chat";
  return { ok: true, chat: { site: site.id, siteChatId: id, title, url: `${url.origin}${url.pathname}${url.search}`, messages, ...(raw.tags.length ? { tags: raw.tags } : {}) } };
}
