// "Continue where I left off": the chats touched most recently, across every AI, with the last thing said, the last
// answer to copy, and the way back to the chat on its own site. A link counts as the chat's own only when the address
// really names one chat on that site (the same test the saver uses); otherwise the site's home page is offered, and said.
import { firstLine, type Chat, SITE_NAMES, type SiteId } from "./model";
import { siteFor } from "./sites";

export const SITE_HOME: Record<SiteId, string> = {
  chatgpt: "https://chatgpt.com/", claude: "https://claude.ai/", gemini: "https://gemini.google.com/app", deepseek: "https://chat.deepseek.com/",
  grok: "https://grok.com/", perplexity: "https://www.perplexity.ai/", copilot: "https://copilot.microsoft.com/",
};

export interface RecentItem {
  chat: Chat;
  /** The last message, short; or a line saying only the title and link are kept. */ preview: string;
  /** Who said the last message. */ who: "You" | "AI" | "";
  /** The last answer in full, for "Copy last answer" ("" when there is none). */ lastAnswer: string;
  when: number;
  /** The address of this very chat on its site. */ exact: boolean;
  open: string;
  /** Said under the button when it can only open the site's home page. */ note: string;
}

/** True when the address opens this one chat on its site (not just the site's home page). */
export function exactLink(c: Pick<Chat, "site" | "url">): boolean {
  try {
    const u = new URL(c.url);
    const s = siteFor(u.hostname) ?? siteFor(`www.${u.hostname}`);
    return u.protocol === "https:" && s?.id === c.site && !!s.chatId(u);
  } catch { return false; }
}

export function recentItem(c: Chat): RecentItem {
  const last = c.messages.at(-1);
  const answer = [...c.messages].reverse().find((m) => m.role === "assistant");
  const exact = exactLink(c);
  return {
    chat: c,
    preview: last ? firstLine(last.text, 140) : "Only the title and link are kept (found in this browser's history).",
    who: last ? (last.role === "user" ? "You" : "AI") : "",
    lastAnswer: answer?.text ?? "",
    when: c.updatedAt || c.savedAt,
    exact,
    open: exact ? c.url : SITE_HOME[c.site],
    note: exact ? "" : `Opens ${SITE_NAMES[c.site]}'s home page (this AI's export has no chat links).`,
  };
}

/** The n most recent chats (locked ones left out: their words stay sealed). */
export function recentChats(chats: Chat[], n = 10): RecentItem[] {
  return chats.filter((c) => !c.sealed).sort((a, b) => (b.updatedAt || b.savedAt) - (a.updatedAt || a.savedAt)).slice(0, n).map(recentItem);
}

/** "5 min ago", "3 h ago", "yesterday", "2 Dec". */
export function when(t: number, now = Date.now()): string {
  const s = Math.max(0, now - t) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  if (s < 2 * 86400) return "yesterday";
  return new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", ...(now - t > 300 * 86400e3 ? { year: "numeric" } : {}) });
}
