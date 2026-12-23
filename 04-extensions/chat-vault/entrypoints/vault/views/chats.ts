// chats screen of the vault.
import * as db from "../../../lib/db";
import { SITE_IDS, SITE_NAMES, type SiteId } from "../../../lib/model";
import { chats, folders, isPro, reload, render, } from "../state";
import { day, h, main, plural, put, safely, siteBadge, toast, } from "../ui";
import { canCreate, canMove, childrenOf, countWithin, flatten, pathLabel, pathTo, subtreeIds, whyText } from "../../../lib/folders";
import { kvGet, kvSet } from "../../../lib/db";
import { exportZip } from "./import";
import { folderActions } from "../hooks";
import { moveChat } from "../locks";

// ---------- chats list with bulk actions (UX patterns 10, 11, 12)
export function viewChats(folderArg: string) {
  const selected = new Set<string>();
  const site = (new URLSearchParams(folderArg.split("?")[1] ?? "").get("site") ?? "") as SiteId | "";
  const folderId = folderArg.split("?")[0] || "";
  const inTree = folderId && folderId !== "none" ? subtreeIds(folders, folderId) : null;
  const shown = chats.filter((c) => (!folderId || (folderId === "none" ? !c.folderId : inTree!.has(c.folderId ?? ""))) && (!site || c.site === site));
  const folderName = folderId === "none" ? "No folder" : folders.find((f) => f.id === folderId)?.name;
  const siteSel = h("select", { "aria-label": "Show chats from" }, h("option", { value: "" }, "All sites"), ...SITE_IDS.map((s) => h("option", { value: s, selected: s === site }, SITE_NAMES[s])));
  siteSel.addEventListener("change", () => { location.hash = `#chats/${folderId}${siteSel.value ? `?site=${siteSel.value}` : ""}`; });
  const bar = h("div", { class: "bulk", hidden: true });
  const count = h("strong", {});
  const ids = () => [...selected];
  const moveSel = h("select", { "aria-label": "Move selected to folder" }, h("option", { value: "" }, "Move to…"), h("option", { value: "none" }, "No folder"), ...folderOptions());
  moveSel.addEventListener("change", async () => {
    const to = moveSel.value === "none" ? null : moveSel.value;
    if (!moveSel.value) return;
    let refused: string | null = null;
    await safely("move the chats", async () => { for (const id of ids()) refused = (await moveChat(id, to)) ?? refused; await reload(); });
    toast(refused ?? `Moved ${plural(selected.size, "chat")}.`, { bad: !!refused }); render();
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
  const crumbs = folderId && folderId !== "none" ? h("nav", { class: "crumbs small", "aria-label": "Folder path" }, h("a", { href: "#chats" }, "All chats"),
    ...pathTo(folders, folderId).flatMap((f) => [" › ", h("a", { href: `#chats/${f.id}` }, f.name)])) : null;
  const subs = folderId && folderId !== "none" ? childrenOf(folders, folderId) : [];
  put(
    crumbs,
    h("div", { class: "row", style: "justify-content:space-between" }, h("h1", {}, folderName ?? "All chats"), h("div", { class: "row" }, siteSel, folderId && folderId !== "none" ? folderMenu(folderId) : null)),
    h("p", { class: "muted small" }, plural(shown.length, "chat"), subs.length ? ` (subfolders included)` : ""),
    subs.length ? h("div", { class: "subfolders" }, ...subs.map((f) => h("a", { class: "subfolder card", href: `#chats/${f.id}` }, h("strong", {}, f.name), h("span", { class: "muted small" }, plural(countWithin(chats, folders, f.id), "chat"))))) : null,
    bar,
    shown.length ? h("div", {}, h("label", { class: "check small" }, all, h("span", {}, "Select all")),
      h("ul", { class: "list" }, ...shown.map((c) => {
        const b = h("input", { type: "checkbox", "data-id": c.id, "aria-label": `Select ${c.title}` }) as HTMLInputElement;
        b.addEventListener("change", () => { b.checked ? selected.add(c.id) : selected.delete(c.id); update(); });
        return h("li", { draggable: "true", ondragstart: (e: DragEvent) => { e.dataTransfer?.setData("text/x-chat", selected.has(c.id) ? ids().join("\n") : c.id); } }, b, h("div", {}, h("a", { href: `#chat/${encodeURIComponent(c.id)}` }, `${c.pinned ? "📌 " : ""}${c.title}`), h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, plural(c.messages.length, "message")), ...c.tags.slice(0, 3).map((t) => h("span", { class: "tag" }, t)))), h("span", { class: "when small muted" }, day(c.updatedAt)));
      })))
      : h("div", { class: "card empty" }, h("p", {}, folderId ? "No chats in this folder yet. Open a chat and choose this folder, or select chats in All chats and move them here." : "No chats yet."), h("a", { class: "btn", href: "#search" }, "Back to search")),
  );
}
/** Every folder as "Work › Clients" options, in tree order. */
export const folderOptions = (except?: Set<string>) => flatten(folders).filter((r) => !except?.has(r.folder.id)).map((r) => h("option", { value: r.folder.id }, pathLabel(folders, r.folder.id)));

async function newFolder(parentId: string | null) {
  const ok = canCreate(folders, parentId, isPro());
  if (!ok.ok) { toast(whyText(ok.why, isPro())); if (!isPro()) location.hash = "#pro"; return; }
  const name = prompt(parentId ? "Name for the new folder inside this one" : "New folder name");
  if (name?.trim()) { const f = await db.addFolder(name, parentId); await openState(parentId, true); await reload(); location.hash = `#chats/${f.id}`; }
}
export function folderMenu(id: string) {
  const f = folders.find((x) => x.id === id);
  if (!f) return null;
  const move = h("select", { "aria-label": "Move this folder into" }, h("option", { value: "" }, "Move folder…"), h("option", { value: "top" }, "Top level"), ...folderOptions(subtreeIds(folders, id)));
  move.addEventListener("change", async () => {
    if (!move.value) return;
    const to = move.value === "top" ? null : move.value;
    const ok = canMove(folders, id, to, isPro());
    if (!ok.ok) { toast(whyText(ok.why, isPro())); move.value = ""; return; }
    const before = f.parentId ?? null;
    await safely("move the folder", () => db.moveFolder(id, to)); await reload(); render();
    toast(`Moved "${f.name}".`, { undo: async () => { await db.moveFolder(id, before); await reload(); render(); } });
  });
  return h("div", { class: "row" },
    ...folderActions.map((fn) => fn(f) ?? null),
    f.lock ? null : h("button", { class: "btn small", type: "button", onclick: () => newFolder(id) }, "+ Subfolder"),
    h("button", { class: "btn small", type: "button", onclick: async () => {
      const name = prompt("Folder name", f.name);
      if (name?.trim()) { await db.renameFolder(id, name); await reload(); render(); }
    } }, "Rename"),
    move,
    h("button", { class: "btn small danger", type: "button", onclick: async () => {
      const r = await safely("remove the folder", () => db.removeFolder(id));
      if (!r) return;
      await reload(); location.hash = f.parentId ? `#chats/${f.parentId}` : "#chats";
      const where = f.parentId ? `"${folders.find((x) => x.id === f.parentId)?.name ?? "its parent"}"` : "No folder";
      toast(`Folder "${f.name}" removed. What was inside moved to ${where}.`, { undo: async () => { await db.restoreFolder(r); await reload(); location.hash = `#chats/${id}`; } });
    } }, "Remove folder"));
}

// ---------- the folder tree in the side bar: expand/collapse (remembered), counts include subfolders, drop chats on a folder
const OPEN_KEY = "folders.open";
let open = new Set<string>();
async function openState(id: string | null, on: boolean) { if (!id) return; on ? open.add(id) : open.delete(id); await kvSet(OPEN_KEY, [...open]); }
void kvGet<string[]>(OPEN_KEY).then((v) => { open = new Set(v ?? []); renderFolders(); });

export function renderFolders() {
  const box = document.getElementById("folders") as HTMLElement | null;
  if (!box) return;
  const current = /^#chats\/([^/?]+)/.exec(location.hash)?.[1];
  const rows = flatten(folders, (id) => open.has(id));
  const tree = h("ul", { class: "ftree", role: "tree", "aria-label": "Folders" }, ...rows.map((r) => {
    const f = r.folder;
    const tog = r.hasKids ? h("button", { class: "ftog", type: "button", "aria-label": open.has(f.id) ? `Collapse ${f.name}` : `Expand ${f.name}`, "aria-expanded": String(open.has(f.id)) }, open.has(f.id) ? "▾" : "▸") : h("span", { class: "ftog" });
    tog.addEventListener("click", async () => { await openState(f.id, !open.has(f.id)); renderFolders(); });
    const link = h("a", { href: `#chats/${f.id}`, "data-nav": `folder-${f.id}`, "aria-current": current === f.id ? "page" : undefined },
      h("span", { class: "fname" }, f.lock ? `🔒 ${f.name}` : f.name), h("span", { class: "muted small fcount" }, String(countWithin(chats, folders, f.id))));
    const li = h("li", { role: "treeitem", class: "frow", style: `--d:${r.depth - 1}`, "aria-level": String(r.depth), "aria-expanded": r.hasKids ? String(open.has(f.id)) : undefined }, tog, link);
    li.addEventListener("dragover", (e) => { if (e.dataTransfer?.types.includes("text/x-chat")) { e.preventDefault(); li.classList.add("drop"); } });
    li.addEventListener("dragleave", () => li.classList.remove("drop"));
    li.addEventListener("drop", async (e) => {
      e.preventDefault(); li.classList.remove("drop");
      const list = (e.dataTransfer?.getData("text/x-chat") ?? "").split("\n").filter(Boolean);
      if (!list.length) return;
      const before = list.map((id) => [id, chats.find((c) => c.id === id)?.folderId ?? null] as const);
      let refused: string | null = null;
      await safely("move the chats", async () => { for (const id of list) refused = (await moveChat(id, f.id)) ?? refused; await reload(); });
      render();
      if (refused) { toast(refused, { bad: true }); return; }
      toast(`Moved ${plural(list.length, "chat")} to "${f.name}".`, { undo: async () => { for (const [id, to] of before) await moveChat(id, to); await reload(); render(); } });
    });
    return li;
  }));
  const add = h("button", { class: "btn small", type: "button", style: "margin:8px 12px" }, "+ New folder");
  add.addEventListener("click", () => newFolder(null));
  box.replaceChildren(h("h3", {}, "Folders"), tree, h("a", { href: "#chats/none" }, h("span", {}, "No folder")), add);
}
