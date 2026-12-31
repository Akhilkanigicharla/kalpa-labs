// v0.4 (4 Dec 2026): one rich session list for the popup and the settings page.
// Each row shows site icons, name, counts and age; tapping it opens the tab list (with tab groups) where any single
// tab can be opened, plus Open here, Star, Copy links, Rename and Delete. Text only (textContent), never HTML.
// Why: every competitor (OneTab, Session Buddy, Toby, Tab Session Manager) shows the tabs inside a session with their
// icons and lets you open one; our v0.3 list showed only a name and a count (research/competitor-teardown-2026-12-04.md).
import { CAPS, restorable, type Session } from "./model";
import { LANG } from "./i18n-dom";
import { NOTE_MAX, TAG_LEN, TAG_MAX } from "./notes";
import { wireRestore } from "./restore-ui";
import { groupsOf } from "./share";
import { openSharePanel } from "./share-ui";

export type Row = { id: string; name: string; kind: string; createdAt: number; tabs: number; groups: number; windows: number; starred?: boolean; icons?: string[]; note?: string; tags?: string[] };
type Send = <T = Record<string, unknown>>(msg: object) => Promise<T & { ok: boolean; error?: string }>;
export interface ListOpts {
  send: Send;
  /** called after anything that changes the list (star, rename, delete) */
  refresh: () => void | Promise<void>;
  /** delete went through: show Undo */
  deleted: (row: Row) => void;
  /** extra buttons for the toolbar (the settings page adds "Edit tabs") */
  extra?: (row: Row) => HTMLButtonElement[];
  /** v2.9: how many saved sessions to draw before "Show all {n} sessions" (the popup sets 12; unset draws all) */
  limit?: number;
  /** how many tabs to draw before "Show all" */
  pageSize?: number;
  /** v0.5 usage insights (opt-in, see lib/telemetry.ts): which page the list is on, and the sender */
  where?: "popup" | "options";
  track?: (event: string, props?: Record<string, unknown>) => void;
}

const n = (x: number) => x.toLocaleString("en-US");
export const plural = (x: number, w: string) => `${n(x)} ${w}${x === 1 ? "" : "s"}`;
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string) => {
  const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e;
};
const button = (text: string, cls = "", label?: string) => { const b = el("button", cls, text); b.type = "button"; if (label) b.setAttribute("aria-label", label); return b; };

/** "just now", "12 min ago", "3 h ago", "Yesterday", "4 Dec" / "4 Dec 2025". */
export function relTime(t: number, now = Date.now()): string {
  const m = Math.round((now - t) / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  if (m < 24 * 60 && new Date(t).getDate() === new Date(now).getDate()) return `${Math.round(m / 60)} h ago`;
  const d = new Date(t), y = new Date(now); y.setDate(y.getDate() - 1);
  if (d.toDateString() === y.toDateString()) return "Yesterday";
  return d.toLocaleDateString(LANG === "en" ? "en-GB" : LANG, { day: "numeric", month: "short", ...(d.getFullYear() !== new Date(now).getFullYear() ? { year: "numeric" } : {}) });
}

export function hostOf(url: string): string { try { return new URL(url).host.replace(/^www\./, ""); } catch { return ""; } }

/** Site icon from Chrome's own cache (/_favicon/, no network). Firefox or a missing icon: a letter tile. */
export function favicon(url: string, size = 16): HTMLElement {
  const host = hostOf(url);
  const tile = el("span", "fav fav-letter", (host[0] ?? "•").toUpperCase()); tile.setAttribute("aria-hidden", "true");
  if (import.meta.env.BROWSER === "firefox" || !restorable(url)) return tile;
  // v2.9: the letter shows until the icon arrives, so a slow or off-screen icon never leaves an empty box
  const img = el("img", "fav fav-img"); img.alt = ""; img.width = size; img.height = size; img.decoding = "async";
  img.src = `${(browser.runtime.getURL as (p: string) => string)("/_favicon/")}?pageUrl=${encodeURIComponent(url)}&size=${size * 2}`;
  img.onerror = () => img.remove();
  tile.classList.add("fav-under"); tile.append(img);
  return tile;
}

const KIND: Record<string, string> = { auto: "Auto", import: "Imported" };
const GROUP_COLOR: Record<string, string> = { grey: "#5f6368", blue: "#1a73e8", red: "#d93025", yellow: "#f9ab00", green: "#188038", pink: "#d01884", purple: "#a142f4", cyan: "#007b83", orange: "#fa903e" };

/** Rows the person opened stay open when the list redraws (after Star, Rename, Undo…). */
const openIds = new Set<string>();
let showOlder = false;
let allKept = false;

/** v0.5.1: saved and imported sessions first; automatic snapshots folded under the newest one, so a day of 5-minute
 *  snapshots doesn't bury what the person saved on purpose. */
export function renderSessions(ul: HTMLElement, rows: Row[], o: ListOpts, empty = "Nothing saved yet.") {
  ul.replaceChildren(); ul.removeAttribute("aria-busy");
  if (!rows.length) { const li = el("li", "empty", empty); ul.append(li); return; }
  const kept = rows.filter((r) => r.kind !== "auto"), autos = rows.filter((r) => r.kind === "auto");
  const cut = o.limit && !allKept && kept.length > o.limit ? o.limit : kept.length;
  for (const r of kept.slice(0, cut)) ul.append(sessionRow(r, o));
  if (cut < kept.length) {
    const li = el("li", "more-row"); const b = button(`Show all ${kept.length} sessions`, "link more");
    b.onclick = () => { allKept = true; renderSessions(ul, rows, o, empty); };
    li.append(b); ul.append(li);
  }
  if (!autos.length) return;
  const head = el("li", "group-label", autos.length === 1 ? "Automatic snapshot" : `Automatic snapshots · newest of ${n(autos.length)}`);
  ul.append(head, sessionRow(autos[0]!, o));
  const older = autos.slice(1); if (!older.length) return;
  if (showOlder) for (const r of older) ul.append(sessionRow(r, o));
  const li = el("li", "more-row"); const b = button(showOlder ? "Hide older snapshots" : `Show ${plural(older.length, "older snapshot")}`, "link more");
  b.setAttribute("aria-expanded", String(showOlder));
  b.onclick = () => { showOlder = !showOlder; renderSessions(ul, rows, o, empty); };
  li.append(b); ul.append(li);
}

function sessionRow(r: Row, o: ListOpts): HTMLLIElement {
  const li = el("li", "sess"); if (r.starred) li.classList.add("starred");
  const head = el("div", "sess-head");
  const toggle = button("", "sess-toggle"); toggle.setAttribute("aria-expanded", "false");
  const bodyId = `body-${r.id}`; toggle.setAttribute("aria-controls", bodyId);
  const icons = el("span", `icons n${Math.min(4, Math.max(1, r.icons?.length ?? 1))}`); icons.setAttribute("aria-hidden", "true");
  for (const u of (r.icons ?? []).slice(0, 4)) icons.append(favicon(u));
  if (!r.icons?.length) icons.append(el("span", "fav fav-letter", "•"));
  const meta = el("span", "meta");
  const name = el("strong", "", r.name); name.title = r.name;
  const sub = el("span", "sub", [KIND[r.kind] ?? "", plural(r.tabs, "tab"), r.groups ? plural(r.groups, "group") : "", r.windows > 1 ? plural(r.windows, "window") : "", relTime(r.createdAt)].filter(Boolean).join(" · "));
  meta.append(name, sub);
  // v2.3 note and tags: the person's own words, never translated (translate="no"), shown as text only
  if (r.tags?.length) { const tg = el("span", "tag-row"); tg.setAttribute("translate", "no"); for (const t of r.tags) tg.append(el("span", "tag", `#${t}`)); meta.append(tg); }
  if (r.note) { const nt = el("span", "note-line", r.note.split("\n")[0]!); nt.setAttribute("translate", "no"); nt.title = r.note; meta.append(nt); }
  toggle.append(icons, meta);
  if (r.starred) { const s = el("span", "star-mark", "★"); s.setAttribute("aria-label", "Starred"); toggle.append(s); }
  const status = el("p", "sess-status"); status.setAttribute("role", "status"); status.setAttribute("aria-live", "polite");
  const open = button("Restore", "open");   // no fixed aria-label: its text changes ("Open 150 tabs?", "Open 3 anyway") and must be announced
  wireRestore(open, status, r.id, r.tabs, o.send);
  head.append(toggle, open);
  const body = el("div", "sess-body"); body.id = bodyId; body.hidden = true;
  li.append(head, status, body);
  let loaded = false;
  const setOpen = async (show: boolean, silent = false) => {
    body.hidden = !show; toggle.setAttribute("aria-expanded", String(show)); li.classList.toggle("open", show);
    if (show) openIds.add(r.id); else openIds.delete(r.id);
    if (show && !silent) o.track?.("session_opened", { where: o.where, tabs: r.tabs });
    if (show && !loaded) { loaded = true; await fillBody(body, r, o, status, name); }
  };
  toggle.onclick = () => void setOpen(body.hidden);
  if (openIds.has(r.id)) void setOpen(true, true);
  return li;
}

async function fillBody(body: HTMLElement, r: Row, o: ListOpts, status: HTMLElement, name: HTMLElement) {
  body.append(el("p", "hint", "Loading tabs…"));
  const g = await o.send<{ session: Session }>({ type: "session-get", id: r.id });
  body.replaceChildren();
  if (!g.ok || !g.session) { body.append(el("p", "hint warn", g.error || "Could not load this session.")); return; }
  const s = g.session;
  // toolbar
  const bar = el("div", "sess-bar");
  const here = button("Open here", "", `Open here: ${r.name}`);
  wireRestore(here, status, r.id, r.tabs, o.send, "Open here", undefined, { scope: "here" });
  const star = button(r.starred ? "Starred" : "Star", r.starred ? "star-btn on" : "star-btn", `${r.starred ? "Starred" : "Star"}: ${r.name}`);
  star.setAttribute("aria-pressed", String(!!r.starred)); star.title = r.starred ? "Starred: stays at the top and is never auto-deleted" : "Keep at the top; never auto-deleted";
  star.onclick = async () => { const x = await o.send<{ starred: boolean }>({ type: "star", id: r.id }); if (!x.ok) { status.textContent = x.error || "Could not star."; return; } await o.refresh(); };
  const copy = button("Copy links", "", `Copy links: ${r.name}`);
  copy.onclick = async () => {
    const lines = s.windows.flatMap((w) => w.tabs.map((t) => `${t.url} | ${t.title}`)).join("\n");
    try { await navigator.clipboard.writeText(lines); o.track?.("copied_links", { tabs: countOf(s) }); status.textContent = `Copied ${plural(countOf(s), "link")}. Paste into notes, email or another tab saver.`; }
    catch { status.textContent = "Could not copy. Use Export in Backups and settings."; }
  };
  // v2.7: share the whole session as one link (WhatsApp, Telegram, email, QR…); each tab group also has its own Share
  const share = button("Share", "share-open", `Share ${r.name}`);
  share.onclick = () => { if (body.querySelector(".share-panel")) return; void openSharePanel({ name: r.name, groups: groupsOf(s) }, { send: o.send, track: o.track, anchor: bar, onClose: () => share.focus() }); };
  // the spoken name is the visible text ("Edit note"), and the session name is read after it (axe label-content-name-mismatch)
  const noteBtn = button(r.note || r.tags?.length ? "Edit note" : "Add note");
  if (!name.id) name.id = `sess-name-${String(r.id).replace(/[^\w-]/g, "")}`;
  noteBtn.setAttribute("aria-describedby", name.id);
  noteBtn.onclick = () => noteEditor(r, o, body, bar, status, noteBtn);
  const ren = button("Rename", "", `Rename ${r.name}`);
  ren.onclick = () => rename(r, o, name, status, ren);
  const del = button("Delete", "danger", `Delete ${r.name}`);
  del.onclick = async () => { openIds.delete(r.id); const x = await o.send({ type: "delete", id: r.id }); if (!x.ok) { status.textContent = x.error || "Could not delete."; return; } o.deleted(r); await o.refresh(); };
  const tools = [here, star, noteBtn, copy, ren, share, ...(o.extra?.(r) ?? []), del];
  for (const b of tools) b.classList.add("act");
  bar.append(...tools);
  body.append(bar);
  // tab list
  const list = el("ul", "tabs"); list.setAttribute("aria-label", `Tabs in ${r.name}`);
  const limit = o.pageSize ?? 60; let drawn = 0; const total = countOf(s);
  const draw = (max: number) => {
    list.replaceChildren(); drawn = 0;
    s.windows.forEach((w, wi) => {
      if (drawn >= max) return;
      if (s.windows.length > 1) list.append(el("li", "win-label", `Window ${wi + 1} · ${plural(w.tabs.length, "tab")}`));
      let lastGroup: string | null | undefined;
      for (const t of w.tabs) {
        if (drawn >= max) return;
        if (t.groupKey && t.groupKey !== lastGroup) {
          const gr = w.groups.find((x) => x.key === t.groupKey);
          if (gr) {
            const h = el("li", "grp"); const dot = el("span", "dot"); dot.style.background = GROUP_COLOR[gr.color] ?? GROUP_COLOR.grey!; const gt = gr.title ? el("span", "grp-title", gr.title) : el("span", "", "Unnamed group"); h.append(dot, gt);
            // spoken name = visible text ("Share group"), group name read after it (axe label-content-name-mismatch)
            gt.id = `grp-${String(r.id)}-${wi}-${String(gr.key)}`.replace(/[^\w-]/g, "");
            const sg = button("Share group", "link grp-share"); sg.setAttribute("aria-describedby", gt.id);
            const only = { wi, key: gr.key };
            sg.onclick = () => {
              if (h.nextElementSibling?.classList.contains("share-li")) return;
              const holder = el("li", "share-li"); h.after(holder);
              void openSharePanel({ name: gr.title || r.name, groups: groupsOf(s, only) }, { send: o.send, track: o.track, into: holder, onClose: () => { holder.remove(); sg.focus(); } });
            };
            h.append(sg); list.append(h);
          }
        }
        lastGroup = t.groupKey;
        list.append(tabItem(t.url, t.title, !!t.pinned, !!t.groupKey, () => o.track?.("tab_opened", { where: o.where }))); drawn++;
      }
    });
    if (drawn < total) { const more = button(`Show all ${n(total)} tabs`, "link more"); more.onclick = () => draw(CAPS.tabs); const li = el("li"); li.append(more); list.append(li); }
  };
  draw(limit);
  body.append(list);
}

function tabItem(url: string, title: string, pinned: boolean, grouped: boolean, opened?: () => void): HTMLLIElement {
  const li = el("li", grouped ? "in-grp" : "");
  const ok = restorable(url);
  const b = button("", "tab");   // the visible title + site is the name (voice control says what it sees)
  b.disabled = !ok; b.title = ok ? url : `${url} (this kind of page can't be reopened)`;
  const text = el("span", "tab-text");
  text.append(el("span", "tab-title", title || url), el("span", "tab-host", `${hostOf(url) || url.slice(0, 60)}${pinned ? " · pinned" : ""}`));
  b.append(favicon(url), text);
  b.onclick = () => { opened?.(); void browser.tabs.create({ url, active: true }); };
  li.append(b);
  return li;
}

/** v2.3: a small form under the toolbar. Saving with both fields empty removes the note and tags. */
function noteEditor(r: Row, o: ListOpts, body: HTMLElement, bar: HTMLElement, status: HTMLElement, btn: HTMLButtonElement) {
  if (body.querySelector(".note-form")) { body.querySelector<HTMLTextAreaElement>(".note-form textarea")?.focus(); return; }
  const form = el("form", "note-form"); form.noValidate = true;
  const id = `note-${r.id}`;
  const l1 = el("label", "", "Note"); l1.htmlFor = `${id}-text`;
  const ta = el("textarea", ""); ta.id = `${id}-text`; ta.maxLength = NOTE_MAX; ta.rows = 3; ta.value = r.note ?? ""; ta.placeholder = "What is this session for?";
  const l2 = el("label", "", `Tags (up to ${TAG_MAX}, separated by commas)`); l2.htmlFor = `${id}-tags`;
  const tg = el("input", ""); tg.id = `${id}-tags`; tg.type = "text"; tg.maxLength = TAG_MAX * (TAG_LEN + 2); tg.value = (r.tags ?? []).join(", "); tg.placeholder = "e.g. work, research"; tg.autocomplete = "off";
  const left = el("span", "hint count", ""); const upd = () => { left.textContent = `${n(NOTE_MAX - ta.value.length)} characters left`; }; upd(); ta.oninput = upd;
  const save = button("Save note", "primary"); save.type = "submit";
  const cancel = button("Cancel", "ghost");
  const row = el("div", "note-row"); row.append(save, cancel);
  form.append(l1, ta, left, l2, tg, row);
  bar.after(form); ta.focus(); btn.disabled = true;
  const close = () => { form.remove(); btn.disabled = false; btn.focus(); };
  cancel.onclick = close;
  form.onkeydown = (e) => { if (e.key === "Escape") { e.stopPropagation(); close(); } };
  form.onsubmit = async (e) => {
    e.preventDefault(); save.disabled = true;   // one save at a time (UX pattern 8)
    const x = await o.send<{ note: string; tags: string[] }>({ type: "note-set", id: r.id, text: ta.value, name: tg.value });
    save.disabled = false;
    if (!x.ok) { status.textContent = x.error || "Could not save the note. Your text is still here."; return; }   // the form stays, nothing typed is lost (pattern 20)
    status.textContent = x.note || x.tags?.length ? "Note saved." : "Note and tags removed.";
    o.track?.("note_saved");
    await o.refresh();
  };
}

function rename(r: Row, o: ListOpts, name: HTMLElement, status: HTMLElement, btn: HTMLButtonElement) {
  // The field sits beside the row's toggle button, never inside it (a click in the field must not fold the row).
  const toggle = name.closest<HTMLElement>(".sess-toggle"); if (!toggle) return;
  const input = el("input", "rename"); input.type = "text"; input.maxLength = 200; input.value = r.name; input.setAttribute("aria-label", "New name");
  btn.hidden = true; toggle.hidden = true; toggle.after(input); input.focus(); input.select();
  let done = false;
  const finish = async (save: boolean) => {
    if (done) return; done = true;
    const v = input.value.trim();
    if (save && v && v !== r.name) {
      const x = await o.send({ type: "rename", id: r.id, name: v, scope: "quiet" });
      if (!x.ok) status.textContent = x.error || "Could not rename.";
      await o.refresh(); return;
    }
    input.remove(); toggle.hidden = false; btn.hidden = false;
  };
  input.onkeydown = (e) => { if (e.key === "Enter") void finish(true); if (e.key === "Escape") { e.stopPropagation(); void finish(false); } };
  input.onblur = () => void finish(true);
}

const countOf = (s: Session) => s.windows.reduce((a, w) => a + w.tabs.length, 0);
