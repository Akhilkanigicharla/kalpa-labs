// The vault screen: search, chats, stars, code, prompts, import/backup, settings, Pro. Everything runs on this computer.
import "@fontsource/anek-latin/400.css";
import "@fontsource/anek-latin/600.css";
import "@fontsource/rozha-one/400.css";
import "../../assets/ui.css";
import { lock, passOk, unlock as unlockFile } from "../../lib/crypto";
import * as db from "../../lib/db";
import { demoChats } from "../../lib/demo";
import { chatToHtml, chatToJson, chatToMarkdown, mdToHtml, safeName, vaultZip } from "../../lib/export";
import { importFile, MAX_FILE } from "../../lib/importers";
import { type Chat, type Folder, firstLine, type Prompt, SITE_IDS, SITE_NAMES, type SiteId } from "../../lib/model";
import { FREE, needsCheck, OFFERS, PAYMENTS_ON, PRO_LINES, payUrl, proState, recheck, restoreFromPayment } from "../../lib/pro";
import { dropChip, parseQuery, snippet, VaultIndex } from "../../lib/search";
import { getSettings, type Settings, setSettings } from "../../lib/settings";
import { suggestTags } from "../../lib/tags";

// ---------- tiny DOM helper: text is always set as text, never parsed as HTML
type Kid = Node | string | null | undefined | false;
function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, unknown> = {}, ...kids: Kid[]): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v as EventListener);
    else if (k === "class") el.className = String(v);
    else if (k === "style") el.style.cssText = String(v);   // CSSOM, allowed by the strict CSP (a style attribute is not)
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  for (const c of kids) if (c !== null && c !== undefined && c !== false) el.append(c);
  return el;
}
const icon = (path: string) => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); s.innerHTML = path; return s; };
const STAR = '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>';
const main = document.getElementById("main") as HTMLElement;
const put = (...kids: Kid[]) => { for (const k of kids) if (k) main.append(k); };
const qInput = document.getElementById("q") as HTMLInputElement;
const day = (t: number) => new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
const siteBadge = (s: SiteId) => h("span", { class: "site", "data-s": s }, SITE_NAMES[s]);
const plural = (n: number, w: string) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;

// ---------- state
let settings: Settings;
let index = new VaultIndex();
let chats: Chat[] = [];
let folders: Folder[] = [];
let ready = false;
const isPro = () => proState(settings?.pro).pro;

async function reload() {
  [chats, folders] = await Promise.all([db.allChats(), db.allFolders()]);
  index = new VaultIndex(chats);
  ready = true;
  renderFolders();
}

// ---------- toasts with Undo (UX pattern 19: destructive actions get 10 s to take back)
function toast(text: string, opts: { undo?: () => void; bad?: boolean; ms?: number } = {}) {
  const host = document.getElementById("toasts") as HTMLElement;
  const t = h("div", { class: `toast${opts.bad ? " bad" : ""}` }, h("span", {}, text));
  if (opts.undo) t.append(h("button", { type: "button", onclick: () => { opts.undo?.(); t.remove(); } }, "Undo"));
  host.append(t);
  setTimeout(() => t.remove(), opts.ms ?? (opts.undo ? 10000 : 4000));
}
/** Every action that can fail says what happened and that nothing was lost (UX pattern 20). */
async function safely<T>(what: string, fn: () => Promise<T>): Promise<T | undefined> {
  try { return await fn(); } catch (e) {
    console.error(e);
    toast(`Couldn't ${what}. Your vault is safe; nothing was lost. Try again.`, { bad: true, ms: 7000 });
    return undefined;
  }
}
function download(name: string, data: BlobPart, type: string) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = h("a", { href: url, download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

// ---------- navigation (hash routes) + persistent nav (UX pattern 4)
function route(): { name: string; arg: string } {
  const [name = "search", arg = ""] = decodeURIComponent(location.hash.slice(1)).split("/");
  return { name: name || "search", arg };
}
function setNav(name: string) {
  for (const a of document.querySelectorAll<HTMLAnchorElement>("[data-nav]")) a.toggleAttribute("aria-current", a.dataset.nav === name || (name === "chat" && a.dataset.nav === "chats"));
  for (const a of document.querySelectorAll<HTMLAnchorElement>("[data-nav][aria-current]")) a.setAttribute("aria-current", "page");
}
async function render() {
  const { name, arg } = route();
  if (!settings.consent && name !== "welcome" && name !== "settings") { location.hash = "#welcome"; return; }
  setNav(name);
  main.replaceChildren();
  if (!ready && name !== "welcome") { main.append(h("div", { class: "stack", "aria-busy": "true" }, h("div", { class: "skel" }), h("div", { class: "skel" }), h("div", { class: "skel" }))); }
  if (!ready) await reload();
  main.replaceChildren();
  const views: Record<string, () => void | Promise<void>> = {
    welcome: viewWelcome, search: viewSearch, chats: () => viewChats(arg), chat: () => viewChat(arg), starred: viewStarred,
    snippets: viewSnippets, prompts: viewPrompts, import: viewImport, settings: viewSettings, pro: viewPro,
  };
  await (views[name] ?? viewSearch)();
  if (name !== "search") main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

// ---------- welcome + consent (Chrome Web Store: disclosure and a yes inside the extension, before any reading)
function viewWelcome() {
  const box = h("input", { type: "checkbox", id: "agree" }) as HTMLInputElement;
  const go = h("button", { class: "btn primary", type: "button", disabled: true }, "Start my vault");
  box.addEventListener("change", () => { go.toggleAttribute("disabled", !box.checked); });
  go.addEventListener("click", async () => { settings = await setSettings({ consent: true }); location.hash = "#search"; toast("Your vault is ready. Open any chat on an AI site and press Save."); });
  const demo = h("button", { class: "btn", type: "button" }, "Try it with 6 sample chats first");
  demo.addEventListener("click", async () => {
    settings = await setSettings({ consent: true });
    await safely("add the sample chats", async () => { for (const c of demoChats()) await db.saveChat(c, "demo"); await reload(); });
    location.hash = "#search";
  });
  put(
    h("section", { class: "hero" },
      h("h1", {}, "Every AI chat you've had, in one place you control"),
      h("p", {}, "Save chats from ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity and Copilot. Search all of them at once, star the answers you need, and export them. Your chats stay on this computer."),
    ),
    h("div", { class: "vine", "aria-hidden": "true" }),
    h("section", { class: "card stack" },
      h("h2", {}, "What this extension reads, in plain words"),
      h("ul", { class: "ticks" },
        h("li", {}, "It reads a chat only on those 7 AI sites, and only when you press Save, use the shortcut, or turn on auto-save for a site."),
        h("li", {}, "What it saves stays in this browser. No Kalpa Labs server, no analytics, no ads, and nothing is sold."),
        h("li", {}, "It never sends messages for you and never changes your chats on the AI site."),
        h("li", {}, "You can export or delete everything any time, from Settings."),
      ),
      h("label", { class: "check", for: "agree" }, box, h("span", {}, "I understand, and I'm happy for AI Chat Vault to save the chats I choose on this computer.")),
      h("div", { class: "row" }, go, demo),
      h("p", { class: "small muted" }, "Full details: Settings › Privacy."),
    ),
  );
}

// ---------- search (home)
let searchTimer = 0;
function viewSearch() {
  const q = qInput.value;
  const p = parseQuery(q);
  if (!chats.length) {
    put(emptyVault());
    return;
  }
  const chips = h("div", { class: "chips", "aria-label": "Filters found in your search" }, ...p.chips.map((c) =>
    h("button", { class: "chip", type: "button", "aria-label": `Remove filter ${c.label}`, onclick: () => { qInput.value = dropChip(qInput.value, c); render(); } }, c.label, h("span", { class: "x", "aria-hidden": "true" }, "×"))));
  const hits = index.search(p.text, p.filters, 60);
  const head = q.trim()
    ? h("p", { class: "muted small" }, hits.length ? `${plural(hits.length, "match")}${hits.length === 60 ? "+" : ""}` : "No matches. Try fewer words, or remove a filter.")
    : h("div", {}, h("h1", {}, "Your vault"), h("p", { class: "muted" }, `${plural(chats.length, "chat")} from ${new Set(chats.map((c) => c.site)).size} AI sites. Search by words, a site ("from claude") or a time ("last week").`));
  const list = h("ul", { class: "results" }, ...hits.map((hit) => h("li", {}, h("a", { class: "hit", href: `#chat/${encodeURIComponent(hit.chat.id)}${hit.i ? `/${hit.i}` : ""}` },
    h("div", { class: "card" },
      h("div", { class: "meta" }, siteBadge(hit.chat.site), h("span", {}, day(hit.chat.updatedAt)), hit.chat.pinned ? h("span", {}, "Pinned") : null),
      h("h3", {}, hit.chat.title),
      hit.prompt ? h("p", { class: "q" }, `You: ${firstLine(hit.prompt, 140)}`) : null,
      markTerms(h("p", { class: "a" }, snippet(hit.answer || hit.prompt, hit.terms)), hit.terms),
    )))));
  put(chips, head, list);
}
function markTerms(el: HTMLElement, terms: string[]): HTMLElement {
  if (!terms.length) return el;
  const text = el.textContent ?? "";
  const re = new RegExp(`(${terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  el.replaceChildren(...text.split(re).map((part, i) => (i % 2 ? h("mark", {}, part) : part)));
  return el;
}
function emptyVault() {
  return h("section", { class: "card empty stack" },
    icon('<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>'),
    h("h2", {}, "Your vault is empty"),
    h("p", { class: "muted" }, "Open a chat on ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity or Copilot and press the Save button at the bottom right, or press Alt+Shift+S."),
    h("div", { class: "row", style: "justify-content:center" },
      h("a", { class: "btn primary", href: "#import" }, "Import my chat history"),
      h("button", { class: "btn", type: "button", onclick: async () => { await safely("add the sample chats", async () => { for (const c of demoChats()) await db.saveChat(c, "demo"); await reload(); }); render(); } }, "Add 6 sample chats")),
  );
}

// ---------- chats list with bulk actions (UX patterns 10, 11, 12)
function viewChats(folderArg: string) {
  const selected = new Set<string>();
  const site = (new URLSearchParams(folderArg.split("?")[1] ?? "").get("site") ?? "") as SiteId | "";
  const folderId = folderArg.split("?")[0] || "";
  const shown = chats.filter((c) => (!folderId || (folderId === "none" ? !c.folderId : c.folderId === folderId)) && (!site || c.site === site));
  const folderName = folderId === "none" ? "No folder" : folders.find((f) => f.id === folderId)?.name;
  const siteSel = h("select", { "aria-label": "Show chats from" }, h("option", { value: "" }, "All sites"), ...SITE_IDS.map((s) => h("option", { value: s, selected: s === site }, SITE_NAMES[s])));
  siteSel.addEventListener("change", () => { location.hash = `#chats/${folderId}${siteSel.value ? `?site=${siteSel.value}` : ""}`; });
  const bar = h("div", { class: "bulk", hidden: true });
  const count = h("strong", {});
  const ids = () => [...selected];
  const moveSel = h("select", { "aria-label": "Move selected to folder" }, h("option", { value: "" }, "Move to…"), h("option", { value: "none" }, "No folder"), ...folders.map((f) => h("option", { value: f.id }, f.name)));
  moveSel.addEventListener("change", async () => {
    const to = moveSel.value === "none" ? null : moveSel.value;
    if (!moveSel.value) return;
    await safely("move the chats", async () => { for (const id of ids()) await db.updateChat(id, { folderId: to }); await reload(); });
    toast(`Moved ${plural(selected.size, "chat")}.`); render();
  });
  bar.append(count,
    moveSel,
    h("button", { class: "btn small", type: "button", onclick: async () => { const pick = chats.filter((c) => selected.has(c.id)); exportZip(pick); } }, "Export"),
    h("button", { class: "btn small danger", type: "button", onclick: async () => {
      const list = ids();
      await safely("delete the chats", async () => { await db.trashChats(list); await reload(); });
      render();
      toast(`Deleted ${plural(list.length, "chat")}.`, { undo: async () => { await db.undoTrash(list); await reload(); render(); toast("Brought back."); } });
    } }, "Delete"));
  const update = () => { bar.hidden = selected.size === 0; count.textContent = `${selected.size} selected`; };
  const all = h("input", { type: "checkbox", "aria-label": "Select all shown chats" }) as HTMLInputElement;
  all.addEventListener("change", () => { for (const b of main.querySelectorAll<HTMLInputElement>("input[data-id]")) { b.checked = all.checked; all.checked ? selected.add(b.dataset.id!) : selected.delete(b.dataset.id!); } update(); });
  put(
    h("div", { class: "row", style: "justify-content:space-between" }, h("h1", {}, folderName ?? "All chats"), h("div", { class: "row" }, siteSel, folderId && folderId !== "none" ? folderMenu(folderId) : null)),
    h("p", { class: "muted small" }, plural(shown.length, "chat")),
    bar,
    shown.length ? h("div", {}, h("label", { class: "check small" }, all, h("span", {}, "Select all")),
      h("ul", { class: "list" }, ...shown.map((c) => {
        const b = h("input", { type: "checkbox", "data-id": c.id, "aria-label": `Select ${c.title}` }) as HTMLInputElement;
        b.addEventListener("change", () => { b.checked ? selected.add(c.id) : selected.delete(c.id); update(); });
        return h("li", {}, b, h("div", {}, h("a", { href: `#chat/${encodeURIComponent(c.id)}` }, `${c.pinned ? "📌 " : ""}${c.title}`), h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, plural(c.messages.length, "message")), ...c.tags.slice(0, 3).map((t) => h("span", { class: "tag" }, t)))), h("span", { class: "when small muted" }, day(c.updatedAt)));
      })))
      : h("div", { class: "card empty" }, h("p", {}, folderId ? "No chats in this folder yet. Open a chat and choose this folder, or select chats in All chats and move them here." : "No chats yet."), h("a", { class: "btn", href: "#search" }, "Back to search")),
  );
}
function folderMenu(id: string) {
  const f = folders.find((x) => x.id === id);
  if (!f) return null;
  return h("div", { class: "row" },
    h("button", { class: "btn small", type: "button", onclick: async () => {
      const name = prompt("Folder name", f.name);   // a short rename box; delete uses Undo, never confirm()
      if (name?.trim()) { await db.renameFolder(id, name); await reload(); render(); }
    } }, "Rename"),
    h("button", { class: "btn small danger", type: "button", onclick: async () => {
      const inside = chats.filter((c) => c.folderId === id).map((c) => c.id);
      await db.removeFolder(id); await reload(); location.hash = "#chats";
      toast(`Folder "${f.name}" removed. Its ${plural(inside.length, "chat")} moved to No folder.`, { undo: async () => {
        await (await db.db()).put("folders", f);
        for (const cid of inside) await db.updateChat(cid, { folderId: id });
        await reload(); render();
      } });
    } }, "Remove folder"));
}
function renderFolders() {
  const box = document.getElementById("folders") as HTMLElement;
  const add = h("button", { class: "btn small", type: "button", style: "margin:8px 12px" }, "+ New folder");
  add.addEventListener("click", async () => {
    if (!isPro() && folders.length >= FREE.folders) { toast(`Free has ${FREE.folders} folders. Pro has as many as you like.`); location.hash = "#pro"; return; }
    const name = prompt("New folder name");
    if (name?.trim()) { const f = await db.addFolder(name); await reload(); location.hash = `#chats/${f.id}`; }
  });
  box.replaceChildren(h("h3", {}, "Folders"), ...folders.map((f) => h("a", { href: `#chats/${f.id}`, "data-nav": `folder-${f.id}` }, h("span", {}, f.name), h("span", { class: "muted small", style: "margin-left:auto" }, String(chats.filter((c) => c.folderId === f.id).length)))), h("a", { href: "#chats/none" }, h("span", {}, "No folder")), add);
}

// ---------- one chat
async function viewChat(arg: string) {
  const [rawId, at] = arg.split("/");
  const c = chats.find((x) => x.id === decodeURIComponent(rawId ?? ""));
  if (!c) { main.append(h("div", { class: "card empty" }, h("h2", {}, "This chat isn't in your vault"), h("p", { class: "muted" }, "It may have been deleted. Deleted chats stay in the trash for 30 days; use Undo right after deleting."), h("a", { class: "btn", href: "#search" }, "Back to search"))); return; }
  const title = h("h1", { contenteditable: "plaintext-only", spellcheck: "false", "aria-label": "Chat title (click to rename)" }, c.title);
  title.addEventListener("blur", async () => { const t = (title.textContent ?? "").trim(); if (t && t !== c.title) { await db.updateChat(c.id, { title: t }); await reload(); toast("Renamed. Saved."); } });   // autosave
  title.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); title.blur(); } });
  const folderSel = h("select", { "aria-label": "Folder" }, h("option", { value: "" }, "No folder"), ...folders.map((f) => h("option", { value: f.id, selected: f.id === c.folderId }, f.name)));
  folderSel.addEventListener("change", async () => { await db.updateChat(c.id, { folderId: folderSel.value || null }); await reload(); toast(folderSel.value ? `Moved to ${folderSel.selectedOptions[0]?.textContent}.` : "Removed from its folder."); });
  const pin = h("button", { class: "btn small", type: "button", "aria-pressed": String(c.pinned) }, c.pinned ? "Unpin" : "Pin to top");
  pin.addEventListener("click", async () => { await db.updateChat(c.id, { pinned: !c.pinned }); await reload(); render(); });
  const tagInput = h("input", { type: "text", placeholder: "Add a tag and press Enter", "aria-label": "Add a tag", maxlength: "30", style: "max-width:220px" }) as HTMLInputElement;
  tagInput.addEventListener("keydown", async (e) => {
    if (e.key !== "Enter") return;
    const t = tagInput.value.trim().toLowerCase().replace(/\s+/g, "-").slice(0, 30);
    if (t && !c.tags.includes(t)) { await db.updateChat(c.id, { tags: [...c.tags, t] }); await reload(); render(); }
  });
  const tags = h("div", { class: "tags" }, ...c.tags.map((t) => h("button", { class: "tag", type: "button", title: "Remove tag", onclick: async () => { await db.updateChat(c.id, { tags: c.tags.filter((x) => x !== t) }); await reload(); render(); } }, `${t} ×`)));
  if (isPro()) {
    const sug = suggestTags(chats, 4).get(c.id) ?? [];
    for (const s of sug) tags.append(h("button", { class: "tag suggest", type: "button", title: "Suggested from this chat: click to add", onclick: async () => { await db.updateChat(c.id, { tags: [...c.tags, s] }); await reload(); render(); } }, `+ ${s}`));
  }
  const exportRow = h("div", { class: "row" },
    h("button", { class: "btn small", type: "button", onclick: () => download(`${safeName(c.title)}.md`, chatToMarkdown(c, folders.find((f) => f.id === c.folderId)), "text/markdown") }, "Markdown"),
    h("button", { class: "btn small", type: "button", onclick: () => download(`${safeName(c.title)}.json`, chatToJson(c), "application/json") }, "JSON"),
    h("button", { class: "btn small", type: "button", onclick: () => { const w = window.open(URL.createObjectURL(new Blob([chatToHtml(c)], { type: "text/html" }))); if (!w) toast("Your browser blocked the print page. Allow pop-ups for this extension.", { bad: true }); } }, "Print or PDF"),
    c.url ? h("a", { class: "btn small", href: c.url, target: "_blank", rel: "noopener noreferrer" }, `Open in ${SITE_NAMES[c.site]}`) : null,
    h("button", { class: "btn small danger", type: "button", onclick: async () => {
      await db.trashChats([c.id]); await reload(); location.hash = "#chats";
      toast(`Deleted "${firstLine(c.title, 40)}".`, { undo: async () => { await db.undoTrash([c.id]); await reload(); location.hash = `#chat/${encodeURIComponent(c.id)}`; } });
    } }, "Delete"));
  const msgs = c.messages.map((m, i) => {
    const body = h("div", { class: "md" });
    body.innerHTML = mdToHtml(m.text);   // mdToHtml escapes all text and allows only http(s) links (tests/core.test.ts)
    for (const pre of body.querySelectorAll("pre")) {
      const b = h("button", { class: "copy", type: "button" }, "Copy");
      b.addEventListener("click", async () => { await navigator.clipboard.writeText(pre.textContent ?? ""); b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy"; }, 1500); });
      pre.append(b);
    }
    const star = m.role === "assistant" ? h("button", { class: "icon-btn", type: "button", "aria-pressed": String(!!m.starred), "aria-label": m.starred ? "Unstar this answer" : "Star this answer" }, icon(STAR)) : null;
    star?.addEventListener("click", async () => {
      const on = star.getAttribute("aria-pressed") !== "true";
      star.setAttribute("aria-pressed", String(on));   // optimistic (UX pattern 1); rolled back below if the save fails
      const ok = await safely("star this answer", () => db.starMessage(c.id, m.key, on));
      if (!ok) star.setAttribute("aria-pressed", String(!on)); else { await reload(); toast(on ? "Starred. Find it under Starred." : "Unstarred."); }
    });
    return h("article", { class: `msg ${m.role}`, id: `m${i}` }, h("header", {}, h("span", {}, m.role === "user" ? "You" : SITE_NAMES[c.site]), star), body);
  });
  put(
    h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, `Started ${day(c.createdAt)}`), h("span", {}, `Saved ${day(c.savedAt)}`), h("span", {}, plural(c.messages.length, "message"))),
    title,
    h("div", { class: "row", style: "margin:10px 0" }, folderSel, pin, tagInput),
    tags,
    h("div", { style: "margin:12px 0" }, exportRow),
    outline(c),
    ...msgs,
  );
  if (at) requestAnimationFrame(() => document.getElementById(`m${at}`)?.scrollIntoView({ block: "center" }));
}

/** Long chats get a list of the questions asked, each a jump to its place (idea: revivalstack/ai-chat-exporter, MIT). */
function outline(c: Chat): HTMLElement | null {
  const qs = c.messages.map((m, i) => ({ m, i })).filter(({ m }) => m.role === "user");
  if (qs.length < 4) return null;
  return h("details", { class: "outline card" }, h("summary", {}, `Questions in this chat (${qs.length})`),
    h("ol", {}, ...qs.map(({ m, i }) => h("li", {}, h("a", { href: `#chat/${encodeURIComponent(c.id)}/${i}` }, firstLine(m.text, 90))))));
}

// ---------- starred answers
function viewStarred() {
  const items = chats.flatMap((c) => c.messages.map((m, i) => ({ c, m, i })).filter((x) => x.m.starred));
  put(h("h1", {}, "Starred answers"), h("p", { class: "muted" }, "Answers you starred, from every AI site. Star one with the ☆ next to any answer."));
  if (!items.length) { main.append(h("div", { class: "card empty" }, icon(STAR), h("p", {}, "No starred answers yet. Open a chat and tap the star next to an answer you'll want again."))); return; }
  put(h("ul", { class: "results" }, ...items.map(({ c, m, i }) => h("li", {}, h("a", { class: "hit", href: `#chat/${encodeURIComponent(c.id)}/${i}` }, h("div", { class: "card" },
    h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, day(m.ts ?? c.updatedAt))), h("h3", {}, c.title),
    c.messages[i - 1]?.role === "user" ? h("p", { class: "q" }, `You: ${firstLine(c.messages[i - 1]!.text, 140)}`) : null,
    h("p", { class: "a" }, firstLine(m.text, 220))))))));
}

// ---------- code snippet library (Pro; Free shows the 10 newest)
function viewSnippets() {
  const all = chats.flatMap((c) => c.messages.flatMap((m, i) => m.code.map((k) => ({ c, i, ...k, ts: m.ts ?? c.updatedAt })))).sort((a, b) => b.ts - a.ts);
  const langs = [...new Set(all.map((s) => s.lang))].sort();
  const langSel = h("select", { "aria-label": "Language" }, h("option", { value: "" }, "All languages"), ...langs.map((l) => h("option", { value: l }, l)));
  const find = h("input", { type: "text", placeholder: "Find in code…", "aria-label": "Find in code" }) as HTMLInputElement;
  const list = h("div", { class: "stack" });
  const draw = () => {
    const q = find.value.toLowerCase();
    let shown = all.filter((s) => (!langSel.value || s.lang === langSel.value) && (!q || s.code.toLowerCase().includes(q)));
    const capped = !isPro() && shown.length > FREE.snippets;
    if (!isPro()) shown = shown.slice(0, FREE.snippets);
    list.replaceChildren(...shown.map((s) => {
      const pre = h("pre", {}, h("code", {}, s.code));
      const b = h("button", { class: "btn small", type: "button" }, "Copy");
      b.addEventListener("click", async () => { await navigator.clipboard.writeText(s.code); b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy"; }, 1500); });
      return h("div", { class: "card snip" }, h("div", { class: "row", style: "justify-content:space-between" }, h("div", { class: "meta" }, h("strong", {}, s.lang), siteBadge(s.c.site), h("a", { href: `#chat/${encodeURIComponent(s.c.id)}/${s.i}` }, firstLine(s.c.title, 50))), b), pre);
    }), capped ? h("p", { class: "notice" }, `Free shows your ${FREE.snippets} newest code blocks. `, h("a", { href: "#pro" }, "Pro searches every one.")) : "");
    if (!all.length) list.replaceChildren(h("div", { class: "card empty" }, h("p", {}, "Code from your chats shows up here automatically, ready to copy.")));
  };
  let t = 0;
  find.addEventListener("input", () => { clearTimeout(t); t = window.setTimeout(draw, 300); });   // debounced (UX pattern 7)
  langSel.addEventListener("change", draw);
  put(h("h1", {}, "Code"), h("p", { class: "muted" }, `${plural(all.length, "code block")} from your chats.`, isPro() ? "" : " ", isPro() ? null : h("span", { class: "lock" }, "Pro")), h("div", { class: "row", style: "margin:10px 0" }, find, langSel), list);
  draw();
}

// ---------- prompt library
async function viewPrompts() {
  const prompts = await db.allPrompts();
  const text = h("textarea", { placeholder: "Write or paste a prompt you use often…", "aria-label": "New prompt" }) as HTMLTextAreaElement;
  const err = h("p", { class: "field-error", hidden: true });
  const save = h("button", { class: "btn primary", type: "button" }, "Save prompt");
  save.addEventListener("click", async () => {
    if (!text.value.trim()) { err.hidden = false; err.textContent = "Write the prompt first."; return; }
    if (!isPro() && prompts.length >= FREE.prompts) { err.hidden = false; err.textContent = `Free keeps ${FREE.prompts} prompts. Pro keeps as many as you like.`; return; }
    await db.savePrompt({ text: text.value.trim() }); localStorage.removeItem("acv-draft"); render(); toast("Prompt saved.");
  });
  text.value = localStorage.getItem("acv-draft") ?? "";   // autosave the draft (UX pattern 6)
  text.addEventListener("input", () => localStorage.setItem("acv-draft", text.value));
  put(h("h1", {}, "Prompts"), h("p", { class: "muted" }, "Keep the prompts that work, and copy them into any AI site."),
    h("div", { class: "card stack" }, text, err, h("div", { class: "row" }, save, h("span", { class: "small muted" }, isPro() ? "" : `${prompts.length} of ${FREE.prompts} on Free`))),
    h("ul", { class: "results", style: "margin-top:16px" }, ...prompts.map((p: Prompt) => {
      const copy = h("button", { class: "btn small", type: "button" }, "Copy");
      copy.addEventListener("click", async () => { await navigator.clipboard.writeText(p.text); await db.savePrompt({ ...p, usedAt: Date.now() }); copy.textContent = "Copied"; });
      const del = h("button", { class: "btn small danger", type: "button" }, "Delete");
      del.addEventListener("click", async () => { await db.removePrompt(p.id); render(); toast("Prompt deleted.", { undo: async () => { await db.savePrompt(p); render(); } }); });
      return h("li", { class: "card" }, h("h3", { style: "font:600 16px var(--f-body)" }, p.title), h("p", { class: "small", style: "white-space:pre-wrap" }, p.text.length > 400 ? `${p.text.slice(0, 400)}…` : p.text), h("div", { class: "row" }, copy, del));
    })));
}

// ---------- import and backup
function exportZip(list: Chat[]) {
  if (!isPro()) { toast("Exporting many chats at once is part of Pro. One chat at a time is free, from the chat itself."); location.hash = "#pro"; return; }
  download(`AI Chat Vault ${new Date().toISOString().slice(0, 10)}.zip`, vaultZip(list, folders) as BlobPart, "application/zip");
}
function viewImport() {
  const input = h("input", { type: "file", accept: ".json,.zip,application/json,application/zip", multiple: true, id: "files" }) as HTMLInputElement;
  const out = h("div", { class: "stack", "aria-live": "polite" });
  input.addEventListener("change", async () => {
    const files = [...(input.files ?? [])];
    if (!files.length) return;
    out.replaceChildren(h("div", { class: "skel" }));
    let saved = 0, newOnes = 0, skipped = 0;
    const formats = new Set<string>();
    const errors: string[] = [];
    for (const f of files) {
      if (f.size > MAX_FILE) { errors.push(`${f.name}: bigger than 300 MB. Unzip it and choose the conversations file inside.`); continue; }
      try {
        const r = importFile(f.name, new Uint8Array(await f.arrayBuffer()));
        if (r.format !== "unknown") formats.add(r.format);
        skipped += r.skipped;
        for (const c of r.chats) { const s = await db.saveChat(c, "import"); saved++; if (s.created) newOnes++; }
        if (!r.chats.length) errors.push(`${f.name}: no chats found. Choose the export file from ChatGPT, Claude, Gemini (Takeout), DeepSeek, Grok or Perplexity.`);
      } catch { errors.push(`${f.name}: couldn't be read. Is it the export file, not damaged?`); }
    }
    await reload();
    out.replaceChildren(
      saved ? h("p", { class: "notice" }, `Imported ${plural(saved, "chat")} (${newOnes} new, ${saved - newOnes} updated) from ${[...formats].join(", ")}.`, skipped ? ` ${plural(skipped, "file")} inside were skipped.` : "") : "",
      ...errors.map((e) => h("p", { class: "field-error" }, e)),
      saved ? h("a", { class: "btn primary", href: "#search" }, "Search them now") : "",
    );
    input.value = "";
  });
  const pass = h("input", { type: "password", autocomplete: "new-password", placeholder: "Passphrase, 10+ characters", "aria-label": "Backup passphrase" }) as HTMLInputElement;
  const passErr = h("p", { class: "field-error", hidden: true });
  pass.addEventListener("blur", () => { passErr.hidden = !pass.value || passOk(pass.value); passErr.textContent = "Use at least 10 characters: a short sentence is easy to remember and hard to guess."; });   // validate on blur (UX pattern 9)
  const restoreIn = h("input", { type: "file", accept: ".json", id: "restoreFile" }) as HTMLInputElement;
  restoreIn.addEventListener("change", async () => {
    const f = restoreIn.files?.[0];
    if (!f) return;
    await safely("restore that backup", async () => {
      let data = JSON.parse(await f.text());
      if (data?.kind === "ai-chat-vault-locked") {
        const p = window.prompt("This backup is locked. Type its passphrase:") ?? "";
        try { data = JSON.parse(await unlockFile(data, p)); } catch { toast("Wrong passphrase, or the file was changed. Nothing was restored.", { bad: true }); return; }
      }
      const r = await db.restoreDump(data);
      await reload();
      toast(`Restored ${plural(r.chats, "chat")}. Nothing you already had was removed.`);
    });
    restoreIn.value = "";
  });
  put(
    h("h1", {}, "Import and backup"),
    h("section", { class: "card stack" },
      h("h2", {}, "Bring in your whole history"),
      h("p", {}, "Each AI site lets you download your own chats. Download yours, then choose the file here (zip or json; several at once is fine). Nothing is uploaded anywhere."),
      h("ul", { class: "small" },
        h("li", {}, "ChatGPT: Settings › Data controls › Export data (link by email)."),
        h("li", {}, "Claude: Settings › Privacy › Export data."),
        h("li", {}, "Gemini: Google Takeout › My Activity › Gemini Apps, JSON format."),
        h("li", {}, "DeepSeek: Settings › Data › Export. Grok: accounts.x.ai › Data. Perplexity: Settings › Account › Export (beta)."),
      ),
      h("label", { class: "btn primary", for: "files" }, "Choose export files"), input,
      out,
    ),
    h("section", { class: "card stack", style: "margin-top:16px" },
      h("h2", {}, "Backup"),
      h("p", {}, "A backup file of your whole vault: chats, folders, stars and prompts. Keep it somewhere safe; restoring never removes what you already have."),
      h("div", { class: "row" },
        h("button", { class: "btn", type: "button", onclick: async () => download(`AI Chat Vault backup ${new Date().toISOString().slice(0, 10)}.json`, JSON.stringify(await db.dump()), "application/json") }, "Download backup"),
        h("button", { class: "btn", type: "button", onclick: () => exportZip(chats) }, "Export all for Obsidian (zip)", isPro() ? null : h("span", { class: "lock" }, "Pro")),
      ),
      h("h3", {}, "Locked backup ", isPro() ? null : h("span", { class: "lock" }, "Pro")),
      h("p", { class: "small muted" }, "Locked with your own passphrase (AES-256). Nobody can open it without the passphrase, not even Kalpa Labs, so keep the passphrase somewhere safe."),
      h("div", { class: "row" }, pass, h("button", { class: "btn", type: "button", onclick: async () => {
        if (!isPro()) { location.hash = "#pro"; return; }
        if (!passOk(pass.value)) { passErr.hidden = false; pass.focus(); return; }
        await safely("make the locked backup", async () => download(`AI Chat Vault locked ${new Date().toISOString().slice(0, 10)}.json`, JSON.stringify(await lock(JSON.stringify(await db.dump()), pass.value)), "application/json"));
        pass.value = "";
      } }, "Download locked backup")), passErr,
      h("label", { class: "btn", for: "restoreFile" }, "Restore from a backup file"), restoreIn,
    ),
  );
  input.hidden = true; restoreIn.hidden = true;
}

// ---------- settings and privacy proof
async function viewSettings() {
  const pageBtn = h("input", { type: "checkbox", checked: settings.pageButton }) as HTMLInputElement;
  pageBtn.addEventListener("change", async () => { settings = await setSettings({ pageButton: pageBtn.checked }); toast("Saved."); });
  const autos = SITE_IDS.map((s) => {
    const b = h("input", { type: "checkbox", checked: settings.autoSave.includes(s) }) as HTMLInputElement;
    b.addEventListener("change", async () => { const set = new Set(settings.autoSave); b.checked ? set.add(s) : set.delete(s); settings = await setSettings({ autoSave: [...set] }); toast(b.checked ? `Auto-save on for ${SITE_NAMES[s]}.` : `Auto-save off for ${SITE_NAMES[s]}.`); });
    return h("label", { class: "check" }, b, h("span", {}, SITE_NAMES[s]));
  });
  const theme = h("select", { "aria-label": "Theme" }, ...(["system", "light", "dark"] as const).map((t) => h("option", { value: t, selected: settings.theme === t }, t === "system" ? "Match my computer" : t === "light" ? "Light" : "Dark")));
  theme.addEventListener("change", async () => { settings = await setSettings({ theme: theme.value as Settings["theme"] }); applyTheme(); });
  const perms = browser.runtime.getManifest();
  const confirmBox = h("input", { type: "text", placeholder: "Type DELETE", "aria-label": "Type DELETE to confirm" }) as HTMLInputElement;
  const wipe = h("button", { class: "btn danger", type: "button", disabled: true }, "Delete my whole vault");
  confirmBox.addEventListener("input", () => wipe.toggleAttribute("disabled", confirmBox.value.trim() !== "DELETE"));
  wipe.addEventListener("click", async () => {
    await safely("delete the vault", async () => { await db.trashChats(chats.map((c) => c.id)); await reload(); });
    toast("Everything was moved to the trash. It's emptied after 30 days.", { undo: async () => { const d = await db.db(); const ids = (await d.getAllKeys("trash")).map(String); await db.undoTrash(ids); await reload(); render(); } });
    render();
  });
  put(
    h("h1", {}, "Settings"),
    h("section", { class: "card stack" }, h("h2", {}, "Saving"),
      h("label", { class: "check" }, pageBtn, h("span", {}, "Show the small Save button on AI chat pages")),
      h("p", { class: "small muted" }, "Auto-save: save the chats you open on these sites by themselves, a few seconds after the reply finishes. Off until you turn a site on."), ...autos),
    h("section", { class: "card stack", style: "margin-top:16px" }, h("h2", {}, "Look"), theme),
    h("section", { class: "card stack", style: "margin-top:16px", id: "privacy" }, h("h2", {}, "Privacy, checked"),
      h("p", {}, "What this extension is allowed to do, read straight from its own manifest:"),
      h("ul", { class: "small" },
        h("li", {}, `Read pages only on: ${(perms.host_permissions ?? []).map((p: string) => p.replace(/^https:\/\/|\/\*$/g, "")).join(", ")}.`),
        h("li", {}, `Other permissions: ${(perms.permissions ?? []).join(", ")}. No "all websites", no "tabs", no history.`),
        h("li", {}, "Network: none, except Kalpa Labs' licence check, used only if you restore a Pro payment and allow it. It receives your payment ID, never a chat."),
        h("li", {}, "No analytics, no ads, no newsletter, no remote code."),
      ),
      h("p", { class: "small muted" }, "Your chats are saved in this browser's storage for this extension. Clearing browsing data doesn't remove them; uninstalling the extension does, so keep a backup.")),
    h("section", { class: "card stack", style: "margin-top:16px" }, h("h2", {}, "Delete everything"),
      h("p", { class: "small" }, "Moves every chat to the trash (kept 30 days, then gone for good)."), h("div", { class: "row" }, confirmBox, wipe),
      chats.some((c) => c.source === "demo") ? h("button", { class: "btn small", type: "button", onclick: async () => { const ids = chats.filter((c) => c.source === "demo").map((c) => c.id); await db.trashChats(ids); await reload(); render(); toast("Sample chats removed.", { undo: async () => { await db.undoTrash(ids); await reload(); render(); } }); } }, "Remove the 6 sample chats") : null),
  );
}

// ---------- Pro (payments switched off until Akhil says go)
function viewPro() {
  const st = proState(settings.pro);
  const pid = h("input", { type: "text", placeholder: "pay_… or pp_…", "aria-label": "Payment ID", autocomplete: "off", spellcheck: "false" }) as HTMLInputElement;
  const msg = h("p", { class: "small", "aria-live": "polite" });
  const restore = h("button", { class: "btn", type: "button" }, "Unlock with my payment ID");
  restore.addEventListener("click", async () => {
    restore.setAttribute("disabled", "");   // one request at a time (UX pattern 8)
    try {
      if (PAYMENTS_ON && !(await browser.permissions.request({ origins: ["https://kalpalabs.dpdns.org/*"] }))) { msg.textContent = "To check a payment, allow the extension to contact kalpalabs.dpdns.org. It sends only the payment ID."; return; }
      const r = await restoreFromPayment(pid.value);
      if (!r.ok) { msg.textContent = r.message; return; }
      settings = await setSettings({ pro: r.record });
      toast("Payment complete. Pro is on. Thank you!"); render();
    } finally { restore.removeAttribute("disabled"); }
  });
  const offers = (region: "in" | "intl") => OFFERS.filter((o) => o.region === region).map((o) => h("div", { class: "card offer stack" },
    h("div", {}, h("strong", {}, o.label)), h("div", { class: "price" }, o.price, h("span", { class: "small muted" }, ` ${o.per}`)), h("p", { class: "small muted" }, o.note),
    PAYMENTS_ON ? h("a", { class: "btn primary", href: payUrl(o.item), target: "_blank", rel: "noopener" }, `Get Pro ${o.label.toLowerCase()}`) : h("button", { class: "btn", type: "button", disabled: true }, "Opens soon")));
  put(
    h("h1", {}, st.pro ? "You have Pro" : "AI Chat Vault Pro"),
    st.pro ? h("p", { class: "notice" }, `Pro is on until ${day(st.endsAt!)}. Thank you for supporting a small Indian team.`) : st.reason === "ended" ? h("p", { class: "notice" }, `Your Pro ended on ${day(st.endsAt!)}. Everything you saved is still here.`) : null,
    h("ul", { class: "ticks" }, ...PRO_LINES.map((l) => h("li", {}, l))),
    h("p", { class: "small muted" }, "Free keeps working for good: saving, search, stars and single-chat exports are never limited. If Pro ends, nothing is deleted."),
    !PAYMENTS_ON ? h("p", { class: "notice" }, "Pro isn't on sale yet. Everything above that's free works fully now.") : null,
    h("h2", { style: "margin-top:16px" }, "In India"), h("div", { class: "offers" }, ...offers("in")),
    h("h2", { style: "margin-top:16px" }, "Outside India"), h("div", { class: "offers" }, ...offers("intl")),
    h("section", { class: "card stack", style: "margin-top:16px" }, h("h3", {}, "Already paid?"), h("p", { class: "small" }, "Paste the payment ID from your Razorpay email (starts pay_) or the PayPal success page (starts pp_). It also moves Pro to a new computer."), h("div", { class: "row" }, pid, restore), msg),
    h("p", { class: "small muted" }, "Kalpa Labs is the seller, not Google. Prices include all charges. Cancel any time from your receipt email; refunds follow our refund policy. Questions: hustlerlobo29@gmail.com"),
  );
}

// ---------- theme, keyboard, boot
function applyTheme() { if (settings.theme === "system") document.documentElement.removeAttribute("data-theme"); else document.documentElement.setAttribute("data-theme", settings.theme); }
document.getElementById("searchForm")!.addEventListener("submit", (e) => { e.preventDefault(); if (location.hash === "#search") render(); else location.hash = "#search"; });
qInput.addEventListener("input", () => {   // debounced; only jumps to results while the person is still in the search box
  clearTimeout(searchTimer);
  searchTimer = window.setTimeout(() => { if (route().name === "search") render(); else if (document.activeElement === qInput) location.hash = "#search"; }, 250);
});
document.addEventListener("keydown", (e) => {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName) || (e.target as HTMLElement).isContentEditable;
  if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing)) { e.preventDefault(); qInput.focus(); qInput.select(); }
  else if (e.key === "?" && !typing) (document.getElementById("help") as HTMLDialogElement).showModal();
  else if (e.key === "Escape" && document.activeElement === qInput && qInput.value) { qInput.value = ""; render(); }
});
window.addEventListener("hashchange", () => { if (route().name !== "search") clearTimeout(searchTimer); void render(); });   // a result clicked mid-typing stays open
window.addEventListener("unhandledrejection", () => toast("Something went wrong. Your vault is safe. Try again.", { bad: true }));
browser.storage.onChanged.addListener((_c, area) => { if (area === "local") void getSettings().then((s) => { settings = s; }); });

(async () => {
  settings = await getSettings();
  applyTheme();
  const params = new URLSearchParams(location.search);
  if (params.get("q")) { qInput.value = params.get("q")!; }
  await render();
  // daily Pro check (refunds end Pro); only when payments are on and a payment was restored
  if (settings.pro && needsCheck(settings.pro)) settings = await setSettings({ pro: await recheck(settings.pro) });
  // keep the vault fresh when a save happens in another tab
  browser.runtime.onMessage.addListener(() => undefined);
  setInterval(async () => { const n = (await db.allChats()).length; if (n !== chats.length) { await reload(); if (route().name === "search") render(); } }, 5000);
})();
