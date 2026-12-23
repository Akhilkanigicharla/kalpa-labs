// v2.7 (19 Dec 2026): share a tab group or a whole saved session as one link (Akhil, 19 Dec 2026: "tab groups can be
// shared with others through WhatsApp and all other can simply add those tabs").
// Research: 04-extensions/research/v27-share-referral-2026-12-19.md. Spec shared with the site page and the server:
// 04-extensions/docs/share-spec-2.7.md.
// The tabs travel inside the link, after "#": browsers never send that part to a server (MDN, URI fragment), so the share
// page is a static file and nothing is stored by us. Before a link is made, tracking bits and sign-in secrets are taken
// out of every address, and addresses that look private (password-reset links, local network pages) are left out.
import { COLORS, type GroupColor, type SavedTab, type Session } from "./model";

export const SHARE_BASE = "https://kalpalabs.dpdns.org/tab-lifeboat/s/";
export const INVITE_BASE = "https://kalpalabs.dpdns.org/tab-lifeboat/invite/";
/** Tabs in one shared link: Free 20, Pro 100 (the share page and the extension both refuse more than 100). */
export const SHARE_TABS = { free: 20, pro: 100 } as const;
export const LIM = { payload: 60_000, json: 200_000, tabs: 100, groups: 20, url: 2048, name: 100, group: 100, title: 120 };
/** Above this length, email and SMS apps may cut a link (research §3): titles are dropped first to stay under it. */
export const LINK_SOFT = 2000;
/** A QR code a phone camera reads easily holds about 600 bytes (QR version 20 at error level M holds 666). */
export const QR_MAX = 600;
export const REF_RE = /^[A-HJ-NP-Z2-9]{8}$/;

/** Query keys that only track people (utm_*, ad click ids…): removed quietly. Lists: ClearURLs, Brave, Firefox query stripping. */
const TRACKING = /^(utm_[a-z_]+|fbclid|gclid|gclsrc|dclid|gbraid|wbraid|msclkid|ttclid|twclid|li_fat_id|igshid|igsh|mc_eid|mc_cid|_hsenc|_hsmi|__hssc|__hstc|__hsfp|hsctatracking|mkt_tok|oly_anon_id|oly_enc_id|vero_id|wickedid|yclid|_openstat|rb_clickid|s_cid|ref_src|ref_url|si|spm|scm|_ga|_gl)$/i;
/** Query keys that can carry a sign-in or a private grant: removed, and the person is told. */
const SECRET = /^(code|state|token|access_token|id_token|refresh_token|auth|authuser_token|authorization|auth_token|session|sessionid|session_id|sid|jsessionid|phpsessid|key|api_key|apikey|password|pass|pwd|otp|ticket|nonce|sig|signature|x-amz-signature|x-amz-credential|x-amz-security-token|x-goog-signature|x-goog-credential|policy|key-pair-id|magic|magic_link|login_token|reset_token|invite_token)$/i;
/** Pages whose very address is a key to an account: left out of the link. */
const PRIVATE_PATH = /(reset[-_]?password|password[-_]?reset|forgot[-_]?password|magic[-_]?link|\/verify[-_]?email|\/confirm[-_]?email|\/oauth2?\/|\/callback\b|\/sso\/|\/saml)/i;
const LOCAL_HOST = /^(localhost|127\.\d+\.\d+\.\d+|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|\[::1\]|0\.0\.0\.0)$|\.(local|lan|internal|intranet|corp|home\.arpa)$/i;

export type Cleaned = { url: string; tracking: number; secrets: number } | { url: null; why: "not-web" | "private" | "local" | "too-long" };
/** One address made safe to share, or null with the reason it stays out. */
export function cleanForShare(raw: string): Cleaned {
  let u: URL;
  try { u = new URL(raw); } catch { return { url: null, why: "not-web" }; }
  if (u.protocol !== "http:" && u.protocol !== "https:") return { url: null, why: "not-web" };
  if (LOCAL_HOST.test(u.hostname)) return { url: null, why: "local" };
  if (PRIVATE_PATH.test(u.pathname)) return { url: null, why: "private" };
  u.username = ""; u.password = "";
  let tracking = 0, secrets = 0;
  for (const k of [...new Set(u.searchParams.keys())]) {
    if (TRACKING.test(k)) { u.searchParams.delete(k); tracking++; }
    else if (SECRET.test(k)) { u.searchParams.delete(k); secrets++; }
  }
  // a fragment holding a token (OAuth implicit flow: #access_token=…) goes too
  if (/(^|[&#])(access_token|id_token|token|code)=/i.test(u.hash)) { u.hash = ""; secrets++; }
  const out = u.href;
  return out.length > LIM.url ? { url: null, why: "too-long" } : { url: out, tracking, secrets };
}

export interface ShareGroup { title: string; color: GroupColor | ""; tabs: { url: string; title: string }[] }
export interface Share { name: string; groups: ShareGroup[]; ref?: string }

const clip = (v: unknown, max: number) => (typeof v === "string" ? [...v.replace(/[\p{Cc}\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/gu, " ").replace(/\s+/g, " ").trim()].slice(0, max).join("") : "");

/** Groups of a session in tab order. Tabs outside a group become one untitled group, in place. `onlyGroup` = one group's key. */
export function groupsOf(s: Pick<Session, "windows">, onlyGroup?: { wi: number; key: string }): ShareGroup[] {
  const out: ShareGroup[] = [];
  s.windows.forEach((w, wi) => {
    if (onlyGroup && onlyGroup.wi !== wi) return;
    let cur: ShareGroup | null = null; let curKey: string | null | undefined;
    for (const t of w.tabs as SavedTab[]) {
      const key = t.groupKey ?? null;
      if (onlyGroup && key !== onlyGroup.key) continue;
      if (!cur || key !== curKey) {
        const g = key ? w.groups.find((x) => x.key === key) : undefined;
        cur = { title: g?.title ?? "", color: g ? g.color : "", tabs: [] }; curKey = key; out.push(cur);
      }
      cur.tabs.push({ url: t.url, title: t.title });
    }
  });
  return out;
}

export interface Built { link: string; url: string; tabs: number; groups: number; tracking: number; secrets: number; left: { private: number; other: number }; titles: boolean; cut: number }
/** The share link for these groups: addresses cleaned, at most `maxTabs` tabs, titles dropped if the link would pass LINK_SOFT. */
export async function buildShare(share: Share, maxTabs: number): Promise<Built> {
  let tracking = 0, secrets = 0, priv = 0, other = 0, kept = 0, cut = 0;
  const groups: ShareGroup[] = [];
  for (const g of share.groups.slice(0, LIM.groups)) {
    const tabs: ShareGroup["tabs"] = [];
    for (const t of g.tabs) {
      const c = cleanForShare(t.url);
      if (c.url === null) { if (c.why === "private" || c.why === "local") priv++; else other++; continue; }
      if (kept >= maxTabs) { cut++; continue; }
      tracking += c.tracking; secrets += c.secrets; kept++;
      tabs.push({ url: c.url, title: clip(t.title, LIM.title) });
    }
    if (tabs.length) groups.push({ title: clip(g.title, LIM.group), color: COLORS.includes(g.color as GroupColor) ? g.color : "", tabs });
  }
  const json = (titles: boolean) => JSON.stringify({ n: clip(share.name, LIM.name), g: groups.map((g) => [g.title, g.color, g.tabs.map((t) => [t.url, titles ? t.title : ""])]), ...(share.ref && REF_RE.test(share.ref) ? { r: share.ref } : {}) });
  let titles = true; let link = `v1.${await deflate(json(true))}`;
  if (SHARE_BASE.length + 1 + link.length > LINK_SOFT) { const short = `v1.${await deflate(json(false))}`; if (short.length < link.length) { link = short; titles = false; } }
  return { link, url: `${SHARE_BASE}#${link}`, tabs: kept, groups: groups.length, tracking, secrets, left: { private: priv, other }, titles, cut };
}

export class ShareError extends Error { constructor(public kind: "empty" | "bad" | "newer" | "too-big" | "old-browser") { super(kind); } }
/** A link a friend sent (the whole address, or just "v1.…"), checked with the same limits as the share page. */
export async function decodeShare(text: string): Promise<Share & { tabs: number; dropped: number; link: string }> {
  let raw = String(text ?? "").trim();
  const hash = raw.indexOf("#"); if (hash >= 0) raw = raw.slice(hash + 1);
  if (!raw) throw new ShareError("empty");
  if (!raw.startsWith("v1.")) throw new ShareError(/^v\d+\./.test(raw) ? "newer" : "bad");
  const p = raw.slice(3);
  if (p.length > LIM.payload) throw new ShareError("too-big");
  if (!/^[A-Za-z0-9_-]+$/.test(p)) throw new ShareError("bad");
  let obj: unknown;
  try { obj = JSON.parse(await inflate(p)); } catch (e) { throw e instanceof ShareError ? e : new ShareError("bad"); }
  const o = obj as { n?: unknown; g?: unknown; r?: unknown };
  if (!o || typeof o !== "object" || Array.isArray(o) || !Array.isArray(o.g)) throw new ShareError("bad");
  const groups: ShareGroup[] = []; let tabs = 0, dropped = 0;
  for (const g of o.g as unknown[]) {
    if (groups.length >= LIM.groups || tabs >= LIM.tabs) break;
    if (!Array.isArray(g) || !Array.isArray(g[2])) continue;
    const list: ShareGroup["tabs"] = [];
    for (const t of g[2] as unknown[]) {
      if (tabs >= LIM.tabs) break;
      const u = Array.isArray(t) && typeof t[0] === "string" && t[0].length <= LIM.url && /^https?:\/\//i.test(t[0]) ? (() => { try { const x = new URL(t[0] as string); x.username = ""; x.password = ""; return x.protocol === "http:" || x.protocol === "https:" ? x.href : null; } catch { return null; } })() : null;
      if (!u) { dropped++; continue; }
      list.push({ url: u, title: clip((t as unknown[])[1], LIM.title) }); tabs++;
    }
    if (list.length) groups.push({ title: clip(g[0], LIM.group), color: COLORS.includes(g[1] as GroupColor) ? (g[1] as GroupColor) : "", tabs: list });
  }
  if (!tabs) throw new ShareError("bad");
  return { name: clip(o.n, LIM.name), groups, ref: typeof o.r === "string" && REF_RE.test(o.r) ? o.r : undefined, tabs, dropped, link: `v1.${p}` };
}

/** A shared link as a saved session (kind "import", source "share"), group names and colours kept. */
export function shareToSession(s: Share, id: string, now = Date.now()): Session {
  const tabs: SavedTab[] = []; const groups: Session["windows"][number]["groups"] = [];
  s.groups.forEach((g, i) => {
    const key = g.color || g.title ? `s${i}` : null;
    if (key) groups.push({ key, title: g.title, color: (g.color || "grey") as GroupColor, collapsed: false });
    for (const t of g.tabs) tabs.push({ url: t.url, title: t.title || hostOf(t.url), groupKey: key });
  });
  return { id, name: s.name || "Shared tabs", createdAt: now, kind: "import", source: "share", windows: [{ tabs, groups }] };
}
const hostOf = (u: string) => { try { return new URL(u).host.replace(/^www\./, ""); } catch { return u; } };

// ---- where the link goes. Each is a web address the browser opens in a new tab; nothing is sent by us.
export type Target = "whatsapp" | "telegram" | "email" | "sms" | "x";
export function shareText(name: string, tabs: number, ref?: string): string {
  const what = `${tabs} tab${tabs === 1 ? "" : "s"}${name ? ` · ${name}` : ""}`;
  return `${what}\nOpen them with one tap:${ref ? ` (Tab Lifeboat invite code ${ref} gives you 7 extra days of Pro)` : ""}`;
}
export function targetUrl(t: Target, url: string, text: string, subject = "Tabs for you"): string {
  const e = encodeURIComponent;
  switch (t) {
    case "whatsapp": return `https://wa.me/?text=${e(`${text}\n${url}`)}`;
    case "telegram": return `https://t.me/share/url?url=${e(url)}&text=${e(text)}`;
    case "x": return `https://x.com/intent/post?text=${e(text)}&url=${e(url)}`;
    case "email": return `mailto:?subject=${e(subject)}&body=${e(`${text}\n${url}`)}`;
    case "sms": return `sms:?&body=${e(`${text} ${url}`)}`;
  }
}
/** Email and SMS apps cut long links, so they are offered only for links under LINK_SOFT. */
export const targetsFor = (urlLength: number): Target[] => (urlLength <= LINK_SOFT ? ["whatsapp", "telegram", "email", "sms", "x"] : ["whatsapp", "telegram", "x"]);

// ---- deflate-raw + base64url with the browser's own streams (no library)
const b64u = (b: Uint8Array) => { let s = ""; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000)); return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); };
const unb64u = (s: string) => { const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)); const o = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) o[i] = bin.charCodeAt(i); return o; };
async function deflate(text: string): Promise<string> {
  const out = new Response(new Blob([new TextEncoder().encode(text)]).stream().pipeThrough(new CompressionStream("deflate-raw")));
  return b64u(new Uint8Array(await out.arrayBuffer()));
}
/** Stops as soon as the output passes LIM.json, so a tiny link can't fill memory (zip bomb). */
async function inflate(p: string): Promise<string> {
  let bytes: Uint8Array; try { bytes = unb64u(p); } catch { throw new ShareError("bad"); }
  let ds: DecompressionStream; try { ds = new DecompressionStream("deflate-raw"); } catch { throw new ShareError("old-browser"); }
  const reader = new Blob([bytes as BlobPart]).stream().pipeThrough(ds).getReader();
  const parts: Uint8Array[] = []; let n = 0;
  try {
    for (;;) {
      const { value, done } = await reader.read(); if (done) break;
      n += value.length; if (n > LIM.json) { void reader.cancel().catch(() => {}); throw new ShareError("too-big"); }
      parts.push(value);
    }
  } catch (e) { throw e instanceof ShareError ? e : new ShareError("bad"); }
  const all = new Uint8Array(n); let o = 0; for (const x of parts) { all.set(x, o); o += x.length; }
  return new TextDecoder("utf-8", { fatal: true }).decode(all);
}
