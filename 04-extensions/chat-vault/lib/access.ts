// "What this extension can see": built from the extension's real manifest and the optional access the person has granted,
// so the words on the Privacy screen can never drift from what Chrome actually allows. Pure; the screen is views/access.ts.
import { MODEL_MB } from "./semantic";

export interface ManifestLike {
  permissions?: string[];
  host_permissions?: string[];
  optional_permissions?: string[];
  optional_host_permissions?: string[];
  content_security_policy?: { extension_pages?: string } | string;
}
export interface Granted { permissions?: string[]; origins?: string[] }
export interface OptionalLine { key: string; text: string; granted: boolean }
export interface AccessReport {
  /** Plain words for each permission it always has. */
  always: string[];
  /** Host names of the sites whose pages it may read (always on). */
  sites: string[];
  /** Access it asks for only when you turn a feature on, and whether it is allowed right now. */
  optional: OptionalLine[];
  /** Plain statements about what it cannot do, each derived from the manifest. */
  cannot: string[];
}

const ALWAYS: Record<string, string> = {
  storage: "Keep your vault in this browser's own storage for this extension.",
  unlimitedStorage: "Store a large vault without Chrome clearing it to save space.",
  sidePanel: "Show its side panel next to the page you're on.",
  offscreen: "Run meaning search in a hidden page of its own, on this computer.",
  history: "Read your browsing history. It looks only for AI chat pages and keeps just their titles and links.",
  identity: "Sign in to your own Google account (only for a Google Drive backup).",
  tabs: "See the address and title of every tab you have open.",
  scripting: "Run its own scripts on the sites listed below.",
};
const OPTIONAL: Record<string, string> = {
  history: "Read your browsing history, to list AI chats you've opened. It keeps only their titles and links, and only you start it (Find chats I've opened).",
  identity: "Sign in to your own Google account, for a Google Drive backup.",
};

/** "https://*.hf.co/*" → "*.hf.co" */
export const hostOf = (pattern: string) => pattern.replace(/^[a-z*]+:\/\//i, "").replace(/\/.*$/, "");
const broad = (p: string) => p === "<all_urls>" || /^(\*|https?):\/\/\*\//.test(p);

type Kind = "model" | "drive" | "pass" | "other";
const kindOf = (host: string): Kind => (host === "huggingface.co" || host.endsWith("hf.co") ? "model" : host === "www.googleapis.com" ? "drive" : host.includes("kalpalabs") ? "pass" : "other");
function originWords(kind: Kind, hosts: string[]): string {
  const where = hosts.join(" and ");
  if (kind === "model") return `Download the language model for meaning search from ${where}, once, if you turn meaning search on. It's a data file (about ${MODEL_MB} MB), not code, and no chat is ever sent.`;
  if (kind === "drive") return "Talk to your own Google Drive, for a Google Drive backup.";
  if (kind === "pass") return `Ask ${where} to confirm a pass you paid for, sending only its payment ID. Not used while everything is free.`;
  return `Contact ${where}.`;
}
const matches = (granted: string[], pattern: string) => granted.some((g) => g === pattern || hostOf(g) === hostOf(pattern));

/** Optional sites, one line per purpose (meaning search uses two hosts but is one thing to allow). */
function optionalHosts(patterns: string[], granted: string[]): OptionalLine[] {
  const by = new Map<string, string[]>();
  for (const p of patterns) { const h = hostOf(p); const k = kindOf(h) === "other" ? h : kindOf(h); by.set(k, [...(by.get(k) ?? []), p]); }
  return [...by].map(([k, ps]) => {
    const hosts = ps.map(hostOf);
    return { key: k === "model" || k === "drive" || k === "pass" ? hosts[0]! : k, text: originWords(kindOf(hosts[0]!), hosts), granted: ps.every((p) => matches(granted, p)) };
  });
}

export function describeAccess(m: ManifestLike, granted: Granted = {}): AccessReport {
  const perms = m.permissions ?? [];
  const hosts = m.host_permissions ?? [];
  const gp = granted.permissions ?? [];
  const go = granted.origins ?? [];
  const always = perms.map((p) => ALWAYS[p] ?? `Use Chrome's "${p}" permission.`);
  const sites = hosts.filter((h) => !broad(h)).map(hostOf);
  if (hosts.some(broad)) always.push("Read and change every website you visit.");
  const optional: OptionalLine[] = [
    ...(m.optional_permissions ?? []).map((p) => ({ key: p, text: OPTIONAL[p] ?? `Use Chrome's "${p}" permission.`, granted: gp.includes(p) })),
    ...optionalHosts(m.optional_host_permissions ?? [], go),
  ];
  const all = [...perms, ...gp];
  const cannot: string[] = [];
  if (!hosts.some(broad)) cannot.push("It can't read any website other than the AI sites listed.");
  if (!all.includes("tabs")) cannot.push("It can't see the address or title of your tabs on other websites.");
  if (!all.includes("history")) cannot.push("It can't see your browsing history.");
  const csp = typeof m.content_security_policy === "string" ? m.content_security_policy : m.content_security_policy?.extension_pages ?? "";
  const scriptSrc = /script-src([^;]*)/.exec(csp)?.[1]?.trim().split(/\s+/) ?? [];
  if (scriptSrc.length && scriptSrc.every((s) => s === "'self'" || s === "'wasm-unsafe-eval'")) cannot.push("It can't run code from the internet: only scripts that ship inside the extension can run.");
  const net = (m.optional_host_permissions ?? []).length;
  cannot.push(net ? "It sends nothing over the internet unless you turn on a feature listed above that needs it." : "It has no access to any server, so it sends nothing over the internet.");
  return { always, sites, optional, cannot };
}

/** Account sync (lib/sync/) uses no extra permission: it runs on the AI sites the manifest already lists. Still, it is a
 *  different thing from saving the page you're on, so the Privacy screen says so in its own line, with which sites it is
 *  switched on for right now. null when the manifest lists no AI site. */
export function syncLine(m: ManifestLike, onSites: string[]): OptionalLine | null {
  const sites = (m.host_permissions ?? []).filter((h) => !broad(h));
  if (!sites.length) return null;
  const now = onSites.length ? ` On now for: ${onSites.join(", ")}.` : " Off for every site.";
  return { key: "account-sync", granted: onSites.length > 0,
    text: `Account sync, only for a site where you turn it on (Import screen): each time you press Sync now, it reads your own chats from that AI site in this browser, with the sign-in you already have there, and keeps them only on this device. It talks only to that site and sends nothing to us. Before a sync it may fetch a short list from our website of which sites sync may run on; that request carries nothing about you or your chats.${now}` };
}
