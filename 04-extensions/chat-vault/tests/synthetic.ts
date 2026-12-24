// A big made-up vault for speed checks: `n` chats across all 7 sites, each a few question/answer pairs built from a
// mixed vocabulary (cooking, travel, code, money, health, work), so prefixes like "p", "py", "pyt" hit thousands of
// messages the way a real history does. Deterministic (seeded), so timings compare run to run.
import { type Chat, makeMsg, SITE_IDS } from "../lib/model";

const TOPICS: Record<string, string[]> = {
  cooking: ["sourdough", "starter", "proof", "bread", "oven", "flour", "recipe", "pasta", "sauce", "garlic", "tomato", "bake", "dough", "yeast", "salt", "butter", "curry", "rice", "lentils", "spices"],
  travel: ["lisbon", "portugal", "budget", "flight", "hotel", "train", "itinerary", "museum", "beach", "visa", "passport", "packing", "tokyo", "paris", "hostel", "airport", "luggage", "weekend", "tour", "map"],
  code: ["python", "javascript", "typescript", "function", "error", "array", "list", "dictionary", "sql", "query", "index", "database", "async", "promise", "regex", "docker", "deploy", "server", "react", "component"],
  money: ["savings", "interest", "compound", "budget", "invoice", "tax", "salary", "loan", "mortgage", "stocks", "pension", "expenses", "refund", "receipt", "bank", "credit", "debt", "rent", "insurance", "spending"],
  health: ["sleep", "exercise", "running", "stretching", "protein", "water", "posture", "headache", "steps", "yoga", "meditation", "diet", "vitamins", "walking", "breathing", "stress", "routine", "muscles", "recovery", "hydration"],
  work: ["meeting", "email", "manager", "deadline", "project", "roadmap", "presentation", "slides", "interview", "resume", "promotion", "feedback", "team", "client", "proposal", "contract", "report", "metrics", "launch", "planning"],
};
const GLUE = ["the", "a", "with", "for", "and", "then", "so", "because", "when", "this", "that", "your", "you", "can", "should", "try", "use", "keep", "about", "make", "more", "less", "first", "after", "before", "simple", "best", "way", "steps", "here"];
const NAMES = Object.keys(TOPICS);

function rng(seed: number) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** `n` chats, about `pairs` question/answer pairs each, answers about `words` words. */
export function syntheticChats(n = 5000, opts: { pairs?: number; words?: number; seed?: number; now?: number } = {}): Chat[] {
  const r = rng(opts.seed ?? 42), pairs = opts.pairs ?? 4, words = opts.words ?? 110, now = opts.now ?? Date.UTC(2026, 11, 23);
  const pick = <T>(a: T[]) => a[Math.floor(r() * a.length)]!;
  const sentence = (topic: string[], len: number) => Array.from({ length: len }, () => (r() < 0.45 ? pick(topic) : pick(GLUE))).join(" ");
  const out: Chat[] = [];
  for (let i = 0; i < n; i++) {
    const topic = TOPICS[pick(NAMES)]!;
    const site = SITE_IDS[i % SITE_IDS.length]!;
    const at = now - Math.floor(r() * 400) * 864e5;
    const title = `${pick(topic)} ${pick(topic)} ${pick(GLUE)} ${pick(topic)}`.replace(/^./, (c) => c.toUpperCase());
    const messages = Array.from({ length: pairs + Math.floor(r() * 3) - 1 }, (_, k) => [
      makeMsg("user", `${sentence(topic, 8 + Math.floor(r() * 14))}?`, at + k * 60000),
      makeMsg("assistant", `${sentence(topic, Math.floor(words * (0.6 + r() * 0.8)))}.`, at + k * 60000 + 20000),
    ]).flat();
    out.push({ id: `${site}:syn-${i}`, site, siteChatId: `syn-${i}`, title, url: `https://example.invalid/c/syn-${i}`, createdAt: at, updatedAt: at, savedAt: at, source: "import", folderId: null, tags: [], pinned: false, messages });
  }
  return out;
}
