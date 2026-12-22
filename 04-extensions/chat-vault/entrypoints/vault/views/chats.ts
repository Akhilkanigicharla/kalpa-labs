// chats screen of the vault.
import * as db from "../../../lib/db";
import { SITE_IDS, SITE_NAMES, type SiteId } from "../../../lib/model";
import { chats, folders, isPro, reload, render, } from "../state";
import { day, h, main, plural, put, safely, siteBadge, toast, } from "../ui";
import { FREE } from "../../../lib/pro";
import { exportZip } from "./import";

// ---------- chats list with bulk actions (UX patterns 10, 11, 12)
export function viewChats(folderArg: string) {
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
export function folderMenu(id: string) {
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
export function renderFolders() {
  const box = document.getElementById("folders") as HTMLElement;
  const add = h("button", { class: "btn small", type: "button", style: "margin:8px 12px" }, "+ New folder");
  add.addEventListener("click", async () => {
    if (!isPro() && folders.length >= FREE.folders) { toast(`Free has ${FREE.folders} folders. Pro has as many as you like.`); location.hash = "#pro"; return; }
    const name = prompt("New folder name");
    if (name?.trim()) { const f = await db.addFolder(name); await reload(); location.hash = `#chats/${f.id}`; }
  });
  box.replaceChildren(h("h3", {}, "Folders"), ...folders.map((f) => h("a", { href: `#chats/${f.id}`, "data-nav": `folder-${f.id}` }, h("span", {}, f.name), h("span", { class: "muted small", style: "margin-left:auto" }, String(chats.filter((c) => c.folderId === f.id).length)))), h("a", { href: "#chats/none" }, h("span", {}, "No folder")), add);
}

