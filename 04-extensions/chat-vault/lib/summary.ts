// Feature 9: better titles (free) and short summaries (Pro), made on this computer. Summaries use Chrome's built-in
// Summarizer (Gemini Nano, desktop Chrome 138+) when the computer can run it, otherwise a built-in pick of the chat's
// most telling sentences (TF-IDF sentence scoring, the classic extractive method).
import { db } from "./db";
import type { Chat } from "./model";
import { words } from "./tags";

const VAGUE = /^(new chat|untitled( chat)?|chat|conversation|new conversation|untitled conversation|)$/i;
export const needsTitle = (c: Chat) => VAGUE.test(c.title.trim()) || c.title.trim().length < 3;

/** A short title from the first question: greetings and "can you" removed, cut at a natural break, max 60 characters. */
export function autoTitle(c: Chat): string {
  const q = c.messages.find((m) => m.role === "user")?.text ?? "";
  let t = q.replace(/```[\s\S]*?```/g, " ").replace(/https?:\/\/\S+/g, " ").replace(/\s+/g, " ").trim();
  t = t.replace(/^(hi|hello|hey|hii+|good (morning|evening|afternoon))[\s,!.]+/i, "");
  t = t.replace(/^(please\s+)?(can|could|would|will) you( please)?\s+/i, "").replace(/^(i want( you)? to|i need( you)? to|i'd like( you)? to|help me( to)?|please)\s+/i, "");
  t = t.split(/(?<=[.?!])\s|\n|:\s/)[0] ?? t;
  t = t.replace(/[.?!:;,\s]+$/, "");
  if (t.length > 60) t = `${t.slice(0, 60).replace(/\s+\S*$/, "")}…`;
  return t ? t[0]!.toUpperCase() + t.slice(1) : "Untitled chat";
}

/** 2 or 3 sentences that say what the chat was about and what came out of it. */
export function extractiveSummary(c: Chat, n = 3): string {
  const sentences: { s: string; m: number; pos: number }[] = [];
  c.messages.forEach((m, mi) => {
    const clean = m.text.replace(/```[\s\S]*?```/g, " ").replace(/[#>*_`|-]{1,3}\s?/g, " ").replace(/\s+/g, " ");
    (clean.match(/[^.!?]{25,300}[.!?]/g) ?? []).forEach((s, pos) => { sentences.push({ s: s.trim(), m: mi, pos }); });
  });
  if (!sentences.length) return "";
  const df = new Map<string, number>();
  const sw = sentences.map((x) => new Set(words(x.s)));
  for (const set of sw) for (const w of set) df.set(w, (df.get(w) ?? 0) + 1);
  const q = new Set(words(c.messages.filter((m) => m.role === "user").map((m) => m.text).join(" ")));
  const scored = sentences.map((x, i) => {
    let sc = 0;
    for (const w of sw[i]!) sc += Math.log((sentences.length + 1) / df.get(w)!) * (q.has(w) ? 1.6 : 1);
    sc /= Math.sqrt(sw[i]!.size + 1);
    if (x.pos === 0) sc *= 1.25;                                    // first sentence of a message says the point
    if (c.messages[x.m]?.role === "assistant") sc *= 1.15;          // the answers carry the outcome
    return { ...x, sc, i };
  });
  return scored.sort((a, b) => b.sc - a.sc).slice(0, n).sort((a, b) => a.i - b.i).map((x) => x.s).join(" ");
}

// ---------- Chrome's built-in Summarizer (feature-detected; it is not in every Chrome or on every computer)
type Avail = "unavailable" | "downloadable" | "downloading" | "available";
interface SummarizerAPI { availability(o?: object): Promise<Avail>; create(o: object): Promise<{ summarize(t: string, o?: object): Promise<string>; destroy?(): void }> }
export const summarizerApi = (g: unknown = globalThis): SummarizerAPI | null => ((g as { Summarizer?: SummarizerAPI }).Summarizer ?? null);
export async function builtInStatus(api = summarizerApi()): Promise<Avail> {
  if (!api) return "unavailable";
  try { return await api.availability({ type: "tldr", format: "plain-text", length: "short", outputLanguage: "en" }); } catch { return "unavailable"; }
}
/** Text the model reads: titles and turns, newest kept if it's long. */
export const forModel = (c: Chat, max = 12000) => { const t = `${c.title}\n\n${c.messages.map((m) => `${m.role === "user" ? "Question" : "Answer"}: ${m.text.replace(/```[\s\S]*?```/g, "[code]")}`).join("\n\n")}`; return t.length > max ? `${t.slice(0, 3000)}\n…\n${t.slice(-(max - 3000))}` : t; };

export async function summarise(c: Chat, onProgress?: (p: number) => void, api = summarizerApi()): Promise<{ text: string; how: "chrome" | "built-in" }> {
  const st = await builtInStatus(api);
  if (api && st !== "unavailable") {
    try {
      const s = await api.create({ type: "tldr", format: "plain-text", length: "short", outputLanguage: "en", monitor(m: EventTarget) { m.addEventListener("downloadprogress", (e) => onProgress?.((e as ProgressEvent).loaded)); } });
      const text = (await s.summarize(forModel(c), { context: "A conversation between a person and an AI assistant." })).trim();
      s.destroy?.();
      if (text) return { text, how: "chrome" };
    } catch { /* falls back below */ }
  }
  return { text: extractiveSummary(c), how: "built-in" };
}

/** Saves the summary on the chat, changing nothing else. */
export async function storeSummary(id: string, summary: string) {
  const d = await db();
  const tx = d.transaction("chats", "readwrite");
  const c = await tx.store.get(id);
  if (c && !c.sealed) await tx.store.put({ ...c, summary: summary.slice(0, 2000) });
  await tx.done;
}
