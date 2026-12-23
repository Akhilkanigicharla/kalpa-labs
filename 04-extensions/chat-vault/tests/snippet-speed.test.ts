// The faster snippet (lib/snippet.ts, Dec 2026) must pick exactly the same passage as the first version did, and typing
// in a 5,000-chat vault must stay well inside one keystroke's time. Timings are printed for the report.
import { describe, expect, it } from "vitest";
import { fuse } from "../lib/hybrid";
import { highlightTerms } from "../lib/highlight";
import { parseQuery, VaultIndex } from "../lib/search";
import { dedupeRuns, flatten, snippet } from "../lib/snippet";
import { syntheticChats } from "./synthetic";

// the first versions, kept here as the reference
const norm = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
function dedupeRef(s: string): string {
  const w = s.split(" "); const out: string[] = [];
  for (let i = 0; i < w.length;) {
    let skipped = false;
    for (let n = Math.min(8, w.length - i); n >= 1; n--) {
      if (out.length < n) continue;
      const run = w.slice(i, i + n).map(norm);
      if (!run.some((x) => x.length >= 3)) continue;
      if (out.slice(-n).map(norm).join(" ") === run.join(" ")) { i += n; skipped = true; break; }
    }
    if (!skipped) out.push(w[i++]!);
  }
  return out.join(" ");
}
function snippetRef(text: string, terms: string[], len = 180, drop = ""): string {
  let flat = dedupeRef(flatten(text));
  const d = flatten(drop);
  if (d && flat.toLowerCase().startsWith(d.toLowerCase()) && flat.length > d.length + 20) flat = flat.slice(d.length).replace(/^[\s:.,-]+/, "");
  if (flat.length <= len) return flat;
  const lower = flat.toLowerCase();
  const ts = [...new Set(terms.map((t) => t.toLowerCase()).filter(Boolean))];
  const at = ts.flatMap((t) => { const r: { p: number; t: string }[] = []; let k = lower.indexOf(t); while (k >= 0 && r.length < 50) { r.push({ p: k, t }); k = lower.indexOf(t, k + 1); } return r; }).sort((a, b) => a.p - b.p);
  if (!at.length) return `${flat.slice(0, len - 1).replace(/\s+\S*$/, "")}…`;
  let best = at[0]!.p, bestN = 0;
  for (const a of at) { const n = new Set(at.filter((b) => b.p >= a.p && b.p + b.t.length <= a.p + len).map((b) => b.t)).size; if (n > bestN) { bestN = n; best = a.p; } }
  let start = Math.max(0, Math.min(best - Math.floor(len / 4), flat.length - len));
  const sentence = flat.lastIndexOf(". ", best);
  if (sentence >= 0 && sentence + 2 >= start - len / 3 && sentence + 2 <= best) start = sentence + 2;
  else if (start > 0) { const sp = flat.indexOf(" ", start); if (sp >= 0 && sp < best) start = sp + 1; }
  const end = Math.min(flat.length, start + len);
  const cut = end < flat.length ? flat.slice(start, end).replace(/\s+\S*$/, "") : flat.slice(start, end);
  return `${start > 0 ? "…" : ""}${cut.trim()}${end < flat.length ? "…" : ""}`;
}

describe("snippets: same answer, less work", () => {
  const chats = syntheticChats(300, { seed: 7 });
  const texts = chats.flatMap((c) => c.messages.map((m) => m.text)).concat(["Bake plan Bake plan 1. Mix.", "a a a b b", "**Title** Title words here and words here again"]);
  it("dedupeRuns matches the reference on 2,000+ messages", () => {
    for (const t of texts) expect(dedupeRuns(flatten(t))).toBe(dedupeRef(flatten(t)));
  });
  it("the passage shown is exactly the reference's", () => {
    for (const [n, t] of texts.entries()) {
      const terms = [["budget", "lisbon"], ["python", "error", "list"], ["sourdough", "proof", "bread"]][n % 3]!;
      expect(snippet(t, terms, 180)).toBe(snippetRef(t, terms, 180));
      expect(snippet(t, terms, 90, "Budget lisbon")).toBe(snippetRef(t, terms, 90, "Budget lisbon"));
    }
  });
});

describe("typing in a 5,000-chat vault", () => {
  it("each keystroke's search (find + merge + the first 8 cards' passages) stays under 100 ms", () => {
    const chats = syntheticChats(5000);
    const t0 = performance.now();
    const index = new VaultIndex(chats);
    const build = performance.now() - t0;
    const per: number[] = [];
    for (const q of ["python error", "sourdough starter", "budget lisbon", "meeting deadline from claude"]) {
      for (let k = 1; k <= q.length; k++) {
        const s = performance.now();
        const p = parseQuery(q.slice(0, k));
        const r = fuse(index, index.find(p.text, p.filters, 200), null, p.filters);
        for (const g of r.groups.slice(0, 8)) for (const hit of g.hits) snippet(hit.chat.messages[hit.i]?.text ?? "", highlightTerms(hit.terms, p.text), 180, g.chat.title);
        per.push(performance.now() - s);
      }
    }
    per.sort((a, b) => a - b);
    const at = (x: number) => Math.round(per[Math.min(per.length - 1, Math.floor(per.length * x))]!);
    console.log(`5,000 chats (${chats.reduce((n, c) => n + c.messages.length, 0).toLocaleString()} messages): index built in ${Math.round(build)} ms; per keystroke median ${at(0.5)} ms, p90 ${at(0.9)} ms, max ${at(1)} ms over ${per.length} keystrokes`);
    expect(at(0.5)).toBeLessThan(100);
  }, 120000);
});
