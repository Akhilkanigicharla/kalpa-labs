// Put text into an AI site's message box, never sending it (features 6 and 7). The vault or side panel hands the text to
// the content script on that site: straight away when the site is the tab in front, otherwise through a short-lived
// note in this extension's storage that the new tab picks up once it has loaded (2 minutes, then it is dropped).
import { SITE_NAMES, type SiteId } from "./model";
import { SITES } from "./sites";

export const NEW_CHAT: Record<SiteId, string> = {
  chatgpt: "https://chatgpt.com/", claude: "https://claude.ai/new", gemini: "https://gemini.google.com/app",
  deepseek: "https://chat.deepseek.com/", grok: "https://grok.com/", perplexity: "https://www.perplexity.ai/", copilot: "https://copilot.microsoft.com/",
};
/** Each site's message box, newest markup first. */
export const COMPOSER: Record<SiteId, string[]> = {
  chatgpt: ["#prompt-textarea", "div[contenteditable='true'].ProseMirror", "textarea[name='prompt-textarea']", "textarea"],
  claude: ["div[contenteditable='true'].ProseMirror", "[data-testid='chat-input'] [contenteditable='true']", "fieldset [contenteditable='true']", "textarea"],
  gemini: ["rich-textarea .ql-editor", "div.ql-editor[contenteditable='true']", "[contenteditable='true'][role='textbox']", "textarea"],
  deepseek: ["textarea#chat-input", "textarea[placeholder]", "textarea"],
  grok: ["textarea[aria-label]", "div[contenteditable='true']", "textarea"],
  perplexity: ["#ask-input", "div[contenteditable='true'][data-lexical-editor='true']", "textarea[placeholder]", "textarea"],
  copilot: ["textarea#userInput", "textarea[data-testid='composer-input']", "textarea", "[contenteditable='true']"],
};
export const PENDING_KEY = "insert.pending";
export const PENDING_MS = 2 * 60_000;
export interface Pending { site: SiteId; text: string; exp: number }

export const makePending = (site: SiteId, text: string, now = Date.now()): Pending => ({ site, text: text.slice(0, 100_000), exp: now + PENDING_MS });
/** The text waiting for this site, if it is still fresh. */
export const pendingFor = (p: Pending | undefined, site: SiteId, now = Date.now()) => (p && p.site === site && p.exp > now && p.text ? p.text : null);
export const siteOfHost = (host: string): SiteId | null => SITES.find((s) => s.hosts.includes(host.toLowerCase()))?.id ?? null;

/** Puts text in the box the way typing would, so the site's own editor (ProseMirror, Quill, Lexical, React) notices. */
export function insertText(el: HTMLElement, text: string): boolean {
  el.focus();
  if (el instanceof HTMLTextAreaElement || el instanceof HTMLInputElement) {
    const proto = Object.getPrototypeOf(el);
    const set = Object.getOwnPropertyDescriptor(proto, "value")?.set;
    const v = el.value ? `${el.value}${el.value.endsWith("\n") ? "" : "\n"}${text}` : text;
    if (set) set.call(el, v); else el.value = v;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    return el.value.includes(text.slice(0, 20));
  }
  const sel = el.ownerDocument.getSelection();
  if (sel) { sel.selectAllChildren(el); sel.collapseToEnd(); }
  let ok = false;
  try { ok = el.ownerDocument.execCommand("insertText", false, text); } catch { ok = false; }
  if (!ok || !(el.textContent ?? "").includes(text.slice(0, 20))) {
    el.dispatchEvent(new InputEvent("beforeinput", { inputType: "insertText", data: text, bubbles: true, cancelable: true }));
    if (!(el.textContent ?? "").includes(text.slice(0, 20))) { el.append(el.ownerDocument.createTextNode(text)); el.dispatchEvent(new InputEvent("input", { inputType: "insertText", data: text, bubbles: true })); }
  }
  return (el.textContent ?? "").includes(text.slice(0, 20));
}
export function findComposer(doc: Document, site: SiteId): HTMLElement | null {
  for (const s of COMPOSER[site]) { const e = doc.querySelector<HTMLElement>(s); if (e && !e.closest("[aria-hidden='true']")) return e; }
  return null;
}

/** From the vault or side panel: deliver text to a site (the open tab if it is that site, otherwise a new chat). */
export async function sendToAI(site: SiteId, text: string): Promise<"here" | "new-tab"> {
  const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
  if (tab?.id !== undefined && tab.url && siteOfHost(new URL(tab.url).hostname) === site) {
    const r = await browser.tabs.sendMessage(tab.id, { type: "insert", text }).catch(() => null) as { ok?: boolean } | null;
    if (r?.ok) return "here";
  }
  await browser.storage.local.set({ [PENDING_KEY]: makePending(site, text) });
  await browser.tabs.create({ url: NEW_CHAT[site] });
  return "new-tab";
}
export const sentWords = (site: SiteId, how: "here" | "new-tab") => (how === "here"
  ? `Added to the ${SITE_NAMES[site]} message box. Check it, then send.`
  : `Opening ${SITE_NAMES[site]}. It will appear in the message box; check it, then send.`);
