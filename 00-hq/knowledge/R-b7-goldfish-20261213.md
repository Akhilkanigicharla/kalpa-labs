# R-b7-goldfish-20261213 · Weekly goldfish review of the trading PLAN.md (risk rules first)

_Agent: Goldfish · model nvidia/nemotron-3-ultra-550b-a55b:free · Vigil: PASS (openai/gpt-oss-120b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-12T18:57:04Z · status: needs Akhil/Claude review_

# Goldfish Review — 07-trading/PLAN.md (Risk Rules First)

**Scope:** Cold read of the provided file. Only the text shown exists for this review.

---

## Gaps (max 7)

| # | Section / Line Ref | Gap | One-Line Fix |
|---|-------------------|-----|--------------|
| 1 | §1 Verdict, para 3 | No per-trade stop-loss rule stated | Add: "Every live order carries a hard stop at ≤ 1.5% of entry price; no exceptions." |
| 2 | §1 Verdict, para 3 | No daily loss cap defined | Add: "Daily realised loss cap = 2% of allocated live capital; breach halts all new orders that day." |
| 3 | §1 Verdict, para 3 | "90 days paper" has no pass/fail criteria | Add: "Paper graduates only if: ≥ 30 trades, net R ≥ 0.5, max drawdown ≤ 5%, and PBO < 0.5." |
| 4 | §2a Venues table | Position sizing absent for any venue | Add: "Risk per trade = 1% of current equity; size = risk ÷ stop distance; round down to lot." |
| 5 | §2b Tax table (cut-off) | Max portfolio drawdown not defined | Add: "Live micro pauses at 10% peak-to-trough drawdown; review before restart." |
| 6 | §1 Verdict, "gate that says no" | No consecutive-loss circuit breaker | Add: "3 losing days in a row → 48-hour mandatory pause; 5 losing trades in a row → reduce size 50%." |
| 7 | §2a Venues, Crypto/F&O rows | Re-entry rules after pause missing | Add: "Restart only after root-cause note logged and gate checklist re-passed." |

---

**Note:** The file ends mid-table (§2b). If later sections contain risk rules, they were not in the provided text and remain **UNVERIFIED**.
