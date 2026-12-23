// The search screen, live: the page is built once, then every keystroke redraws only the results (at most once per frame,
// however fast the person types), keeping the last results on screen until the new ones are ready, so nothing flickers
// or jumps. Keyword results are instant; meaning results merge in when the model answers (lib/hybrid.ts). The search
// box is a combobox over the results list: arrows pick a chat, Enter opens it at the matching message.
import "../../../assets/f-search.css";
import { kvGet, kvSet } from "../../../lib/db";
import { fuse, type Results } from "../../../lib/hybrid";
import { enterAction, escapeAction, keepPick, nextIndex, toggleSite } from "../../../lib/listnav";
import { SITE_IDS, SITE_NAMES, type SiteId } from "../../../lib/model";
import { dropChip, type Found, type Parsed, parseQuery } from "../../../lib/search";
import { getSeen } from "../../../lib/seen";
import { chats, index } from "../state";
import { h, plural, put, qInput, toast } from "../ui";
import { currentStatus, isOn, meaningQuery, passageText, refresh } from "../meaning";
import { meaningCard } from "./search-meaning";
import { recentSection } from "./recent";
import { emptyVault, groupCard } from "./search-cards";

export { messageHref } from "./search-cards";

const HIDE_KEY = "reading.hideSeen";
const SHOWN = 40;
const FIRST = 8;
const idle = (fn: (d?: IdleDeadline) => void) => (typeof requestIdleCallback === "function" ? requestIdleCallback(fn, { timeout: 400 }) : window.setTimeout(fn, 40));
const cancelIdle = (id: number) => { if (!id) return; if (typeof cancelIdleCallback === "function") cancelIdleCallback(id); else clearTimeout(id); };

interface Live { root: HTMLElement; update(force?: boolean): void; key(e: KeyboardEvent): boolean }
let live: Live | null = null;
let frame = 0, forceNext = false;

/** True while the search screen is on the page (then typing updates it in place instead of redrawing the screen). */
export const searchLive = () => !!live && live.root.isConnected;
/** Redraws the results on the next frame. Several calls before that frame become one. False when the screen is not up. */
export function scheduleSearch(force = false): boolean {
  if (!searchLive()) return false;
  forceNext ||= force;
  if (!frame) frame = requestAnimationFrame(() => { frame = 0; const f = forceNext; forceNext = false; live?.update(f); });
  return true;
}
/** Keys typed in the search box while results are up (arrows, Enter, Ctrl/Cmd+Enter, Escape). True when handled. */
export const searchKey = (e: KeyboardEvent) => (searchLive() ? live!.key(e) : false);
/** Alt+1..7 and the filter bar: a site filter on or off, written into the search box. */
export function toggleSiteFilter(site: SiteId) { qInput.value = toggleSite(qInput.value, site); if (!scheduleSearch()) location.hash = "#search"; }

export async function viewSearch() {
  live = null;
  if (!chats.length) { put(emptyVault()); return; }
  let hideSeen = (await kvGet<boolean>(HIDE_KEY)) === true;
  let seen = hideSeen ? await getSeen() : {};
  const on = await isOn();

  const present = new Set(chats.map((c) => c.site));
  const home = h("div", { class: "home" }, h("h1", {}, "Your vault"),
    h("p", { class: "muted" }, `${plural(chats.length, "chat")} from ${present.size} AI ${present.size === 1 ? "site" : "sites"}. Search by words, a site ("from claude") or a time ("last week"). Press `, h("kbd", {}, "?"), " for shortcuts."));
  const recent = h("div", { class: "home-recent" }, recentSection(5));
  const bar = h("div", { class: "site-bar", role: "group", "aria-label": "Only show chats from" },
    ...SITE_IDS.map((s, n) => present.has(s) ? h("button", { type: "button", class: "site-tog tap", "data-s": s, "aria-pressed": "false", title: `Only ${SITE_NAMES[s]} (Alt+${n + 1})`, onclick: () => toggleSiteFilter(s) },
      h("span", { class: "dot", "aria-hidden": "true" }), SITE_NAMES[s], h("kbd", { class: "k", "aria-hidden": "true" }, String(n + 1))) : null));
  const chipRow = h("div", { class: "chips", "aria-label": "Filters found in your search" });
  const status = h("p", { class: "muted small res-status", "aria-live": "polite" });
  const seenBox = h("input", { type: "checkbox", checked: hideSeen }) as HTMLInputElement;
  seenBox.addEventListener("change", async () => { hideSeen = seenBox.checked; await kvSet(HIDE_KEY, hideSeen); seen = hideSeen ? await getSeen() : {}; scheduleSearch(true); });
  const head = h("div", { class: "res-head" }, status, h("label", { class: "row small" }, seenBox, h("span", {}, "Hide chats I've opened")));
  const note = h("div", { class: "closest-host" });
  const list = h("ul", { class: "results", role: "listbox", id: "results", "aria-label": "Search results" });
  const box = h("div", { class: "res-box" }, note, list);
  const meaningHost = h("div", { class: "meaning-host" });
  const root = h("div", { class: "search-view" }, home, bar, chipRow, head, box, recent, meaningHost);
  put(root);
  qInput.setAttribute("role", "combobox");
  qInput.setAttribute("aria-controls", "results");
  qInput.setAttribute("aria-autocomplete", "list");

  let lastQ: string | null = null, picked = -1, ids: string[] = [], offer: boolean | null = null, meaningTimer = 0, asked = 0;

  let more = 0;   // the idle callback drawing the rest of the cards
  const pick = (n: number) => {
    picked = n;
    const opts = list.querySelectorAll<HTMLElement>("[role=option]");
    opts.forEach((o, k) => { o.setAttribute("aria-selected", String(k === n)); o.classList.toggle("sel", k === n); });
    const el = n >= 0 ? opts[n] : null;
    if (el) { qInput.setAttribute("aria-activedescendant", el.id); el.scrollIntoView({ block: "nearest" }); }
    else qInput.removeAttribute("aria-activedescendant");
  };
  const draw = (q: string, p: Parsed, r: Results, ms: number, waiting: boolean) => {
    let groups = r.groups;
    const hidden = hideSeen ? groups.filter((g) => seen[g.chat.id]).length : 0;
    if (hideSeen) groups = groups.filter((g) => !seen[g.chat.id]);
    groups = groups.slice(0, SHOWN);
    const msgs = groups.reduce((n, g) => n + g.total, 0);
    const has = !!q.trim();
    status.textContent = !has ? "" : groups.length
      ? `${plural(groups.length, "chat")} · ${plural(msgs, r.mode === "closest" ? "close message" : "message")} · ${ms} ms${waiting ? " · checking meaning…" : ""}${hidden ? ` · ${hidden} opened before, hidden` : ""}`
      : hidden ? `Only chats you've opened before match. Untick "Hide chats I've opened" to see them.` : waiting ? "No chat has these words · checking meaning…" : "No matches. Try fewer words, or remove a filter.";
    note.replaceChildren(...(has && r.mode === "closest" && groups.length ? [h("div", { class: "closest-note" }, h("h2", {}, "Closest matches"),
      h("p", { class: "small muted" }, r.meaning ? "No chat has all of these words. These come closest: they share some of your words or mean something similar." : "No chat has all of these words. These have some of them."))] : []));
    const prev = picked >= 0 ? ids[picked] ?? null : null;
    // the first cards fill the screen at once; the rest are drawn when the page is idle (or dropped if the next key
    // comes first), so a keystroke never waits for 40 cards
    cancelIdle(more);
    const shown = has ? groups : [];
    list.replaceChildren(...shown.slice(0, FIRST).map((g, n) => groupCard(g, p.text, `res-${n}`)));
    ids = shown.map((g) => g.chat.id);
    pick(keepPick(prev, ids));
    let next = FIRST;
    const rest = (d?: IdleDeadline) => {
      do { const g = shown[next]; if (!g) break; list.append(groupCard(g, p.text, `res-${next}`)); next++; } while (d && d.timeRemaining() > 3);
      if (picked >= FIRST && picked < next) pick(picked);
      if (next < shown.length) more = idle(rest);
    };
    if (shown.length > FIRST) more = idle(rest);
    home.hidden = recent.hidden = has;
    head.hidden = box.hidden = !has;
    qInput.setAttribute("aria-expanded", String(has && groups.length > 0));
  };
  const runMeaning = (q: string, p: Parsed, kw: Found, ms: number) => {
    clearTimeout(meaningTimer);
    // the model is asked once the typing pauses: a query costs a model run, the words are already on screen
    meaningTimer = window.setTimeout(async () => {
      const me = ++asked;
      try {
        if (currentStatus().phase === "off") await refresh();
        const m = await meaningQuery(p.text);
        if (me !== asked || q !== lastQ || !searchLive()) return;
        draw(q, p, fuse(index, kw, m, p.filters, { passage: (id) => passageText((x) => index.chat(x), id) }), ms, false);
      } catch { if (me === asked && q === lastQ && searchLive()) draw(q, p, fuse(index, kw, null, p.filters), ms, false); }
    }, 220);
  };
  const update = (force = false) => {
    const q = qInput.value;
    if (!force && q === lastQ) return;
    lastQ = q;
    const p = parseQuery(q);
    for (const b of bar.querySelectorAll<HTMLElement>(".site-tog")) b.setAttribute("aria-pressed", String(p.filters.sites.includes(b.dataset.s as SiteId)));
    chipRow.replaceChildren(...p.chips.filter((c) => c.kind !== "site").map((c) =>
      h("button", { class: "chip", type: "button", "aria-label": `Remove filter ${c.label}`, onclick: () => { qInput.value = dropChip(qInput.value, c); scheduleSearch(); } }, c.label, h("span", { class: "x", "aria-hidden": "true" }, "×"))));
    const t0 = performance.now();
    const kw = index.find(p.text, p.filters, 200);
    const first = fuse(index, kw, null, p.filters);
    const ms = Math.max(1, Math.round(performance.now() - t0));
    const waiting = on && !!p.text.trim();
    draw(q, p, first, ms, waiting);
    if (waiting) runMeaning(q, p, kw, ms);
    const want = !q.trim() || !kw.exact || kw.hits.length === 0;
    if (want !== offer) { offer = want; void meaningCard(want).then((card) => { if (offer === want) meaningHost.replaceChildren(...(card ? [card] : [])); }); }
  };
  const key = (e: KeyboardEvent): boolean => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      if (!ids.length) return false;
      pick(nextIndex(e.key, picked, ids.length));
      return true;
    }
    if (e.key === "Enter") {
      const el = picked >= 0 ? list.querySelectorAll<HTMLElement>("[role=option]")[picked] : undefined;
      const act = enterAction(e, picked, !!el?.dataset.url);
      if (act === "open-saved" && el?.dataset.href) { location.hash = el.dataset.href; return true; }
      if (act === "open-original" && el?.dataset.url) {
        h("a", { href: el.dataset.url, target: "_blank", rel: "noopener noreferrer" }).click();   // a new tab, as a click on the link would
        return true;
      }
      if (picked >= 0 && (e.ctrlKey || e.metaKey)) { toast("This chat has no link to its AI site. Press Enter to open the saved copy."); return true; }
      return false;
    }
    if (e.key === "Escape") {
      if (escapeAction(qInput.value) === "clear") { qInput.value = ""; scheduleSearch(); } else qInput.blur();
      return true;
    }
    return false;
  };
  live = { root, update, key };
  update(true);
}
