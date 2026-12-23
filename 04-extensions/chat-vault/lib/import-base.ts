// What every export reader shares: the chat shape it returns and small helpers for the files' values.
import type { Msg, SiteId } from "./model";

export interface Imported { site: SiteId; siteChatId: string; title: string; url: string; createdAt: number; updatedAt: number; messages: Msg[] }
export interface ImportReport { chats: Imported[]; format: string; skipped: number; hints: string[] }

export type J = Record<string, unknown>;
export const isObj = (v: unknown): v is J => !!v && typeof v === "object" && !Array.isArray(v);
export const str = (v: unknown) => (typeof v === "string" ? v : "");
/** Seconds, milliseconds, ISO text or Mongo-style {$date} into ms UTC (0 if unknown). */
export function toMs(v: unknown): number {
  if (isObj(v) && "$date" in v) return toMs((v as J).$date);
  if (isObj(v) && "$numberLong" in v) return toMs(Number((v as J).$numberLong));
  if (typeof v === "number" && Number.isFinite(v)) return v < 1e11 ? Math.round(v * 1000) : Math.round(v);
  if (typeof v === "string" && v) { const t = Date.parse(v); return Number.isFinite(t) ? t : 0; }
  return 0;
}
export const htmlToText = (h: string) => h.replace(/<br\s*\/?>/gi, "\n").replace(/<\/(p|div|li|h\d)>/gi, "\n").replace(/<li[^>]*>/gi, "- ").replace(/<[^>]+>/g, "")
  .replace(/&nbsp;/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&").trim();
export const done = (site: SiteId, id: string, title: string, url: string, msgs: Msg[], created: number, updated: number): Imported | null => {
  const messages = msgs.filter((m) => m.text);
  if (!id || !messages.length) return null;
  const ts = messages.map((m) => m.ts ?? 0).filter(Boolean);
  const createdAt = created || (ts.length ? Math.min(...ts) : 0) || Date.now();
  return { site, siteChatId: id, title: title.trim() || messages[0]!.text.slice(0, 80), url, createdAt, updatedAt: updated || (ts.length ? Math.max(...ts) : createdAt), messages };
};
