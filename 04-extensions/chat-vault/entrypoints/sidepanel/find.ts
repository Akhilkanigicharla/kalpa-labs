// The side panel's search: results as you type from the background's cached index (lib/bg-index.ts), so the panel never
// loads the whole vault. Same keys as the vault: arrows pick, Enter opens the chat at the matching message, Ctrl/Cmd+Enter
// opens it on its AI site, Esc clears then leaves the box, Ctrl/Cmd+K or / comes back to the box.
import { markParts } from "../../lib/highlight";
import { enterAction, escapeAction, keepPick, nextIndex } from "../../lib/listnav";
import { SITE_NAMES } from "../../lib/model";
import type { QuickHit } from "../../lib/omnibox";

type Kid = Node | string | null | undefined | false;
function el<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, ...kids: Kid[]): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (k === "class") e.className = v; else e.setAttribute(k, v);
  for (const c of kids) if (c) e.append(c);
  return e;
}
const marked = (text: string, terms: string[]) => { const s = el("span"); s.append(...markParts(text, terms).map((p) => (p.mark ? el("mark", {}, p.text) : p.text))); return s; };

async function ask(text: string): Promise<QuickHit[] | null> {
  try { return ((await browser.runtime.sendMessage({ type: "quick:search", text, limit: 8 })) as { hits?: QuickHit[] } | undefined)?.hits ?? []; }
  catch { return null; }
}

/** The Find section. `open(path)` opens an extension page in a new tab. */
export function findSection(open: (path: string) => void, total: () => string): { section: HTMLElement; focus(): void } {
  const q = el("input", { type: "search", placeholder: "Search your chats", "aria-label": "Search your saved chats", autocomplete: "off", enterkeyhint: "search",
    role: "combobox", "aria-controls": "spResults", "aria-autocomplete": "list", "aria-expanded": "false" });
  const list = el("ul", { class: "plain sp-results", role: "listbox", id: "spResults", "aria-label": "Results" });
  const status = el("p", { class: "small muted", "aria-live": "polite" }, total());
  let hits: QuickHit[] = [], picked = -1, asked = 0, timer = 0;
  const href = (x: QuickHit) => `/vault.html?q=${encodeURIComponent(q.value.trim())}#chat/${encodeURIComponent(x.chatId)}/${Math.max(0, x.i)}`;

  const pick = (n: number) => {
    picked = n;
    list.querySelectorAll<HTMLElement>("[role=option]").forEach((o, k) => { o.setAttribute("aria-selected", String(k === n)); });
    const o = n >= 0 ? list.querySelectorAll<HTMLElement>("[role=option]")[n] : undefined;
    if (o) { q.setAttribute("aria-activedescendant", o.id); o.scrollIntoView({ block: "nearest" }); } else q.removeAttribute("aria-activedescendant");
  };
  const draw = (next: QuickHit[], ms: number) => {
    const prev = picked >= 0 ? hits[picked]?.chatId ?? null : null;
    hits = next;
    list.replaceChildren(...hits.map((x, n) => {
      const a = el("a", { href: "#", class: "hit", tabindex: "-1" }, el("strong", {}, marked(x.title, x.terms)), el("span", { class: "small muted" }, ` · ${SITE_NAMES[x.site]}`), el("br"), el("span", { class: "small" }, marked(x.snippet, x.terms)));
      a.addEventListener("click", (e) => { e.preventDefault(); open(href(x)); });
      return el("li", { role: "option", id: `sp-${n}`, "aria-selected": "false" }, a);
    }));
    pick(keepPick(prev, hits.map((x) => x.chatId)));
    q.setAttribute("aria-expanded", String(hits.length > 0));
    status.textContent = !q.value.trim() ? total() : hits.length ? `${hits.length === 8 ? "Best 8 chats" : `${hits.length} ${hits.length === 1 ? "chat" : "chats"}`} · ${ms} ms · ↑↓ then Enter` : "No matches. Try fewer words.";
  };
  const run = async () => {
    const me = ++asked, text = q.value, t0 = performance.now();
    if (!text.trim()) { draw([], 0); return; }
    const r = await ask(text);
    if (me !== asked) return;   // a newer search is on its way; keep what is on screen until then
    if (r === null) { status.textContent = "Search isn't ready yet. Try again in a moment."; return; }
    draw(r, Math.max(1, Math.round(performance.now() - t0)));
  };
  q.addEventListener("input", () => { clearTimeout(timer); timer = window.setTimeout(run, 60); });
  q.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { if (hits.length) { e.preventDefault(); pick(nextIndex(e.key, picked, hits.length)); } return; }
    if (e.key === "Enter") {
      const x = hits[picked];
      const act = enterAction(e, picked, !!x?.url);
      if (act !== "none" && x) { e.preventDefault(); if (act === "open-saved") open(href(x)); else void browser.tabs.create({ url: x.url }); }
      return;
    }
    if (e.key === "Escape") { e.preventDefault(); if (escapeAction(q.value) === "clear") { q.value = ""; void run(); } else q.blur(); }
  });
  document.addEventListener("keydown", (e) => {
    const t = e.target as HTMLElement;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable;
    if (((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") || (!typing && e.key === "/")) { e.preventDefault(); q.focus(); q.select(); }
  });
  const section = el("section", { class: "stack" }, el("h2", {}, "Find"), q, status, list);
  return { section, focus: () => q.focus() };
}
