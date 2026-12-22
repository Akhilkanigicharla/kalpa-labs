// Features 3 (nested + smart folders), 4 (auto-organise), 12 (private folder lock).
import "../../../assets/f-organise.css";
import * as db from "../../../lib/db";
import { limitsFor } from "../../../lib/folders";
import type { SavedSearch } from "../../../lib/model";
import { parseQuery } from "../../../lib/search";
import { index, isPro, render } from "../state";
import { h, qInput, toast } from "../ui";
import { sidebar } from "../hooks";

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

