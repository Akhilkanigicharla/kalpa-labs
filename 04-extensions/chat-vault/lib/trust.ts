// What the extension may access, and what changed in an update (feature 1, "Privacy proof").
export interface Access { permissions: string[]; hosts: string[]; optional: string[] }
export interface AccessDiff { added: string[]; removed: string[] }

type Manifest = { permissions?: string[]; host_permissions?: string[]; optional_permissions?: string[]; optional_host_permissions?: string[] };
export function accessOf(m: Manifest): Access {
  return {
    permissions: [...(m.permissions ?? [])].sort(),
    hosts: [...(m.host_permissions ?? [])].sort(),
    optional: [...(m.optional_permissions ?? []), ...(m.optional_host_permissions ?? [])].sort(),
  };
}
const flat = (a: Access) => [...a.permissions, ...a.hosts, ...a.optional.map((o) => `${o} (only if you allow it)`)];
export function diffAccess(before: Access | undefined, now: Access): AccessDiff {
  if (!before) return { added: [], removed: [] };
  const b = new Set(flat(before)), n = new Set(flat(now));
  return { added: [...n].filter((x) => !b.has(x)), removed: [...b].filter((x) => !n.has(x)) };
}

const WORDS: Record<string, string> = {
  storage: "keep your vault in this browser",
  unlimitedStorage: "store a large vault without Chrome deleting it",
  sidePanel: "show the side panel",
  identity: "sign in to your own Google Drive for backups",
  history: "list the AI chats you have opened in this browser (titles and links only)",
};
/** Plain words for a permission or site pattern. */
export function explain(p: string): string {
  if (WORDS[p]) return WORDS[p];
  const host = p.replace(/^https?:\/\/|\/\*$|\*\./g, "");
  return p.includes("://") ? `read chats on ${host}` : p;
}
export const UPDATE_KEY = "trust.update";
export const MANIFEST_KEY = "trust.manifest";
export interface UpdateNote { version: string; at: number; added: string[]; removed: string[]; seen?: boolean }
