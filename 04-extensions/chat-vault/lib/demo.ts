// Six sample chats so a new person can try search, stars, snippets and export before saving anything of their own.
// Marked source "demo"; "Remove demo chats" deletes exactly these.
import type { Incoming } from "./db";
import { makeMsg } from "./model";

const D = 864e5;
/** A time inside last calendar month, so the search box's own example ("sql from deepseek last month") always finds it. */
export function inLastMonth(now = Date.now()): number {
  const d = new Date(now);
  return new Date(d.getFullYear(), d.getMonth(), 1).getTime() - 10 * D;   // 10 days before the 1st: always last month
}
export function demoChats(now = Date.now()): (Incoming & { createdAt: number; updatedAt: number })[] {
  const c = (site: Incoming["site"], id: string, title: string, at: number, turns: [string, string][]) => ({
    site, siteChatId: `demo-${id}`, title, url: "", createdAt: at, updatedAt: at,
    messages: turns.flatMap(([q, a], i) => [makeMsg("user", q, at + i * 60000), makeMsg("assistant", a, at + i * 60000 + 20000)]),
  });
  const ago = (days: number) => now - days * D;
  return [
    c("chatgpt", "1", "Python: remove duplicates from a list", ago(2), [
      ["How do I remove duplicates from a list in Python but keep the order?", "Use a dict, which keeps insertion order (Python 3.7+):\n\n```python\nitems = [3, 1, 3, 2, 1]\nunique = list(dict.fromkeys(items))\nprint(unique)  # [3, 1, 2]\n```\n\nThis runs in O(n) and works for any hashable items."],
      ["And for a list of dicts?", "Pick a key that makes two items \"the same\":\n\n```python\nseen = set()\nout = []\nfor row in rows:\n    k = row[\"email\"].lower()\n    if k not in seen:\n        seen.add(k)\n        out.append(row)\n```"],
    ]),
    c("claude", "2", "Polite email asking for a refund", ago(5), [
      ["Write a short, polite email asking an airline for a refund for a cancelled flight.", "Subject: Refund request for my cancelled flight\n\nDear Customer Care,\n\nMy flight on [date] was cancelled. As I did not travel, I'd like a full refund to my original payment method. My booking reference is [reference].\n\nThank you for your help.\n\nKind regards,\n[Your name]"],
    ]),
    c("gemini", "3", "Rainy weekend with kids", ago(9), [
      ["Plan a relaxed rainy weekend at home and nearby for a family with two kids.", "**Saturday**\n- Morning: build a blanket fort and read in it\n- Lunch: make-your-own pizzas\n- Afternoon: the nearest science museum or library\n\n**Sunday**\n- Morning: a puddle walk in rain boots\n- Afternoon: a family board-game tournament\n- Evening: a movie night with popcorn the kids make"],
    ]),
    c("deepseek", "4", "SQL: monthly totals", inLastMonth(now), [
      ["SQL to get total sales per month from an orders table with created_at and amount", "```sql\nSELECT date_trunc('month', created_at) AS month,\n       SUM(amount) AS total\nFROM orders\nGROUP BY 1\nORDER BY 1;\n```\n\nOn MySQL use `DATE_FORMAT(created_at, '%Y-%m-01')` instead of `date_trunc`."],
    ]),
    c("perplexity", "5", "Compound interest, simply", ago(40), [
      ["Explain compound interest simply, with a small example", "Compound interest means you earn interest on your interest too.\n\n- Save 1,000 at 5% a year.\n- After year 1: 1,050.\n- After year 2: 1,102.50 (5% of 1,050, not of 1,000).\n- After 10 years: about 1,629.\n\nThe longer the money stays, the faster it grows."],
    ]),
    c("grok", "6", "Ideas for a 5-minute talk", ago(55), [
      ["Give me 3 ideas for a 5-minute talk at a local tech meetup", "1. **What happens when you tap your card**: the few seconds between tap and \"approved\".\n2. **Your phone's battery, explained**: why keeping it between 20% and 80% helps.\n3. **Spot a fake website in 10 seconds**: the address bar, the padlock and three habits."],
    ]),
  ];
}
