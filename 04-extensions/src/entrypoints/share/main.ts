import "../popup/style.css";
import "../options/options.css";
import "../welcome/welcome.css";
import { startI18n } from "../../lib/i18n-dom";
import { favicon, hostOf } from "../../lib/session-ui";
import { decodeShare, ShareError } from "../../lib/share";
void startI18n();

// v2.7: a share link someone sent, opened from our share page on kalpalabs.dpdns.org ("Open all in Tab Lifeboat") or
// pasted under Import. The link is read again here (never trusted from the page that sent it) and nothing opens until
// the person taps Open all or Save for later.
const send = <T = Record<string, unknown>>(msg: object) =>
  (browser.runtime.sendMessage(msg) as Promise<T & { ok: boolean; error?: string }>).catch(() => ({ ok: false }) as T & { ok: boolean; error?: string });
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const GROUP_COLOR: Record<string, string> = { grey: "#5f6368", blue: "#1a73e8", red: "#d93025", yellow: "#f9ab00", green: "#188038", pink: "#d01884", purple: "#a142f4", cyan: "#007b83", orange: "#fa903e" };
const WHY: Record<string, string> = {
  empty: "This link has no tabs in it.", bad: "This link is damaged or incomplete. Ask your friend to send it again.",
  newer: "This link was made by a newer Tab Lifeboat. Update Tab Lifeboat, then open the link again.",
  "too-big": "This link is too big to open safely.", "old-browser": "Your browser is too old to open this link. Update it, then try again.",
};
const link = decodeURIComponent(location.hash.slice(1));
void (async () => {
  const list = $("list");
  try {
    const sh = await decodeShare(link);
    $("title").textContent = sh.name || "Tabs shared with you";
    $("sub").textContent = `${sh.tabs} tab${sh.tabs === 1 ? "" : "s"}${sh.groups.length > 1 ? ` in ${sh.groups.length} groups` : ""}${sh.dropped ? ` · ${sh.dropped} left out (not web pages)` : ""}`;
    list.replaceChildren(); list.removeAttribute("aria-busy");
    for (const g of sh.groups) {
      if (g.title || g.color) { const h = el("li", "grp"); const dot = el("span", "dot"); dot.style.background = GROUP_COLOR[g.color || "grey"]!; h.append(dot, el("span", "grp-title", g.title || "Unnamed group")); list.append(h); }
      for (const t of g.tabs) {
        const li = el("li", g.title || g.color ? "in-grp" : ""); const a = el("a", "tab"); a.href = t.url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.referrerPolicy = "no-referrer"; a.title = t.url;
        const text = el("span", "tab-text"); text.append(el("span", "tab-title", t.title || hostOf(t.url)), el("span", "tab-host", hostOf(t.url)));
        a.append(favicon(t.url), text); li.append(a); list.append(li);
      }
    }
    if (sh.ref) { const p = $("invite"); p.hidden = false; p.textContent = `Your friend's invite code is ${sh.ref}. New to Tab Lifeboat? Enter it under Pro in Backups and settings to get 7 extra days of Pro.`; }
    const open = $<HTMLButtonElement>("open"), save = $<HTMLButtonElement>("save"), msg = $("msg");
    open.textContent = `Open all ${sh.tabs}`; open.disabled = false; save.disabled = false;
    open.onclick = async () => {
      open.disabled = true; msg.textContent = "Opening…";
      const r = await send<{ tabs: number; groups: number }>({ type: "share-open", text: link });
      open.disabled = false;
      msg.textContent = r.ok ? `Opened ${r.tabs} tab${r.tabs === 1 ? "" : "s"} in a new window${r.groups ? `, in ${r.groups} tab group${r.groups === 1 ? "" : "s"}` : ""}.` : r.error || "Couldn't open them. Try again.";
    };
    save.onclick = async () => {
      save.disabled = true; msg.textContent = "Saving…";
      const r = await send<{ tabs: number }>({ type: "share-save", text: link });
      msg.textContent = r.ok ? "Saved to your sessions. Open it any time from the Tab Lifeboat button." : r.error || "Couldn't save. Try again.";
      if (!r.ok) save.disabled = false; else save.textContent = "Saved";
    };
  } catch (e) {
    list.replaceChildren(el("li", "empty", WHY[e instanceof ShareError ? e.kind : "bad"]!)); list.removeAttribute("aria-busy");
    $("title").textContent = "This link didn't open"; $("sub").textContent = "Nothing was opened or saved";
    $("msg").textContent = WHY[e instanceof ShareError ? e.kind : "bad"]!;
  }
  $("title").focus();
})();
