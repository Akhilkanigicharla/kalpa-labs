// What the slim meaning-search bar under the vault header says (entrypoints/vault/learnbar.ts).
import type { MeaningStatus } from "./semantic";

/** The bar's words and how full it is, or null when there is nothing to show. */
export function barText(s: MeaningStatus): { text: string; pct: number } | null {
  const pct = s.total ? Math.min(100, Math.floor((s.done / s.total) * 100)) : 0;
  if (s.phase === "downloading") return { text: s.total ? `Downloading the meaning-search model: ${pct}%` : "Starting the meaning-search download…", pct };
  if (s.phase === "learning" && s.total) return { text: `Learning your chats for meaning search: ${s.done.toLocaleString()} of ${s.total.toLocaleString()}`, pct };
  return null;
}
