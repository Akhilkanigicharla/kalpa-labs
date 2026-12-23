// Search quality check: realistic queries over the test archive (tests/corpus.ts: export fixtures + sample chats),
// keyword-only vs hybrid (keyword + meaning), top-3 hit rate. Also times the meaning model and the vector scan.
// Run: npx jiti scripts/eval-search.ts            (keyword-only, plus scan timings with stand-in vectors)
//      MODEL=1 npx jiti scripts/eval-search.ts    (also hybrid: downloads the pinned model from Hugging Face)
//      MODEL_DIR=/path npx jiti scripts/eval-search.ts  (hybrid from a local copy: /path/<model id>/config.json, ...)
import { plan } from "../lib/chunk";
import { fuse } from "../lib/hybrid";
import { quantize, topK, toMatrix } from "../lib/quant";
import { VaultIndex } from "../lib/search";
import { DTYPE, MODEL_ID, MODEL_REVISION, POOLING } from "../lib/semantic";
import { corpus } from "../tests/corpus";

type Q = { q: string; kind: "words" | "meaning" | "telugu/hindi"; want: string[] };
const S1 = "chatgpt:conv-sourdough-b", S2 = "claude:conv-sourdough-g", LIS = "chatgpt:conv-lisbon-a", REF = "claude:demo-2", DOOR = "copilot:t08cde3d5";
export const QUERIES: Q[] = [
  { q: "sourdough proof", kind: "words", want: [S1] },
  { q: "water tomatoes", kind: "words", want: ["claude:conv-garden-h"] },
  { q: "remove duplicates python", kind: "words", want: ["chatgpt:demo-1"] },
  { q: "squeaky door", kind: "words", want: [DOOR] },
  { q: "warp coil", kind: "words", want: ["gemini:t83e8ea86"] },
  { q: "FTS5", kind: "words", want: ["gemini:abc123"] },
  { q: "blanket fort", kind: "words", want: ["gemini:demo-3"] },
  { q: "Lisbon budget", kind: "words", want: [LIS] },
  { q: "refund cancelled flight", kind: "words", want: [REF] },
  { q: "compound interest", kind: "words", want: ["perplexity:demo-5"] },
  { q: "list files sorted by size", kind: "words", want: ["gemini:t5e6f8031"] },
  { q: "bread recipe", kind: "meaning", want: [S1, S2] },
  { q: "cheap trip to portugal", kind: "meaning", want: [LIS] },
  { q: "get my money back from airline", kind: "meaning", want: [REF] },
  { q: "how to grow plants on my terrace", kind: "meaning", want: ["chatgpt:conv-herbs-c"] },
  { q: "fix a noisy hinge", kind: "meaning", want: [DOOR] },
  { q: "faster than light travel", kind: "meaning", want: ["gemini:t83e8ea86"] },
  { q: "how savings grow over the years", kind: "meaning", want: ["perplexity:demo-5"] },
  { q: "deduplicate an array but keep the order", kind: "meaning", want: ["chatgpt:demo-1"] },
  { q: "what clothes to bring for a short holiday", kind: "meaning", want: ["copilot:t1d449d30"] },
  { q: "short poem about the weather", kind: "meaning", want: ["gemini:t34a109a1"] },
  { q: "which addresses hit the admin page", kind: "meaning", want: ["claude:c0ffee00-0000-4000-8000-000000000001"] },
  { q: "letter to a supplier about downtime", kind: "meaning", want: ["gemini:tcc56c77c"] },
  { q: "రొట్టె ఎలా తయారు చేయాలి", kind: "telugu/hindi", want: [S1, S2] },             // how do I make bread
  { q: "తలుపు శబ్దం చేస్తోంది ఏమి చేయాలి", kind: "telugu/hindi", want: [DOOR] },     // the door makes a noise, what to do
  { q: "एयरलाइन से पैसे वापस पाने के लिए ईमेल", kind: "telugu/hindi", want: [REF] },  // email to get money back from an airline
  { q: "पुर्तगाल की सस्ती यात्रा", kind: "telugu/hindi", want: [LIS] },                // a cheap trip to Portugal
];

type Embed = (t: string[]) => Promise<Float32Array[]>;
async function loadModel(): Promise<Embed | null> {
  if (!process.env.MODEL && !process.env.MODEL_DIR) return null;
  const { env, pipeline } = await import("@huggingface/transformers");
  if (process.env.MODEL_DIR) { env.localModelPath = process.env.MODEL_DIR; env.allowRemoteModels = false; }
  const run = (await pipeline("feature-extraction", MODEL_ID, { dtype: DTYPE, revision: MODEL_REVISION })) as unknown as (t: string[], o: object) => Promise<{ data: Float32Array; dims: number[] }>;
  return async (texts) => { const o = await run(texts, { pooling: POOLING, normalize: true }); const d = o.dims.at(-1)!; return texts.map((_, i) => o.data.slice(i * d, (i + 1) * d)); };
}

const pct = (n: number, d: number) => `${n}/${d} (${Math.round((100 * n) / d)}%)`;
async function main() {
  const chats = corpus();
  const index = new VaultIndex(chats);
  const embed = await loadModel();
  let matrix = null as ReturnType<typeof toMatrix> | null;
  if (embed) {
    const { add } = plan(chats, new Map(), "eval");
    const t0 = performance.now();
    const rows: { id: string; q: Int8Array; s: number }[] = [];
    for (let i = 0; i < add.length; i += 8) {
      const part = add.slice(i, i + 8);
      const v = await embed(part.map((c) => c.text));
      part.forEach((c, j) => rows.push({ id: c.id, ...quantize(v[j]!) }));
    }
    const ms = performance.now() - t0;
    console.log(`embedded ${add.length} passages in ${Math.round(ms)} ms = ${Math.round((ms / add.length) * 100)} ms per 100 passages (Node, onnxruntime-node)`);
    matrix = toMatrix(rows);
  }
  const rowsOut: string[] = [];
  const score: Record<string, { kw: number; hy: number; n: number }> = {};
  for (const x of QUERIES) {
    const kw = index.find(x.q);
    const k3 = fuse(index, kw, null).groups.slice(0, 3).map((g) => g.chat.id);
    const meaning = embed && matrix ? topK(matrix, (await embed([x.q]))[0]!, 100, 0.2) : null;
    const h3 = meaning ? fuse(index, kw, meaning).groups.slice(0, 3).map((g) => g.chat.id) : [];
    const kwHit = x.want.some((w) => k3.includes(w)), hyHit = x.want.some((w) => h3.includes(w));
    const s = (score[x.kind] ??= { kw: 0, hy: 0, n: 0 });
    s.n++; if (kwHit) s.kw++; if (hyHit) s.hy++;
    rowsOut.push(`| ${x.q} | ${x.kind} | ${kw.exact ? "exact" : "closest"} | ${kwHit ? "yes" : "no"} | ${meaning ? (hyHit ? "yes" : "no") : "-"} |`);
  }
  console.log("| query | kind | keyword label | keyword top-3 | hybrid top-3 |\n|---|---|---|---|---|");
  console.log(rowsOut.join("\n"));
  for (const [k, s] of Object.entries(score)) console.log(`${k}: keyword ${pct(s.kw, s.n)}${embed ? `, hybrid ${pct(s.hy, s.n)}` : ""}`);
  scanTimings();
}

/** Storage and scan cost with stand-in vectors (the scan does the same work whatever the numbers are). */
function scanTimings() {
  const perChat = 20 * 2;   // assumption: a chat of 20 prompt/answer pairs, answers ~900 characters = ~2 passages each
  for (const chatsN of [1000, 5000]) {
    const n = chatsN * perChat;
    const rows = Array.from({ length: n }, (_, r) => { const v = new Float32Array(384); for (let j = 0; j < 384; j++) v[j] = Math.sin(r * 7 + j); return { id: `c${r}|0|0`, ...quantize(v) }; });
    const m = toMatrix(rows);
    const q = new Float32Array(384).map((_, j) => Math.cos(j));
    topK(m, q, 100);
    const t0 = performance.now();
    for (let k = 0; k < 5; k++) topK(m, q, 100);
    const bytes = n * (384 + 4 + 2 * 24 + 8);   // int8 vector + scale + two ids + message index, before IndexedDB overhead
    console.log(`${chatsN} chats ≈ ${n} passages: ~${(bytes / 1e6).toFixed(1)} MB stored, scan ${((performance.now() - t0) / 5).toFixed(1)} ms`);
  }
}
void main();
