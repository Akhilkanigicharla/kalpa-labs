// Live check of the site chat on the real free models (24 Dec 2026): asks what visitors ask and prints the answers.
// Run: GROQ_API_KEY=... OPENROUTER_API_KEY=... node 00-hq/site/tests/chat_live.mjs   (skips without keys; no callback is saved)
import assert from "node:assert";
import { reply } from "../netlify/functions/chat.mjs";

if (!process.env.GROQ_API_KEY && !process.env.OPENROUTER_API_KEY) { console.log("chat live check: skipped (no model keys)"); process.exit(0); }
const Q = [
  { q: "Does BotBhai work on Telegram today?", te: false },
  { q: "BotBhai ఈరోజు టెలిగ్రామ్‌లో పనిచేస్తుందా?", te: true },
  { q: "botbhai telegram lo ippudu pani chestunda?", te: false, latn: true },
];
let bad = 0;
for (const { q, te, latn } of Q) {
  const out = await reply({ chatInput: q, history: [] }, { deadlineMs: 20000, allowSave: async () => false });
  const text = typeof out === "string" ? out : JSON.stringify(out);
  console.log(`\nQ: ${q}\nA: ${text}`);
  const checks = [
    [/pilot|పైల[టె]|పిల[టో]|pailat|pilat/i.test(text), "says it is set up in the pilot"],
    [!/^\W*(yes|avunu|అవును|haan)\b/i.test(text) && !/\b(already|works on telegram today|is live on telegram)\b/i.test(text), "does not say yes or already"],
    [te ? /[\u0C00-\u0C7F]/.test(text) : !/[\u0C00-\u0C7F]/.test(text) && (!latn || /\b(ledu|chestam|undi|mee|memu|anna|tarvata|cheyyandi|ivvandi)\b/i.test(text)), te ? "answers in Telugu script" : latn ? "answers in Tenglish" : "answers in English letters"],
  ];
  for (const [ok, what] of checks) { console.log(`  ${ok ? "ok  " : "FAIL"} ${what}`); if (!ok) bad++; }
}
assert.strictEqual(bad, 0, `${bad} chat answer check(s) failed`);
console.log("\nchat live check: all answers match the page");
