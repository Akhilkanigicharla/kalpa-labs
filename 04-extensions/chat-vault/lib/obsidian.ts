// Obsidian live sync (feature 8, Pro). One Markdown note per chat inside the person's own Obsidian folder, written on this
// computer through Chrome's folder access (File System Access API). Nothing leaves the computer.
// Each note has front matter (our keys only are updated) and a managed block between two markers: later syncs replace only
// that block, so anything the person writes above or below it in Obsidian is kept.
import { BRAND } from "./brand";
import { chatToMarkdown, safeName } from "./export";
import { type Chat, type Folder, SITE_NAMES } from "./model";

export const MARK_START = "<!-- chat-vault:start -->";
export const MARK_END = "<!-- chat-vault:end -->";
/** Front-matter keys this extension writes. Any other key the person adds is left alone. */
export const OWNED_KEYS = ["title", "site", "url", "created", "updated", "tags", "folder", "source"] as const;
export const DEFAULT_SUBFOLDER = "AI Chats";

const iso = (t: number) => new Date(t).toISOString();
const yamlStr = (s: string) => JSON.stringify(s);   // a JSON string is a valid YAML double-quoted string

/** A folder's path from the top, as safe folder names: Work › Clients → ["Work", "Clients"]. Loops are cut. */
export function folderPath(folderId: string | null | undefined, folders: Folder[]): string[] {
  const byId = new Map(folders.map((f) => [f.id, f]));
  const out: string[] = [];
  const seen = new Set<string>();
  for (let f = folderId ? byId.get(folderId) : undefined; f && !seen.has(f.id) && out.length < 12; f = f.parentId ? byId.get(f.parentId) : undefined) {
    seen.add(f.id);
    out.unshift(safeName(f.name));
  }
  return out;
}

/** The folder the person names for the notes, made safe; nested names like "AI/Chats" are allowed. */
export function subfolderParts(name: string): string[] {
  const parts = (name || "").split(/[\\/]+/).map((p) => p.trim()).filter((p) => p && p !== "." && p !== "..").map(safeName);
  return parts.length ? parts.slice(0, 6) : [DEFAULT_SUBFOLDER];
}

/** Our front-matter values, one YAML entry per key (in OWNED_KEYS order). */
export function ownedFrontMatter(c: Chat, folders: Folder[]): Record<string, string> {
  const path = folderPath(c.folderId, folders);
  const v: Record<string, string> = {
    title: yamlStr(c.title),
    site: SITE_NAMES[c.site],
    url: c.url ? yamlStr(c.url) : "",
    created: iso(c.createdAt),
    updated: iso(c.updatedAt),
    tags: `[${c.tags.map(yamlStr).join(", ")}]`,
    folder: path.length ? yamlStr(path.join("/")) : "",
    source: yamlStr(BRAND.name),
  };
  for (const k of Object.keys(v)) if (v[k] === "") delete v[k];
  return v;
}

/** The chat itself, as in a Markdown export, without its front matter. */
export function chatBody(c: Chat): string {
  const md = chatToMarkdown(c);
  const fm = /^---\n[\s\S]*?\n---\n/.exec(md);
  return (fm ? md.slice(fm[0].length) : md).replace(/^\n+/, "").replace(/\s+$/, "");
}

const managed = (c: Chat) => `${MARK_START}\n${chatBody(c)}\n${MARK_END}`;
const fmBlock = (v: Record<string, string>) => `---\n${Object.entries(v).map(([k, x]) => `${k}: ${x}`).join("\n")}\n---\n`;

/** A brand-new note. */
export function buildNote(c: Chat, folders: Folder[]): string {
  return `${fmBlock(ownedFrontMatter(c, folders))}\n${managed(c)}\n`;
}

interface FmEntry { key: string | null; lines: string[] }
/** Splits YAML front matter into top-level entries (a key line plus its indented or list lines). Comments stay with the line before. */
function splitFrontMatter(fm: string): FmEntry[] {
  const out: FmEntry[] = [];
  for (const line of fm.split("\n")) {
    const m = /^([A-Za-z0-9_-]+)\s*:/.exec(line);
    if (m) out.push({ key: m[1]!, lines: [line] });
    else if (out.length) out[out.length - 1]!.lines.push(line);
    else out.push({ key: null, lines: [line] });
  }
  return out;
}

/** Replaces only our front-matter keys; the person's own keys stay where they are. */
export function mergeFrontMatter(existing: string, ours: Record<string, string>): string {
  const entries = splitFrontMatter(existing);
  const done = new Set<string>();
  const kept: string[] = [];
  for (const e of entries) {
    if (e.key && (OWNED_KEYS as readonly string[]).includes(e.key)) {
      if (e.key in ours && !done.has(e.key)) { kept.push(`${e.key}: ${ours[e.key]}`); done.add(e.key); }
      continue;   // a key we own but no longer have a value for (e.g. url removed) is dropped
    }
    kept.push(...e.lines);
  }
  while (kept.length && kept[kept.length - 1] === "") kept.pop();
  for (const [k, v] of Object.entries(ours)) if (!done.has(k)) kept.push(`${k}: ${v}`);
  return kept.join("\n");
}

export type MergeResult = { ok: true; text: string } | { ok: false; reason: "markers-missing" };

/**
 * Updates a note the person may have edited: only the managed block and our front-matter keys change.
 * If the markers were deleted we don't guess where the chat is: the caller writes a new note instead.
 */
export function mergeNote(existing: string, c: Chat, folders: Folder[]): MergeResult {
  const text = existing.replace(/\r\n/g, "\n");
  const s = text.indexOf(MARK_START);
  const e = text.indexOf(MARK_END, s + MARK_START.length);
  if (s < 0 || e < 0) return { ok: false, reason: "markers-missing" };
  let out = `${text.slice(0, s)}${managed(c)}${text.slice(e + MARK_END.length)}`;
  const ours = ownedFrontMatter(c, folders);
  const fm = /^---\n([\s\S]*?)\n---\n/.exec(out);
  if (fm && fm.index === 0) out = `---\n${mergeFrontMatter(fm[1]!, ours)}\n---\n${out.slice(fm[0].length)}`;
  else out = `${fmBlock(ours)}\n${out}`;
  return { ok: true, text: out };
}

/** What makes a note out of date: anything that shows in it. */
export function fingerprint(c: Chat, folders: Folder[]): string {
  const stars = c.messages.reduce((n, m) => n + (m.starred ? 1 : 0), 0);
  return [c.updatedAt, c.messages.length, stars, c.title, c.tags.join(","), folderPath(c.folderId, folders).join("/"), c.url].join("|");
}

/** Chats whose note needs writing: new or changed since the last sync. Sample chats and chats in a locked folder are never written. */
export function changedChats(chats: Chat[], folders: Folder[], state: Record<string, string>): Chat[] {
  return chats.filter((c) => c.source !== "demo" && !c.sealed && state[c.id] !== fingerprint(c, folders));
}

/** "Title.md", "Title 2.md"…: unique in its folder, case-insensitive (Windows and macOS ignore case). */
export async function uniqueName(base: string, taken: (name: string) => Promise<boolean> | boolean): Promise<string> {
  const stem = safeName(base || "Untitled chat").slice(0, 80);
  for (let n = 1; n < 1000; n++) {
    const name = n === 1 ? `${stem}.md` : `${stem} ${n}.md`;
    if (!(await taken(name))) return name;
  }
  return `${stem} ${Date.now()}.md`;
}

// ---------- the sync itself, over a small file interface (a real folder in the vault, a fake one in tests)
export interface NoteFS {
  /** The file's text, or null if it isn't there. */
  read(path: string[]): Promise<string | null>;
  /** Writes the file, making folders as needed. */
  write(path: string[], text: string): Promise<void>;
  remove(path: string[]): Promise<void>;
}

export interface SyncMemory {
  /** chatId → path inside the chosen folder, so a chat always writes to the same note. */
  map: Record<string, string[]>;
  /** chatId → fingerprint at the last good sync. */
  state: Record<string, string>;
}
export interface SyncReport { written: number; created: number; unchanged: number; moved: number; kept: string[]; errors: string[]; at: number }

const lower = (p: string[]) => p.join("/").toLowerCase();

export async function syncNotes(chats: Chat[], folders: Folder[], fs: NoteFS, mem: SyncMemory, subfolder: string, now = Date.now()): Promise<SyncReport> {
  const rep: SyncReport = { written: 0, created: 0, unchanged: 0, moved: 0, kept: [], errors: [], at: now };
  const root = subfolderParts(subfolder);
  const ours = new Set(Object.values(mem.map).map(lower));
  const isTaken = (dir: string[]) => async (name: string) => ours.has(lower([...dir, name])) || (await fs.read([...dir, name])) !== null;
  for (const c of changedChats(chats, folders, mem.state)) {
    try {
      const dir = [...root, ...folderPath(c.folderId, folders)];
      let path = mem.map[c.id];
      // the chat moved to another vault folder: move its note too (with the person's own notes in it)
      if (path && lower(path.slice(0, -1)) !== lower(dir)) {
        const old = await fs.read(path);
        const name = await uniqueName(path[path.length - 1]!.replace(/\.md$/i, ""), isTaken(dir));
        const next = [...dir, name];
        if (old !== null) { await fs.write(next, old); await fs.remove(path); rep.moved++; }
        ours.delete(lower(path)); ours.add(lower(next));
        path = mem.map[c.id] = next;
      }
      if (!path) {
        path = [...dir, await uniqueName(c.title, isTaken(dir))];
        mem.map[c.id] = path; ours.add(lower(path));
      }
      const existing = await fs.read(path);
      if (existing === null) {
        await fs.write(path, buildNote(c, folders)); rep.created++;
      } else {
        const m = mergeNote(existing, c, folders);
        if (!m.ok) {
          // the person removed the markers: their note stays as it is; the chat goes to "<title> (updated).md"
          const name = await uniqueName(`${path[path.length - 1]!.replace(/\.md$/i, "")} (updated)`, isTaken(dir));
          const next = [...dir, name];
          await fs.write(next, buildNote(c, folders));
          rep.kept.push(`${path[path.length - 1]} → ${name}`);
          ours.add(lower(next)); mem.map[c.id] = next; rep.created++;
        } else if (m.text !== existing) {
          await fs.write(path, m.text); rep.written++;
        } else rep.unchanged++;
      }
      mem.state[c.id] = fingerprint(c, folders);
    } catch (e) {
      rep.errors.push(`${c.title}: ${e instanceof Error ? e.message : String(e)}`);
    }
  }
  return rep;
}

/** A NoteFS over a folder the person chose with showDirectoryPicker. */
export function dirFS(root: FileSystemDirectoryHandle): NoteFS {
  async function dirOf(parts: string[], create: boolean): Promise<FileSystemDirectoryHandle | null> {
    let d = root;
    for (const p of parts) {
      try { d = await d.getDirectoryHandle(p, { create }); } catch (e) { if (!create && (e as DOMException).name === "NotFoundError") return null; throw e; }
    }
    return d;
  }
  return {
    async read(path) {
      const d = await dirOf(path.slice(0, -1), false);
      if (!d) return null;
      try { return await (await (await d.getFileHandle(path[path.length - 1]!)).getFile()).text(); }
      catch (e) { if ((e as DOMException).name === "NotFoundError" || (e as DOMException).name === "TypeMismatchError") return null; throw e; }
    },
    async write(path, text) {
      const d = await dirOf(path.slice(0, -1), true);
      const w = await (await d!.getFileHandle(path[path.length - 1]!, { create: true })).createWritable();
      await w.write(text);
      await w.close();
    },
    async remove(path) {
      const d = await dirOf(path.slice(0, -1), false);
      if (d) await d.removeEntry(path[path.length - 1]!).catch(() => {});
    },
  };
}
