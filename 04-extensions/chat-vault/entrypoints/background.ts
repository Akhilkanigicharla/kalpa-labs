// The extension's background: saves what the page reader sends, opens the side panel from the toolbar button,
// runs the keyboard shortcut and tidies the trash. It has no network code at all (Pro checks run in the vault page).
import { cleanParts } from "../lib/parts";
import { type Access, accessOf, diffAccess, MANIFEST_KEY, UPDATE_KEY, type UpdateNote } from "../lib/trust";
import { changeNote } from "../lib/changes";
import { emptyOldTrash, kvSet, saveChat, saveLinks } from "../lib/db";
import { chatFromVisit, findInHistory } from "../lib/history";
import { SITE_IDS, type SiteId } from "../lib/model";
import type { Extracted } from "../lib/sites";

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
  const tell = (ids: string[]) => browser.storage.local.set(changeNote(ids)).catch(() => {});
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

  browser.commands.onCommand.addListener(async (cmd) => {
    if (cmd !== "save-chat") return;
    const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
    if (tab?.id !== undefined) await browser.tabs.sendMessage(tab.id, { type: "save-here" }).catch(() => {});
  });

  void emptyOldTrash();
});
