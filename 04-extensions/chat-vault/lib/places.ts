// Which places the side bar shows. A brand-new vault shows only what works on day 0 (Search, Chats, Import, Privacy,
// Settings); the rest appear once they have something in them, so nobody lands on a screen of empty promises.
import type { Chat } from "./model";

export interface VaultCounts { chats: number; starred: number; code: number; prompts: number; cards: number; /** topic groups auto-organise would offer */ groups?: number }
/** Always in the side bar. */
export const ALWAYS = new Set(["search", "chats", "import", "settings", "trust", "pro"]);

export function countVault(chats: Chat[], prompts: number, cards: number): VaultCounts {
  let starred = 0, code = 0;
  for (const c of chats) for (const m of c.messages) { if (m.starred) starred++; code += m.code.length; }
  return { chats: chats.filter((c) => c.messages.length).length, starred, code, prompts, cards };
}

/** True when the place `id` should show. `current` (the place open now) always shows, so the person never loses it. */
export function showPlace(id: string, n: VaultCounts, current = ""): boolean {
  if (ALWAYS.has(id) || id === current) return true;
  switch (id) {
    case "starred": return n.starred > 0;
    case "snippets": return n.code > 0;
    case "cards": return n.cards > 0;
    case "prompts": return n.prompts > 0 || n.chats >= 3;   // with a few chats, repeated questions can be found and kept
    case "organise": return (n.groups ?? 0) > 0;             // only when there is a real group to offer
    default: return n.chats > 0;                            // tools that work on saved chats (Obsidian sync, ...)
  }
}
