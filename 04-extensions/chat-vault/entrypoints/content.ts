// Runs only on the AI chat sites in lib/hosts.ts. It reads the chat the person has open when they ask (button, shortcut,
// side panel) or, if they turned on auto-save for that site, a few seconds after the page stops changing.
// Saving a page never sends requests to the site and never sends anything off this computer: the chat goes straight to
// this extension's own storage. The one exception is account sync (lib/sync/), off for every site until the person turns
// it on for that site and accepts its notice: then, only when they press "Sync now" in the vault, it reads their own chat
// list from this same site with their existing session, gently, and still sends nothing anywhere else.
import { BRAND } from "../lib/brand";
import { HOSTS } from "../lib/hosts";
import { findComposer, insertText, PENDING_KEY, type Pending, pendingFor } from "../lib/insert";
import { extract, type ExtractResult, siteFor } from "../lib/sites";
import type { Settings } from "../lib/settings";
import { onSyncMessage, type SyncMsg } from "../lib/sync/content-host";

export default defineContentScript({
  matches: HOSTS.map((h) => `https://${h}/*`),
  runAt: "document_idle",
  main() {
    const site = siteFor(location.hostname);
    if (!site) return;
    let settings: Partial<Settings> = {};
    const load = async () => { settings = await browser.storage.local.get(["consent", "autoSave", "pageButton"]) as Partial<Settings>; render(); };
    browser.storage.onChanged.addListener((ch, area) => { if (area === "local" && (ch.consent || ch.autoSave || ch.pageButton)) void load(); });

    // Long chats on Gemini, DeepSeek and Grok keep only the visible part in the page; "full" scrolls up through the chat
    // first so every turn is read. At most ~25 s, and the person's scroll position is put back afterwards.
    async function readFull(): Promise<ExtractResult> {
      const first = document.querySelector("user-query, model-response, .ds-message, [data-message-author-role], [data-testid='user-message'], [class*='group/user-message'], div[id^='markdown-content-']");
      let box: Element | null = first?.parentElement ?? null;
      while (box && !(box.scrollHeight > box.clientHeight + 20 && /(auto|scroll)/.test(getComputedStyle(box).overflowY))) box = box.parentElement;
      if (!box) return extract(document, location.href);
      const back = box.scrollTop;
      let best = extract(document, location.href);
      const seen = new Map<string, true>();
      const keep = (r: ExtractResult) => { if (r.ok) for (const m of r.chat.messages) seen.set(m.key, true); };
      keep(best);
      for (let step = 0; step < 60 && box.scrollTop > 0; step++) {
        box.scrollTop = Math.max(0, box.scrollTop - box.clientHeight * 0.9);
        await new Promise((r) => setTimeout(r, 350));
        const now = extract(document, location.href);
        if (now.ok && best.ok) {
          // add turns found higher up in front, keeping order and dropping repeats
          const older = now.chat.messages.filter((m) => !seen.has(m.key));
          if (older.length) { best = { ok: true, chat: { ...best.chat, messages: [...older, ...best.chat.messages] } }; keep(now); }
        } else if (now.ok) { best = now; keep(now); }
      }
      box.scrollTop = back;
      return best;
    }

    async function save(full: boolean, quiet: boolean) {
      if (!settings.consent) { if (!quiet) toast(`Open ${BRAND.name} once to say yes, then save.`, "warn"); return; }
      const r = full ? await readFull() : extract(document, location.href);
      if (!r.ok) {
        if (!quiet) toast(r.reason === "no-chat" ? "Open a chat first: this page isn't a saved chat yet." : "Couldn't read this chat. The site may have changed its page; we'll fix it soon.", "warn");
        return;
      }
      const res = await browser.runtime.sendMessage({ type: "save", chat: r.chat, quiet }).catch(() => null) as { ok: boolean; added: number; total: number } | null;
      if (!quiet) toast(res?.ok ? `Saved to your vault · ${res.total} message${res.total === 1 ? "" : "s"}` : "Couldn't save. Your chat on this page is untouched. Try again.", res?.ok ? "ok" : "warn");
    }

    browser.runtime.onMessage.addListener((m: { type?: string; full?: boolean }, sender, reply) => {
      if (m?.type === "extract") { (m.full ? readFull() : Promise.resolve(extract(document, location.href))).then(reply); return true; }
      if (m?.type === "save-here") { void save(true, false).then(() => reply({ done: true })); return true; }
      // account sync: only the extension's own pages may start, pause or stop it (never the web page, never another
      // extension, never this extension's script on another site); the vault may be open in a tab, so check its address
      if (typeof m?.type === "string" && m.type.startsWith("sync:")) {
        const fromVault = sender.id === browser.runtime.id && !!sender.url && new URL(sender.url).origin === new URL(browser.runtime.getURL("/")).origin;
        if (!fromVault) { reply(null); return false; }
        return onSyncMessage(m as SyncMsg, site.id, reply);
      }
      if (m?.type === "insert" && typeof (m as { text?: unknown }).text === "string" && sender.id === browser.runtime.id) { void putIn((m as { text: string }).text).then((ok) => reply({ ok })); return true; }
      return false;
    });

    // ---- the small Save button, in its own shadow root so the site's styles can't change it and ours can't leak
    const host = document.createElement("ai-chat-vault-button");
    const root = host.attachShadow({ mode: "closed" });
    root.innerHTML = `<style>
      :host{all:initial}
      button{position:fixed;right:16px;bottom:88px;z-index:2147483000;display:flex;align-items:center;gap:6px;min-height:40px;padding:0 14px;border:1px solid #1E4FD8;border-radius:999px;background:#FFFFFF;color:#111827;font:600 13px/1 system-ui,sans-serif;box-shadow:0 6px 18px -10px rgba(0,0,0,.45);cursor:pointer;opacity:.9;transition:opacity .15s,transform .15s}
      button:hover{opacity:1}button:active{transform:scale(.97)}button:focus-visible{outline:3px solid #F2B705;outline-offset:2px}
      @media (prefers-color-scheme:dark){button{background:#121A2E;color:#E8ECF4;border-color:#7DA2FF}}
      .t{position:fixed;right:16px;bottom:136px;z-index:2147483000;max-width:320px;padding:10px 14px;border-radius:12px;background:#111827;color:#F5F7FB;font:14px/1.4 system-ui,sans-serif;box-shadow:0 10px 24px -12px rgba(0,0,0,.5)}
      .t.warn{background:#9A3412}
      @media (prefers-reduced-motion:reduce){button{transition:none}}
    </style><button type="button" aria-label="Save this chat to ${BRAND.name}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/></svg>Save</button>`;
    const btn = root.querySelector("button") as HTMLButtonElement;
    let busy = false;
    btn.addEventListener("click", async () => {
      if (busy) return;   // throttled: one save at a time
      busy = true; btn.disabled = true; btn.lastChild!.textContent = "Saving…";
      try { await save(true, false); } finally { busy = false; btn.disabled = false; btn.lastChild!.textContent = "Save"; }
    });
    let toastTimer = 0;
    function toast(text: string, kind: "ok" | "warn") {
      root.querySelector(".t")?.remove();
      const t = document.createElement("div");
      t.className = `t ${kind}`; t.setAttribute("role", "status"); t.textContent = text;
      root.append(t);
      clearTimeout(toastTimer); toastTimer = window.setTimeout(() => t.remove(), 4000);
    }
    function render() {
      const show = !!settings.consent && settings.pageButton !== false && !!site?.chatId(new URL(location.href));
      if (show && !host.isConnected) document.documentElement.append(host);
      if (!show && host.isConnected) host.remove();
    }

    // ---- auto-save (only on sites the person turned on): after the page has been quiet for 5 s, so a reply still being
    // written is not saved half-way. Single-page sites change address without reloading, so the address is watched too.
    let lastHref = location.href, quietTimer = 0;
    const autoOn = () => !!settings.consent && (settings.autoSave ?? []).includes(site.id);
    const schedule = () => { if (!autoOn()) return; clearTimeout(quietTimer); quietTimer = window.setTimeout(() => void save(false, true), 5000); };
    new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true, characterData: true });
    setInterval(() => { if (location.href !== lastHref) { lastHref = location.href; render(); schedule(); } }, 1000);
    // ---- text from the vault (a prompt, or a chat carried over from another AI): put in the box, never sent
    async function putIn(text: string): Promise<boolean> {
      for (let i = 0; i < 30; i++) {   // the box can take a few seconds to appear on a fresh page
        const box = findComposer(document, site!.id);
        if (box) { const ok = insertText(box, text); toast(ok ? "Added from your vault. Check it, then send." : "Couldn't reach the message box. The text is copied: paste it with Ctrl+V.", ok ? "ok" : "warn"); if (!ok) await navigator.clipboard.writeText(text).catch(() => {}); return ok; }
        await new Promise((r) => setTimeout(r, 500));
      }
      return false;
    }
    async function takePending() {
      const p = (await browser.storage.local.get(PENDING_KEY))[PENDING_KEY] as Pending | undefined;
      const text = pendingFor(p, site!.id);
      if (!p) return;
      await browser.storage.local.remove(PENDING_KEY);   // used once, or dropped when stale
      if (text) await putIn(text);
    }
    void takePending();
    void load();
  },
});
