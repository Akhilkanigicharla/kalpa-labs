// chat screen of the vault.
import * as db from "../../../lib/db";
import { type Chat, firstLine, SITE_NAMES, } from "../../../lib/model";
import { chats, folders, index, isPro, reload, render, } from "../state";
import { day, download, h, icon, main, plural, put, qInput, safely, siteBadge, STAR, toast, } from "../ui";
import { chatToHtml, chatToJson, chatToMarkdown, mdToHtml, safeName } from "../../../lib/export";
import { suggestTags } from "../../../lib/tags";
import { highlightTerms, markIn } from "../../../lib/highlight";
import { parseQuery } from "../../../lib/search";
import { markSeen } from "../../../lib/seen";
import { folderOptions } from "./chats";
import { moreMenu } from "./chat-menu";

const PIN = '<path d="M9 4h6l-1 6 3 3v2H7v-2l3-3z"/><path d="M12 15v5"/>';
const COPY = '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a1 1 0 0 1 1-1h10"/>';
import { moveChat } from "../locks";
import { chatActions, chatBottom, chatTop, each, msgExtras } from "../hooks";

// ---------- one chat
export async function viewChat(arg: string) {
  const [rawId, at] = arg.split("/");
  const c = chats.find((x) => x.id === decodeURIComponent(rawId ?? ""));
  if (!c) { main.append(h("div", { class: "card empty" }, h("h2", {}, "This chat isn't in your vault"), h("p", { class: "muted" }, "It may have been deleted. Deleted chats stay in the trash for 30 days; use Undo right after deleting."), h("a", { class: "btn", href: "#search" }, "Back to search"))); return; }
  const title = h("h1", { contenteditable: "plaintext-only", spellcheck: "false", "aria-label": "Chat title (click to rename)" }, c.title);
  title.addEventListener("blur", async () => { const t = (title.textContent ?? "").trim(); if (t && t !== c.title) { await db.updateChat(c.id, { title: t }); await reload(); toast("Renamed. Saved."); } });   // autosave
  title.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); title.blur(); } });
  const folderSel = h("select", { "aria-label": "Folder" }, h("option", { value: "" }, "No folder"), ...folderOptions().map((o) => { if (o.value === c.folderId) o.selected = true; return o; }));
  folderSel.addEventListener("change", async () => { const no = await moveChat(c.id, folderSel.value || null); await reload(); if (no) { toast(no, { bad: true }); render(); return; } toast(folderSel.value ? `Moved to ${folderSel.selectedOptions[0]?.textContent}.` : "Removed from its folder."); });
  const pin = h("button", { class: "btn small", type: "button", "aria-pressed": String(c.pinned), title: "Keep this chat at the top of your lists" }, icon(PIN), c.pinned ? "Pinned" : "Pin");
  pin.addEventListener("click", async () => { await db.updateChat(c.id, { pinned: !c.pinned }); await reload(); render(); toast(c.pinned ? "Unpinned." : "Pinned to the top."); });
  const tagInput = h("input", { type: "text", placeholder: "+ Add tag", "aria-label": "Add a tag, then press Enter", maxlength: "30", class: "tag-input" }) as HTMLInputElement;
  tagInput.addEventListener("keydown", async (e) => {
    if (e.key !== "Enter") return;
    const t = tagInput.value.trim().toLowerCase().replace(/\s+/g, "-").slice(0, 30);
    if (t && !c.tags.includes(t)) { await db.updateChat(c.id, { tags: [...c.tags, t] }); await reload(); render(); }
  });
  const tags = h("div", { class: "tags" }, ...c.tags.map((t) => h("button", { class: "tag", type: "button", "aria-label": `Remove tag ${t}`, onclick: async () => { await db.updateChat(c.id, { tags: c.tags.filter((x) => x !== t) }); await reload(); render(); } }, `${t} ×`)), tagInput);
  if (isPro()) {
    const sug = suggestTags(chats, 3).get(c.id) ?? [];
    for (const s of sug) tags.append(h("button", { class: "tag suggest", type: "button", title: "Suggested from this chat: click to add", onclick: async () => { await db.updateChat(c.id, { tags: [...c.tags, s] }); await reload(); render(); } }, `+ ${s}`));
  }
  const md = () => chatToMarkdown(c, folders.find((f) => f.id === c.folderId));
  const copy = h("button", { class: "btn small", type: "button" }, icon(COPY), "Copy");
  copy.addEventListener("click", async () => { const ok = await safely("copy the chat", () => navigator.clipboard.writeText(md())); if (ok !== undefined) toast("Copied the whole chat as Markdown."); });
  const del = h("button", { type: "button", class: "danger-item", onclick: async () => {
    await db.trashChats([c.id]); await reload(); location.hash = "#chats";
    toast(`Deleted "${firstLine(c.title, 40)}".`, { undo: async () => { await db.undoTrash([c.id]); await reload(); location.hash = `#chat/${encodeURIComponent(c.id)}`; } });
  } }, "Delete chat");
  const actions = h("div", { class: "row chat-actions", role: "group", "aria-label": "Chat actions" },
    c.url ? h("a", { class: "btn small primary", href: c.url, target: "_blank", rel: "noopener noreferrer" }, `Open in ${SITE_NAMES[c.site]}`) : null,
    copy, pin,
    moreMenu("More", [
      h("button", { type: "button", onclick: () => download(`${safeName(c.title)}.md`, md(), "text/markdown") }, "Download as Markdown"),
      h("button", { type: "button", onclick: () => download(`${safeName(c.title)}.json`, chatToJson(c), "application/json") }, "Download as JSON"),
      h("button", { type: "button", onclick: () => { const w = window.open(URL.createObjectURL(new Blob([chatToHtml(c)], { type: "text/html" }))); if (!w) toast("Your browser blocked the print page. Allow pop-ups for this extension.", { bad: true }); } }, "Print or save as PDF"),
      ...chatActions.map((fn) => { try { return (fn(c) as HTMLElement | null | undefined) ?? null; } catch { return null; } }),
      "sep", del,
    ]));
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
    const extras = msgExtras.map((fn) => { try { return fn(c, m, i) ?? null; } catch { return null; } });
    return h("article", { class: `msg ${m.role}`, id: `m${i}`, "data-key": m.key }, h("header", {}, h("span", {}, m.role === "user" ? "You" : SITE_NAMES[c.site]), star), body, ...extras);
  });
  put(
    h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, `Started ${day(c.createdAt)}`), h("span", {}, `Saved ${day(c.savedAt)}`), h("span", {}, plural(c.messages.length, "message"))),
    title,
    actions,
    h("div", { class: "row chat-org" }, folderSel, tags),
    ...(await each(chatTop, c)),
    outline(c),
    ...msgs,
    ...(await each(chatBottom, c)),
  );
  void markSeen(c.id);
  // Exact-message jump: open at the message, mark the searched words, and step through every match in this chat.
  const q = parseQuery(qInput.value).text;
  const matches = q ? index.matchesIn(c.id, q) : [];
  for (const m of matches) { const el = document.getElementById(`m${m.i}`); if (el) markIn(el.querySelector(".md") ?? el, highlightTerms(m.terms, q)); }
  if (matches.length) put(matchBar(matches.map((m) => m.i), at ? Number(at) : matches[0]!.i));
  if (at) requestAnimationFrame(() => focusMsg(Number(at)));
}

function focusMsg(i: number) {
  const el = document.getElementById(`m${i}`);
  if (!el) return;
  el.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash");
}
/** "Match 2 of 7" bar; n / N, Enter / Shift+Enter or the arrows move between matches. */
function matchBar(list: number[], start: number) {
  let k = Math.max(0, list.indexOf(start));
  const label = h("span", { "aria-live": "polite" });
  const show = () => { label.textContent = `Match ${k + 1} of ${list.length}`; focusMsg(list[k]!); };
  const step = (d: number) => { k = (k + d + list.length) % list.length; show(); };
  const bar = h("div", { class: "match-bar", role: "toolbar", "aria-label": "Matches in this chat" }, label,
    h("span", { class: "small muted mb-keys", "aria-hidden": "true" }, h("kbd", {}, "n"), " ", h("kbd", {}, "N")),
    h("button", { class: "icon-btn", type: "button", "aria-label": "Previous match", onclick: () => step(-1) }, "↑"),
    h("button", { class: "icon-btn", type: "button", "aria-label": "Next match", onclick: () => step(1) }, "↓"),
    h("button", { class: "icon-btn", type: "button", "aria-label": "Close", onclick: () => { bar.remove(); document.removeEventListener("keydown", keys); } }, "×"));
  const keys = (e: KeyboardEvent) => {
    if (!bar.isConnected) { document.removeEventListener("keydown", keys); return; }
    if (/^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName) || (e.target as HTMLElement).isContentEditable) return;
    if (e.ctrlKey || e.metaKey || e.altKey || document.querySelector("dialog[open]")) return;
    if (e.key === "n") step(1); else if (e.key === "N") step(-1);
    // Enter steps too, unless it is meant for a link, a button or a menu that has the focus
    else if (e.key === "Enter" && !(e.target as HTMLElement).closest("a,button,summary,[role=menuitem],[tabindex]:not(main)")) { e.preventDefault(); step(e.shiftKey ? -1 : 1); }
  };
  document.addEventListener("keydown", keys);
  label.textContent = `Match ${k + 1} of ${list.length}`;
  return bar;
}

/** Long chats get a list of the questions asked, each a jump to its place (idea: revivalstack/ai-chat-exporter, MIT). */
export function outline(c: Chat): HTMLElement | null {
  const qs = c.messages.map((m, i) => ({ m, i })).filter(({ m }) => m.role === "user");
  if (qs.length < 4) return null;
  return h("details", { class: "outline card" }, h("summary", {}, `Questions in this chat (${qs.length})`),
    h("ol", {}, ...qs.map(({ m, i }) => h("li", {}, h("a", { href: `#chat/${encodeURIComponent(c.id)}/${i}` }, firstLine(m.text, 90))))));
}

