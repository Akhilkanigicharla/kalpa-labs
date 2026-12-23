// Carry a chat to another AI (feature 7): a clear hand-over note built from a saved chat, sized to fit the other AI's box.
import { type Chat, SITE_NAMES, type SiteId } from "./model";

/** Characters that fit comfortably in each site's message box (well under their limits, so nothing is cut off). */
export const LIMIT: Record<SiteId, number> = { chatgpt: 30000, claude: 30000, gemini: 30000, deepseek: 20000, grok: 20000, perplexity: 12000, copilot: 10000 };
export type Mode = "key" | "last";
export interface Handoff { text: string; used: number; total: number; trimmed: boolean }

const clip = (s: string, n: number) => (s.length > n ? `${s.slice(0, Math.max(0, n - 1)).trimEnd()}…` : s);

export function buildHandoff(c: Chat, to: SiteId, mode: Mode = "key", lastN = 8): Handoff {
  const limit = LIMIT[to];
  const head = `Here is a conversation I had with ${SITE_NAMES[c.site]} about "${c.title}". Please read it and continue from where it ends.${c.summary ? `\n\nShort summary: ${c.summary}` : ""}\n\n--- Conversation ---`;
  const foot = "--- End ---\n\nMy next question:";
  const msgs = c.messages.filter((m) => m.text.trim());
  let picked = mode === "last" ? msgs.slice(-lastN) : msgs;
  const fmt = (perMsg: number) => picked.map((m) => `${m.role === "user" ? "Me" : SITE_NAMES[c.site]}: ${clip(m.text.trim(), m.role === "user" ? Math.min(perMsg, 1500) : perMsg)}`).join("\n\n");
  let per = 4000;
  let body = fmt(per);
  // too long: shorten each answer, then drop the oldest messages, always keeping the first question and the end
  while (head.length + body.length + foot.length + 8 > limit && per > 400) { per = Math.floor(per * 0.7); body = fmt(per); }
  while (head.length + body.length + foot.length + 8 > limit && picked.length > 3) {
    picked = mode === "key" && picked[0] === msgs[0] ? [picked[0]!, ...picked.slice(2)] : picked.slice(1);
    body = fmt(per);
  }
  const text = `${head}\n\n${body}\n\n${foot}`.slice(0, limit);
  return { text, used: picked.length, total: msgs.length, trimmed: picked.length < msgs.length || per < 4000 };
}
