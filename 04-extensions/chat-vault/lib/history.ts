// "Find chats I've opened": the AI chat pages in this browser's own history, as a list of titles with links back to each
// chat. Only the address, the tab title and the time of the visit are used; no AI site is contacted and no page is read,
// so it sits outside the sites' bans on scraping or automated access (their wording covers access to their services).
// Chrome keeps history for about 90 days (support.google.com/chrome/answer/95589); the vault keeps what it found, so a
// chat stays findable after Chrome forgets the visit. Asked for only when the person presses the button (optional permission).
import { HOSTS } from "./hosts";
import { SITE_NAMES, type SiteId } from "./model";
import { siteFor } from "./sites";

export interface Visit { url?: string; title?: string; lastVisitTime?: number }
export interface Found { site: SiteId; siteChatId: string; url: string; title: string; generic: boolean; at: number }

const NAMES = "ChatGPT|Claude|Google Gemini|Gemini|DeepSeek|Grok|Perplexity|Microsoft Copilot|Copilot";
const SUFFIX = new RegExp(`\\s*[-|–—:]\\s*(?:${NAMES})(?:\\b.*)?$`, "i");
const PREFIX = new RegExp(`^(?:${NAMES})\\s*[-|–—:]\\s*`, "i");
/** Titles a site shows before the chat has a name of its own: not worth showing as the chat's title. */
const GENERIC = new RegExp(`^(?:${NAMES}|new chat|new conversation|untitled|chat|home|your ai companion|into the unknown|ai chat|loading.*)?$`, "i");

/** Perplexity puts the question's words in its address: /search/how-to-boil-an-egg-Ab3dE9xQ. */
function slugWords(url: URL): string {
  const slug = url.pathname.split("/").pop() ?? "";
  const words = decodeURIComponent(slug).split("-");
  if (words.length > 1 && /\d|[A-Z].*[a-z]|[a-z].*[A-Z]/.test(words.at(-1)!) && words.at(-1)!.length >= 6) words.pop();
  const t = words.join(" ").trim();
  return words.length > 1 && /[a-z]{2}/i.test(t) ? t.charAt(0).toUpperCase() + t.slice(1) : "";
}

/** One history entry into a chat link, or null when it is not a chat page on one of the AI sites. */
export function chatFromVisit(v: Visit): Found | null {
  let url: URL;
  try { url = new URL(v.url ?? ""); } catch { return null; }
  if (url.protocol !== "https:") return null;
  const site = siteFor(url.hostname) ?? siteFor(`www.${url.hostname}`);
  if (!site) return null;
  const id = site.chatId(url);
  if (!id || id.length > 200) return null;
  const at = Math.round(v.lastVisitTime ?? 0);
  let title = (v.title ?? "").replace(PREFIX, "").replace(SUFFIX, "").trim().slice(0, 300);
  let generic = GENERIC.test(title);
  if (generic && site.id === "perplexity") { const w = slugWords(url); if (w) { title = w; generic = false; } }
  if (generic) title = `${SITE_NAMES[site.id]} chat${at ? `, ${new Date(at).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}` : ""}`;
  return { site: site.id, siteChatId: id, url: `${url.origin}${url.pathname}${site.id === "grok" && url.searchParams.get("chat") ? url.search : ""}`, title, generic, at };
}

/** Many visits to the same chat become one link: the newest visit, and a real title over a generic one. */
export function mergeFound(list: Found[]): Found[] {
  const by = new Map<string, Found>();
  for (const f of list) {
    const k = `${f.site}:${f.siteChatId}`, o = by.get(k);
    if (!o) { by.set(k, f); continue; }
    const better = o.generic && !f.generic ? f : !o.generic && f.generic ? o : f.at > o.at ? f : o;
    by.set(k, { ...better, at: Math.max(o.at, f.at) });
  }
  return [...by.values()];
}

type HistoryApi = { search(q: { text: string; startTime: number; maxResults: number }): Promise<Visit[]> };
/** Every AI chat page in this browser's history (all of it Chrome still keeps). */
export async function findInHistory(api: HistoryApi): Promise<Found[]> {
  const hosts = [...new Set([...HOSTS, "perplexity.ai"])];
  const out: Found[] = [];
  for (const host of hosts) {
    const items = await api.search({ text: host, startTime: 0, maxResults: 100000 });
    for (const v of items) { const f = chatFromVisit(v); if (f) out.push(f); }
  }
  return mergeFound(out);
}
