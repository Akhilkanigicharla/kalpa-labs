// What every account-sync connector shares. A connector runs in the content script on its own AI site, with the
// person's existing session: every request goes to that same site (same origin, the browser's own cookies), nothing else.
// A token a site's own app sends in a header (ChatGPT's session token) is read at run time, kept in memory for this one
// run (Ctx.memo) and never stored, logged or sent anywhere but that site. No custom user agent, no faked headers.
import type { Imported } from "../import-base";
import type { SiteId } from "../model";
import { type Clock, type Control, contentType, Limiter, looksLikeChallenge, politely, SiteChallenge } from "./rate";

export interface ListItem {
  /** The chat's id on the site. */ id: string;
  title: string;
  /** When the site says it last changed (ms UTC); 0 if the site doesn't say. */ updatedAt: number;
  createdAt?: number;
}

export interface Ctx {
  readonly origin: string;
  readonly signal: AbortSignal;
  /** Memory for this run only (tokens, account ids). Thrown away when the run ends. */
  readonly memo: Map<string, unknown>;
  /** The page itself (Gemini keeps the values its app sends in the page). null in tests. */
  readonly doc: Document | null;
  /** The site's own localStorage, read-only (DeepSeek's app keeps its token there). null in tests. */
  readonly local: Pick<Storage, "getItem"> | null;
  /** GET or POST on the site; the answer must be JSON, or the run stops (a challenge page, a sign-in page…). */
  json<T = unknown>(path: string, init?: Req): Promise<T>;
  /** Same, for an answer that is text (Gemini's batchexecute); an HTML page still stops the run. */
  text(path: string, init?: Req): Promise<string>;
  /** Requests made in this run, and bytes sent (for the trust log). */
  readonly stats: { requests: number; bytesOut: number };
}
export interface Req { method?: "GET" | "POST"; headers?: Record<string, string>; body?: string | URLSearchParams }

export interface Connector {
  site: SiteId;
  /** true when the endpoints match an open-source exporter updated in 2025-2026 (research/sync-endpoints-2026-12-23.md). */
  verified: boolean;
  /** The list comes newest-changed first, so a sync can stop paging once it meets chats it already has. */
  newestFirst: boolean;
  /** The person's chat list, a page at a time. */
  list(ctx: Ctx): AsyncGenerator<ListItem[]>;
  /** One chat, mapped to the vault's shape (original chat link kept). null if it has no messages. */
  read(ctx: Ctx, item: ListItem): Promise<Imported | null>;
}

export type Fetcher = (url: string, init: RequestInit) => Promise<Response>;
export interface CtxOpts {
  origin: string; fetch: Fetcher; clock: Clock; control: Control; gapMs: number;
  doc?: Document | null; local?: Pick<Storage, "getItem"> | null; onWait?: (ms: number, status: number) => void;
}

/** A request context bound to one site's origin. Any path that would leave that origin is refused. */
export function makeCtx(o: CtxOpts): Ctx {
  const limiter = new Limiter(o.gapMs, o.clock);
  const stats = { requests: 0, bytesOut: 0 };
  const send = async (path: string, init: Req = {}) => {
    const url = new URL(path, o.origin);
    if (url.origin !== o.origin) throw new Error("other-origin");
    const body = init.body instanceof URLSearchParams ? init.body.toString() : init.body;
    const headers: Record<string, string> = { accept: "application/json, text/plain, */*", ...init.headers };
    if (init.body instanceof URLSearchParams) headers["content-type"] = "application/x-www-form-urlencoded;charset=UTF-8";
    else if (body !== undefined && !headers["content-type"]) headers["content-type"] = "application/json";
    return politely(() => {
      stats.requests++;
      stats.bytesOut += new TextEncoder().encode(url.href + (body ?? "")).length;
      // redirect "manual": a bounce to a sign-in or check page comes back as a redirect, and the run stops (rate.ts judge)
      return o.fetch(url.href, { method: init.method ?? (body !== undefined ? "POST" : "GET"), headers, body, credentials: "include", cache: "no-store", redirect: "manual", signal: o.control.signal });
    }, { limiter, clock: o.clock, control: o.control, onWait: o.onWait });
  };
  // A page instead of data (HTML, often a check page): stop. Chat text itself is never scanned for words like "captcha".
  const readText = async (r: Response) => {
    const t = await r.text();
    if (contentType(r) === "text/html" || /^\s*</.test(t)) throw new SiteChallenge(looksLikeChallenge(t) ? "challenge" : "page");
    return t;
  };
  return {
    origin: o.origin, signal: o.control.signal, memo: new Map(), doc: o.doc ?? null, local: o.local ?? null, stats,
    async json<T>(path: string, init?: Req) {
      const r = await send(path, init);
      const type = contentType(r);
      if (type && !type.includes("json")) throw new SiteChallenge("not-json");
      const t = await readText(r);
      try { return JSON.parse(t) as T; } catch { throw new SiteChallenge("not-json"); }
    },
    async text(path: string, init?: Req) { return readText(await send(path, init)); },
  };
}

/** Helpers for mapping the sites' JSON. */
export type J = Record<string, unknown>;
export const obj = (v: unknown): J => (v && typeof v === "object" && !Array.isArray(v) ? (v as J) : {});
export const arr = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);
export const s = (v: unknown): string => (typeof v === "string" ? v : typeof v === "number" ? String(v) : "");
