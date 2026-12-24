// The extension's background: saves what the page reader sends, opens the side panel from the toolbar button,
// runs the keyboard shortcut, answers searches from the address bar ("ai" + words) and the side panel from its own
// cached index (lib/bg-index.ts), saves chats an account sync read (lib/sync/), and tidies the trash. It has no network
// code at all (Pro checks run in the vault page; account sync runs in the content script on the AI site itself).
import { cleanParts } from "../lib/parts";
import { type Access, accessOf, diffAccess, MANIFEST_KEY, UPDATE_KEY, type UpdateNote } from "../lib/trust";
import { changeNote } from "../lib/changes";
import { changed, getIndex, stale, warm } from "../lib/bg-index";
import { defaultDescription, type QuickHit, quickSearch, suggestions, target } from "../lib/omnibox";
import { emptyOldTrash, type Incoming, kvSet, saveChat, saveLinks } from "../lib/db";
import { chatFromVisit, findInHistory } from "../lib/history";
import { SITE_IDS, type SiteId } from "../lib/model";
import { type Extracted, siteFor } from "../lib/sites";
import { record } from "../lib/net";

const okChat = (c: unknown): c is Extracted => {
  const o = c as Extracted;
  return !!o && SITE_IDS.includes(o.site as SiteId) && typeof o.siteChatId === "string" && o.siteChatId.length > 0 && o.siteChatId.length < 200
    && typeof o.title === "string" && typeof o.url === "string" && Array.isArray(o.messages) && o.messages.length > 0 && o.messages.length < 20000
    && (o.tags === undefined || (Array.isArray(o.tags) && o.tags.length <= 10 && o.tags.every((t) => typeof t === "string" && t.length <= 30)))
    && o.messages.every((m) => (m.role === "user" || m.role === "assistant") && typeof m.text === "string" && typeof m.key === "string" && Array.isArray(m.code));
};

export default defineBackground(() => {
  // "Find chats I've opened" (lib/history.ts), only once the person has allowed reading history: keep each AI chat page
  // they open as a link, and look through history again when Chrome starts, so nothing is lost when Chrome forgets a visit.
  // after every write, one small note tells open vault pages which chats to refresh (lib/changes.ts)
  const tell = (ids: string[]) => {
    void changed(ids.length > 200 ? null : ids).catch(() => {});   // the address bar's index too
    return browser.storage.local.set(changeNote(ids)).catch(() => {});
  };
  const scan = async () => {
    if (!browser.history) return;
    const found = await findInHistory(browser.history as never);
    const r = await saveLinks(found); await kvSet("history.scannedAt", Date.now());
    if (r.added) void tell(found.map((f) => `${f.site}:${f.siteChatId}`));
  };
  browser.history?.onVisited.addListener((v) => { const f = chatFromVisit(v); if (f) void saveLinks([f]).then(() => tell([`${f.site}:${f.siteChatId}`])).catch(() => {}); });
  browser.runtime.onStartup.addListener(() => { void scan().catch(() => {}); });
  browser.sidePanel?.setPanelBehavior?.({ openPanelOnActionClick: true }).catch(() => {});

  browser.runtime.onInstalled.addListener((d) => {
    if (d.reason === "install") void browser.tabs.create({ url: browser.runtime.getURL("/vault.html#welcome") });
    // Privacy proof: remember what the extension may access, and after an update say exactly what changed.
    void (async () => {
      const m = browser.runtime.getManifest();
      const now = accessOf(m as never);
      const before = (await browser.storage.local.get(MANIFEST_KEY))[MANIFEST_KEY] as Access | undefined;
      if (d.reason === "update") {
        const diff = diffAccess(before, now);
        await browser.storage.local.set({ [UPDATE_KEY]: { version: m.version, at: Date.now(), ...diff } satisfies UpdateNote });
      }
      await browser.storage.local.set({ [MANIFEST_KEY]: now });
    })();
  });

  browser.runtime.onMessage.addListener((m: { type?: string; chat?: unknown }, sender, reply) => {
    if (m?.type !== "save") return false;
    // only our own content script on an AI site may save (never another extension or a web page)
    if (sender.id !== browser.runtime.id || !sender.tab || !okChat(m.chat)) { reply({ ok: false }); return false; }
    // parts (artifacts, images, sources) come from a web page: keep only well-formed ones
    m.chat.messages = m.chat.messages.map((x) => { const parts = cleanParts((x as { parts?: unknown }).parts); const { parts: _drop, ...rest } = x as typeof x & { parts?: unknown }; return parts ? { ...rest, parts } : rest; });
    saveChat(m.chat, "page").then((r) => {
      reply({ ok: true, added: r.added, total: r.chat.messages.length, created: r.created });
      void tell([r.chat.id]);
      if (sender.tab?.id !== undefined) {
        void browser.action.setBadgeBackgroundColor({ color: "#1E4FD8", tabId: sender.tab.id });
        void browser.action.setBadgeText({ text: "✓", tabId: sender.tab.id });
        setTimeout(() => void browser.action.setBadgeText({ text: "", tabId: sender.tab?.id }), 3000);
      }
    }).catch(() => reply({ ok: false }));
    return true;
  });

  // Account sync (lib/sync/): the content script on an AI site hands over the person's own chats it read from that same
  // site, a batch at a time. Each chat must belong to the site of the tab that sent it, and be well-formed.
  browser.runtime.onMessage.addListener((m: { type?: string; chats?: unknown; site?: unknown; requests?: unknown; bytesOut?: unknown; status?: unknown }, sender, reply) => {
    if (m?.type !== "sync:save" && m?.type !== "sync:done") return false;
    const tabSite = sender.tab?.url ? siteFor(new URL(sender.tab.url).hostname)?.id : undefined;
    if (sender.id !== browser.runtime.id || !tabSite) { reply({ ok: false }); return false; }
    if (m.type === "sync:done") {
      // the trust log shows that this run talked to the AI site itself (with the person's session), and nothing else
      void record({ at: Date.now(), host: new URL(sender.tab!.url!).host, purpose: `Account sync you turned on: read your own chats (${Number(m.requests) || 0} requests)`, bytesOut: Number(m.bytesOut) || 0, ok: m.status === "ok" }).catch(() => {});
      reply({ ok: true });
      return false;
    }
    const list = Array.isArray(m.chats) ? m.chats : [];
    const onSite = (u: string) => { try { const x = new URL(u); return x.protocol === "https:" && siteFor(x.hostname)?.id === tabSite; } catch { return false; } };
    const good = list.length > 0 && list.length <= 50 && list.every((c) => okChat(c) && c.site === tabSite && onSite(c.url)
      && typeof (c as { createdAt?: unknown }).createdAt === "number" && typeof (c as { updatedAt?: unknown }).updatedAt === "number");
    if (!good) { reply({ ok: false }); return false; }
    (async () => {
      const ids: string[] = [];
      for (const c of list as Incoming[]) {
        try { ids.push((await saveChat(c, "import")).chat.id); }
        catch (e) { if ((e as Error).message !== "sealed") throw e; }   // a chat in a locked folder waits until it's opened
      }
      void tell(ids);
      reply({ ok: true, saved: ids.length });
    })().catch(() => reply({ ok: false }));
    return true;
  });

  // Address bar: "ai" then a space, then words. Up to 5 chats as you type (120 ms after the last key, from memory);
  // Enter opens the picked chat at its matching message, or the vault's search for the words.
  let typed = "", timer: ReturnType<typeof setTimeout> | undefined, targets = new Map<string, QuickHit>();
  browser.omnibox.setDefaultSuggestion({ description: defaultDescription("") });
  browser.omnibox.onInputStarted.addListener(() => warm());
  browser.omnibox.onInputChanged.addListener((text, suggest) => {
    typed = text;
    browser.omnibox.setDefaultSuggestion({ description: defaultDescription(text) });
    clearTimeout(timer);
    timer = setTimeout(() => {
      void getIndex().then((index) => {
        if (text !== typed) return;   // a newer key came while the index was being read
        const s = suggestions(quickSearch(index, text, 5), text);
        targets = s.targets;
        suggest(s.list);
      }).catch(() => {});
    }, 120);
  });
  browser.omnibox.onInputEntered.addListener((text, disposition) => {
    const url = browser.runtime.getURL(target(text, targets, typed) as "/vault.html");
    if (disposition === "currentTab") void browser.tabs.update({ url });
    else void browser.tabs.create({ url, active: disposition === "newForegroundTab" });
  });
  // Quick search for the extension's own pages (the side panel); a vault page that changed chats says so.
  browser.runtime.onMessage.addListener((m: { type?: string; text?: unknown; limit?: unknown }, sender, reply) => {
    const own = sender.id === browser.runtime.id && !!sender.url?.startsWith(browser.runtime.getURL("/"));
    if (m?.type === "vault:changed") { if (own) stale(); return false; }
    if (m?.type !== "quick:search") return false;
    if (!own) { reply({ hits: [] }); return false; }
    const limit = Math.min(20, Math.max(1, Number(m.limit) || 8));
    getIndex().then((index) => reply({ hits: quickSearch(index, String(m.text ?? "").slice(0, 500), limit) }), () => reply({ hits: [] }));
    return true;
  });

  browser.commands.onCommand.addListener(async (cmd) => {
    if (cmd !== "save-chat") return;
    const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
    if (tab?.id !== undefined) await browser.tabs.sendMessage(tab.id, { type: "save-here" }).catch(() => {});
  });

  void emptyOldTrash();
});
