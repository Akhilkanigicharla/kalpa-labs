# OW-first-mkt-ads · Paid ads manager (Marketing): If we ever spent ₹1,000 on ads, where it should go and why

_Agent: Kalpa · model openai/gpt-oss-20b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-30T06:21:37Z · status: waits for the free editor (closer.py)_

{
  "plan": [
    {
      "product": "Map Story",
      "allocation": "₹300",
      "verified": false
    },
    {
      "product": "Chart Story",
      "allocation": "₹300",
      "verified": false
    },
    {
      "product": "Exam Kits",
      "allocation": "₹200",
      "verified": false
    },
    {
      "product": "Photo Studio",
      "allocation": "₹200",
      "verified": false
    }
  ],
  "stop_rule": "Stop if spend exceeds ₹1,000 or ROAS falls below 1.5",
  "cost_choice": "₹1,000",
  "verdict": "go",
  "reason": "money-loop.json shows a ₹1,000 cap; reach plan recommends prioritising Map and Chart Story; no blockers in the queue; all products are open for promotion",
  "gate_evidence": [
    "00-hq/status/money-loop.json",
    "00-hq/marketing/REACH-PLAN-2026-12-17.md"
  ],
  "checked_by": "mkt-gate",
  "target": "marketing",
  "product": "All open products",
  "legal_disclaimer": "Not legal advice: checked against Kalpa checks L1-L30 only.",
  "lawyer_read": "none needed for these findings"
}
