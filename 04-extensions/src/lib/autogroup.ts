// v2.7: group tabs automatically by rules ("GitHub and Jira go in Work, YouTube goes in Watch later").
// Idea from loilo/auto-group-tabs (MIT, 169 stars, checked 22 Dec 2026) and furybee/chrome-tab-modifier (MIT); our
// own code, no code copied. See research/v27-github-oss-2026-12-22.md. A rule is a group name, a colour and up to 10
// site patterns; when a tab opens a matching page and isn't in a group yet, it joins (or starts) that group in its
// window. Matching is linear (no regular expressions built from what the person typed, so no ReDoS).
import { COLORS, type GroupColor } from "./model";

export interface GroupRule { id: string; title: string; color: GroupColor; sites: string[] }
export const RULES_MAX = 20, SITES_MAX = 10, SITE_LEN = 200, TITLE_LEN = 40;

/** "github.com", "*.atlassian.net", "docs.google.com/document/*", "https://youtube.com/" → a lower-case pattern, or null. */
export function cleanSite(s: unknown): string | null {
  if (typeof s !== "string") return null;
  let p = s.trim().toLowerCase().replace(/^[a-z][a-z0-9+.-]*:\/\//, "").replace(/^www\./, "");
  p = p.replace(/[?#].*$/, "").replace(/\/+$/, "");
  if (!p || p.length > SITE_LEN || /\s/.test(p) || !/^[a-z0-9*]/.test(p)) return null;
  return p;
}
/** `*` matches any run of characters; everything else is literal. Linear time: one indexOf per piece. */
export function globMatch(pattern: string, text: string): boolean {
  const parts = pattern.split("*");
  if (parts.length === 1) return text === pattern;
  if (!text.startsWith(parts[0]!)) return false;
  let at = parts[0]!.length;
  for (let i = 1; i < parts.length - 1; i++) { const j = text.indexOf(parts[i]!, at); if (j < 0) return false; at = j + parts[i]!.length; }
  const last = parts[parts.length - 1]!;
  return text.length - last.length >= at && text.endsWith(last);
}
/** The part of an address a pattern is matched against: host without "www." plus the path, lower case. */
export function siteKey(url: string): string | null {
  try { const u = new URL(url); if (u.protocol !== "http:" && u.protocol !== "https:") return null; return (u.host.replace(/^www\./, "") + u.pathname).toLowerCase().replace(/\/+$/, ""); } catch { return null; }
}
/** First rule a page matches. A bare host ("github.com") also matches its pages and its subdomains' pages. */
export function ruleFor(url: string, rules: GroupRule[]): GroupRule | null {
  const k = siteKey(url); if (!k) return null;
  const host = k.split("/")[0]!;
  for (const r of rules) for (const p of r.sites) {
    if (p.includes("*") ? globMatch(p, k) || globMatch(p, host) : k === p || k.startsWith(`${p}/`) || (!p.includes("/") && (host === p || host.endsWith(`.${p}`)))) return r;
  }
  return null;
}
/** Rules from the page, checked; or a plain-English reason. */
export function checkRules(raw: unknown): GroupRule[] | string {
  if (!Array.isArray(raw)) return "Something went wrong. Try again.";
  if (raw.length > RULES_MAX) return `You can have up to ${RULES_MAX} rules.`;
  const out: GroupRule[] = [];
  for (const x of raw as Partial<GroupRule>[]) {
    const title = typeof x?.title === "string" ? x.title.replace(/\s+/g, " ").trim().slice(0, TITLE_LEN) : "";
    if (!title) return "Give the group a name.";
    const sites = [...new Set((Array.isArray(x.sites) ? x.sites : []).map(cleanSite).filter((s): s is string => !!s))].slice(0, SITES_MAX);
    if (!sites.length) return `Add at least one site for "${title}", like github.com.`;
    out.push({ id: typeof x.id === "string" && x.id ? x.id.slice(0, 60) : `${Date.now().toString(36)}${out.length}`, title, color: COLORS.includes(x.color as GroupColor) ? (x.color as GroupColor) : "blue", sites });
  }
  return out;
}
