// Features 3 (nested + smart folders), 4 (auto-organise), 12 (private folder lock).
import "../../../assets/f-organise.css";
import * as db from "../../../lib/db";
import { limitsFor } from "../../../lib/folders";
import type { SavedSearch } from "../../../lib/model";
import { parseQuery } from "../../../lib/search";
import { kvGet, kvSet } from "../../../lib/db";
import { proposeGroups } from "../../../lib/organise";
import { chats, folders, index, isPro, reload, render } from "../state";
import { h, plural, put, qInput, safely, toast } from "../ui";
import { nav, routes, sidebar } from "../hooks";

// ---------- smart folders: a saved search that stays up to date
const count = (s: SavedSearch) => { const p = parseQuery(s.query); return new Set(index.search(p.text, p.filters, 500).map((x) => x.chat.id)).size; };
sidebar.push(async () => {
  const list = await db.allSearches();
  const box = h("div", { class: "smart" }, h("h3", {}, "Smart folders"));
  const ul = h("ul", { class: "smart-list" }, ...list.map((s) => {
    const open = h("a", { href: "#search", title: s.query, onclick: () => { qInput.value = s.query; if (location.hash === "#search") void render(); } }, h("span", { class: "fname" }, s.name), h("span", { class: "muted small fcount" }, String(count(s))));
    const del = h("button", { class: "icon-btn small", type: "button", "aria-label": `Remove smart folder ${s.name}` }, "×");
    del.addEventListener("click", async () => { await db.removeSearch(s.id); await refresh(); toast(`Removed "${s.name}".`, { undo: async () => { await db.saveSearch(s); await refresh(); } }); });
    return h("li", {}, open, del);
  }));
  const form = h("form", { class: "smart-add", hidden: true }) as HTMLFormElement;
  const name = h("input", { type: "text", maxlength: "60", placeholder: "Name it", "aria-label": "Name for this smart folder" }) as HTMLInputElement;
  form.append(name, h("button", { class: "btn small primary", type: "submit" }, "Save"));
  const add = h("button", { class: "btn small", type: "button", style: "margin:8px 12px" }, "+ Save current search");
  add.addEventListener("click", () => {
    if (!qInput.value.trim()) { toast("Type a search first, for example \u201csql from deepseek\u201d, then save it here."); qInput.focus(); return; }
    if (list.length >= limitsFor(isPro()).smart) { toast(`Free has ${limitsFor(false).smart} smart folders. Pro has as many as you like.`); location.hash = "#pro"; return; }
    form.hidden = false; add.hidden = true; name.value = qInput.value.trim().slice(0, 40); name.focus(); name.select();
  });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const s = await db.saveSearch({ name: name.value, query: qInput.value });
    await refresh(); toast(`Saved "${s.name}". It updates by itself as you save chats.`);
  });
  box.append(list.length ? ul : h("p", { class: "small muted", style: "margin:0 12px" }, "Save any search to keep it here."), form, add);
  return box;
});
async function refresh() { document.dispatchEvent(new Event("cv:sidebar")); }


// ---------- auto-organise (Pro): preview, change, apply, and one Undo for all of it
const UNDO = "organise.undo";
interface UndoSnap { at: number; moves: [string, string | null][]; made: string[] }
nav.push({ id: "organise", label: "Auto-organise", icon: '<path d="M4 6h7M4 12h10M4 18h6"/><path d="m16 4 1.5 3L21 8.5 17.5 10 16 13l-1.5-3L11 8.5 14.5 7z"/>', pro: true });
routes.organise = async () => {
  const all = (await kvGet<boolean>("organise.all")) === true;
  const groups = proposeGroups(chats, folders, { all });
  const undo = await kvGet<UndoSnap>(UNDO);
  const allBox = h("input", { type: "checkbox", checked: all }) as HTMLInputElement;
  allBox.addEventListener("change", async () => { await kvSet("organise.all", allBox.checked); void render(); });
  put(h("h1", {}, "Auto-organise"),
    h("p", { class: "muted" }, "Your chats grouped by topic, worked out on this computer. Check the groups, untick anything that doesn't fit, rename a folder if you like, then apply. One click undoes it all."),
    h("label", { class: "row small" }, allBox, h("span", {}, "Also regroup chats that are already in a folder")),
    undo ? h("div", { class: "card row", style: "justify-content:space-between;margin:12px 0" }, h("span", {}, `Last organised ${new Date(undo.at).toLocaleString()}: ${plural(undo.moves.length, "chat")} moved.`),
      h("button", { class: "btn small", type: "button", onclick: () => undoAll(undo) }, "Undo it all")) : null);
  if (!groups.length) { put(h("div", { class: "card empty" }, h("p", {}, "Nothing to group right now. Save more chats, or tick the box above to include chats already in folders."))); return; }
  const pro = isPro();
  const shown = pro ? groups : groups.slice(0, 1);
  const picks = shown.map((g) => ({ g, name: h("input", { type: "text", value: g.name, maxlength: "60", "aria-label": "Folder name", disabled: !!g.folderId }) as HTMLInputElement, on: new Set(g.chatIds) }));
  put(...picks.map(({ g, name, on }) => h("section", { class: "card org-group" },
    h("div", { class: "row", style: "justify-content:space-between" }, name, h("span", { class: "muted small" }, g.folderId ? "Existing folder" : "New folder", ` · ${plural(g.chatIds.length, "chat")} · ${g.terms.join(", ")}`)),
    h("ul", { class: "org-list" }, ...g.chatIds.map((id) => {
      const c = chats.find((x) => x.id === id)!;
      const b = h("input", { type: "checkbox", checked: true, "aria-label": `Include ${c.title}` }) as HTMLInputElement;
      b.addEventListener("change", () => { b.checked ? on.add(id) : on.delete(id); });
      return h("li", {}, h("label", { class: "row" }, b, h("span", {}, c.title)));
    })))));
  if (!pro) { put(h("div", { class: "card pro-note" }, h("p", {}, `Pro groups all ${plural(groups.length, "topic")} and files them for you in one click.`), h("a", { class: "btn primary", href: "#pro" }, "See Pro"))); return; }
  const apply = h("button", { class: "btn primary", type: "button" }, "Apply");
  apply.addEventListener("click", async () => {
    apply.disabled = true;
    const snap: UndoSnap = { at: Date.now(), moves: [], made: [] };
    const ok = await safely("organise your chats", async () => {
      for (const { g, name, on } of picks) {
        if (!on.size) continue;
        let fid = g.folderId;
        if (!fid) { const f = await db.addFolder(name.value || g.name); fid = f.id; snap.made.push(f.id); }
        for (const id of on) { snap.moves.push([id, chats.find((c) => c.id === id)?.folderId ?? null]); await db.updateChat(id, { folderId: fid }); }
      }
      await kvSet(UNDO, snap);
      await reload();
    });
    if (ok) toast(`Filed ${plural(snap.moves.length, "chat")} into ${plural(picks.filter((p) => p.on.size).length, "folder")}.`, { undo: () => undoAll(snap) });
    void render();
  });
  put(h("div", { class: "row", style: "margin-top:16px" }, apply));
};
async function undoAll(s: UndoSnap) {
  await safely("undo", async () => {
    for (const [id, to] of s.moves) await db.updateChat(id, { folderId: to });
    for (const fid of s.made) if (!chats.some((c) => c.folderId === fid && !s.moves.some(([m]) => m === c.id))) await db.removeFolder(fid);
    await kvSet(UNDO, null);
    await reload();
  });
  toast("Put back the way it was."); void render();
}
