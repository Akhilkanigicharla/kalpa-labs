// Six sample chats so a new person can try search, stars, snippets and export before saving anything of their own.
// Marked source "demo"; "Remove demo chats" deletes exactly these.
import type { Incoming } from "./db";
import { makeMsg } from "./model";

const D = 864e5;
export function demoChats(now = Date.now()): (Incoming & { createdAt: number; updatedAt: number })[] {
  const c = (site: Incoming["site"], id: string, title: string, daysAgo: number, turns: [string, string][]) => ({
    site, siteChatId: `demo-${id}`, title, url: "", createdAt: now - daysAgo * D, updatedAt: now - daysAgo * D,
    messages: turns.flatMap(([q, a], i) => [makeMsg("user", q, now - daysAgo * D + i * 60000), makeMsg("assistant", a, now - daysAgo * D + i * 60000 + 20000)]),
  });
  return [
    c("chatgpt", "1", "Python: remove duplicates from a list", 2, [
      ["How do I remove duplicates from a list in Python but keep the order?", "Use a dict, which keeps insertion order (Python 3.7+):\n\n```python\nitems = [3, 1, 3, 2, 1]\nunique = list(dict.fromkeys(items))\nprint(unique)  # [3, 1, 2]\n```\n\nThis runs in O(n) and works for any hashable items."],
      ["And for a list of dicts?", "Pick a key that makes two items \"the same\":\n\n```python\nseen = set()\nout = []\nfor row in rows:\n    k = row[\"email\"].lower()\n    if k not in seen:\n        seen.add(k)\n        out.append(row)\n```"],
    ]),
    c("claude", "2", "Polite email asking for a refund", 5, [
      ["Write a short, polite email asking an airline for a refund for a cancelled flight on 12 Dec.", "Subject: Refund request for cancelled flight on 12 December\n\nDear Customer Care,\n\nMy flight on 12 December was cancelled. As I did not travel, I'd like a full refund to my original payment method. My booking reference is [PNR].\n\nThank you for your help.\n\nKind regards,\n[Your name]"],
    ]),
    c("gemini", "3", "Hyderabad weekend plan", 9, [
      ["Plan a relaxed 2-day weekend in Hyderabad for a family with kids.", "**Day 1**\n- Morning: Salar Jung Museum (the musical clock plays at noon)\n- Lunch: biryani near Charminar\n- Evening: Hussain Sagar boat ride and Lumbini Park\n\n**Day 2**\n- Morning: Golconda Fort before the heat\n- Afternoon: Nehru Zoological Park\n- Evening: light and sound show at Golconda"],
    ]),
    c("deepseek", "4", "SQL: monthly totals", 16, [
      ["SQL to get total sales per month from an orders table with created_at and amount", "```sql\nSELECT date_trunc('month', created_at) AS month,\n       SUM(amount) AS total\nFROM orders\nGROUP BY 1\nORDER BY 1;\n```\n\nOn MySQL use `DATE_FORMAT(created_at, '%Y-%m-01')` instead of `date_trunc`."],
    ]),
    c("perplexity", "5", "UPI vs NEFT vs IMPS", 30, [
      ["Difference between UPI, NEFT and IMPS for sending money in India", "- **UPI**: instant, 24×7, using a UPI ID or QR; usual limit ₹1 lakh a day (higher for some categories).\n- **IMPS**: instant, 24×7, using account number + IFSC.\n- **NEFT**: settles in half-hourly batches, 24×7 since Dec 2019; no upper limit set by RBI.\n\nCheck your bank's own limits and charges before a large transfer."],
    ]),
    c("grok", "6", "Ideas for a 5-minute talk", 45, [
      ["Give me 3 ideas for a 5-minute talk at a college tech fest", "1. **How UPI moves money in 2 seconds**: a simple tour of what happens after you scan a QR.\n2. **Your phone's battery, explained**: why 20–80% charging helps.\n3. **Spot a fake website in 10 seconds**: the address bar, the padlock and three habits."],
    ]),
  ];
}
