// Folders inside folders (feature 3). Pure helpers over the flat folder list: the tree, depth, paths, counts and the
// rules for where a folder may go (never inside itself, never deeper than the plan allows, never inside a locked folder).
import type { Chat, Folder } from "./model";
import { FREE } from "./pro";

/** Free: 5 folders, 2 levels. Pro: as many as you like, 6 levels. Smart folders: 3 free, unlimited on Pro. */
export const LIMITS = {
  free: { folders: FREE.folders, depth: 2, smart: 3 },
  pro: { folders: Number.POSITIVE_INFINITY, depth: 6, smart: Number.POSITIVE_INFINITY },
} as const;
export const limitsFor = (pro: boolean) => (pro ? LIMITS.pro : LIMITS.free);

const parentOf = (f: Folder) => f.parentId ?? null;

export function byId(folders: Folder[]): Map<string, Folder> { return new Map(folders.map((f) => [f.id, f])); }

/** Direct children of a folder (null = top level), sorted by name. */
export function childrenOf(folders: Folder[], parentId: string | null): Folder[] {
  return folders.filter((f) => parentOf(f) === parentId).sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: "base" }));
}

/** From the top folder down to this one. A broken parent link (folder deleted elsewhere) just ends the path. */
export function pathTo(folders: Folder[], id: string): Folder[] {
  const map = byId(folders);
  const out: Folder[] = [];
  const seen = new Set<string>();
  for (let f = map.get(id); f && !seen.has(f.id); f = map.get(parentOf(f) ?? "")) { seen.add(f.id); out.unshift(f); }
  return out;
}
/** 1 for a top-level folder, 2 for one inside it, and so on. */
export const depthOf = (folders: Folder[], id: string) => pathTo(folders, id).length;

/** This folder and every folder inside it, at any depth. */
export function subtreeIds(folders: Folder[], id: string): Set<string> {
  const out = new Set<string>([id]);
  let grew = true;
  while (grew) {
    grew = false;
    for (const f of folders) if (!out.has(f.id) && parentOf(f) && out.has(parentOf(f)!)) { out.add(f.id); grew = true; }
  }
  return out;
}
/** How many levels a folder holds, itself included (a folder with no subfolders = 1). */
export function heightOf(folders: Folder[], id: string): number {
  const kids = folders.filter((f) => parentOf(f) === id);
  return 1 + (kids.length ? Math.max(...kids.map((k) => heightOf(folders, k.id))) : 0);
}

/** Chats in a folder and all its subfolders. */
export function countWithin(chats: Pick<Chat, "folderId">[], folders: Folder[], id: string): number {
  const ids = subtreeIds(folders, id);
  return chats.filter((c) => c.folderId && ids.has(c.folderId)).length;
}

export type Why = "count" | "depth" | "cycle" | "locked" | "missing";
export type Check = { ok: true } | { ok: false; why: Why };
const no = (why: Why): Check => ({ ok: false, why });

/** May a new folder be made here? */
export function canCreate(folders: Folder[], parentId: string | null, pro: boolean): Check {
  const lim = limitsFor(pro);
  if (folders.length >= lim.folders) return no("count");
  if (!parentId) return { ok: true };
  const parent = folders.find((f) => f.id === parentId);
  if (!parent) return no("missing");
  if (parent.lock) return no("locked");
  return depthOf(folders, parentId) + 1 > lim.depth ? no("depth") : { ok: true };
}

/** May folder `id` move under `to` (null = top level)? Never into itself or a folder inside it. */
export function canMove(folders: Folder[], id: string, to: string | null, pro: boolean): Check {
  if (!folders.some((f) => f.id === id)) return no("missing");
  if (to === null) return heightOf(folders, id) > limitsFor(pro).depth ? no("depth") : { ok: true };
  const target = folders.find((f) => f.id === to);
  if (!target) return no("missing");
  if (subtreeIds(folders, id).has(to)) return no("cycle");
  if (target.lock) return no("locked");
  return depthOf(folders, to) + heightOf(folders, id) > limitsFor(pro).depth ? no("depth") : { ok: true };
}

/** Plain words for each reason, for toasts. */
export function whyText(why: Why, pro: boolean): string {
  const lim = limitsFor(pro);
  switch (why) {
    case "count": return `Free has ${LIMITS.free.folders} folders. Pro has as many as you like.`;
    case "depth": return pro ? `Folders can go ${lim.depth} levels deep.` : `Free folders go ${LIMITS.free.depth} levels deep. Pro goes ${LIMITS.pro.depth} levels.`;
    case "cycle": return "A folder can't go inside itself or inside one of its own folders.";
    case "locked": return "A locked folder can't hold other folders.";
    default: return "That folder isn't there any more.";
  }
}

export interface Row { folder: Folder; depth: number; hasKids: boolean }
/** The tree as rows in display order. `open` decides which folders show their children (all when omitted). */
export function flatten(folders: Folder[], open?: (id: string) => boolean): Row[] {
  const out: Row[] = [];
  const ids = new Set(folders.map((f) => f.id));
  const seen = new Set<string>();
  const walk = (parent: string | null, depth: number) => {
    for (const f of childrenOf(folders, parent)) {
      if (seen.has(f.id)) continue;
      seen.add(f.id);
      const hasKids = folders.some((k) => parentOf(k) === f.id);
      out.push({ folder: f, depth, hasKids });
      if (hasKids && (!open || open(f.id))) walk(f.id, depth + 1);
    }
  };
  walk(null, 1);
  // folders whose parent was lost still show, at the top level
  for (const f of folders) if (!seen.has(f.id) && parentOf(f) && !ids.has(parentOf(f)!)) { seen.add(f.id); out.push({ folder: f, depth: 1, hasKids: false }); }
  return out;
}

/** "Work › Clients › Acme" */
export const pathLabel = (folders: Folder[], id: string) => pathTo(folders, id).map((f) => f.name).join(" › ");
