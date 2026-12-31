# OW-first-mkt-ads · Paid ads manager (Marketing): If we ever spent ₹1,000 on ads, where it should go and why

_Agent: Kalpa · model gemini-3.5-flash-lite · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T09:55:42Z · status: waits for the free editor (closer.py)_

```json
{
  "plan": [
    {
      "product": "Map Story skill",
      "price": "₹299",
      "requirement": "Paid Claude plan with code execution"
    },
    {
      "product": "Chart Story skill",
      "price": "₹299",
      "requirement": "Paid Claude plan with code execution"
    },
    {
      "product": "Both skills together",
      "price": "₹499",
      "requirement": "Paid Claude plan with code execution"
    },
    {
      "product": "Made-for-you video",
      "price": "₹499",
      "requirement": "No Claude plan needed"
    },
    {
      "product": "BotBhai 14-day pilot",
      "price": "free",
      "requirement": "Pilot first"
    }
  ],
  "cost_choice": "Option 1: Spend ₹499 on both skills together. Option 2: Spend ₹299 on Map Story and ₹299 on Chart Story. Remaining balance unallocated until Sir says yes.",
  "stop_rule": "Stop immediately if total spend reaches ₹1,000 or if click-through rate drops below 2 percent.",
  "verdict": "hold",
  "verdict_reason": "Gate evidence: mkt-gate pending; money-loop.json shows zero actual spend; REACH-PLAN-2026-12-17.md requires Sir's approval before any ad spend.",
  "gate_evidence": "00-hq/status/money-loop.json",
  "legal": "Not legal advice: checked against Kalpa checks L1-L30 only. Lawyer read: none needed for these findings."
}
```
