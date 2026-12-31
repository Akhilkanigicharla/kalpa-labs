# Entry brain: models trained on winning trades (A572, 24 Dec 2026)

Simulated test, not demo results. Script research/entry_brain.py, GitHub run 51590582211 (commit d122ada).
v1.8 entries 2016-2026, exits by v2.2, fixed $10K list sizes, OANDA 1-minute, $0.20/oz per exit ("double costs" +$0.20/oz).
Features known at entry only; leakage check recounts each trade's "past" stats from trades closed before it opened.
Walk-forward 2018-2026, each year from a model trained on trades closed before 1 Jan of that year.

| Walk-forward 2018-2026 | Trades taken | Profit | Double costs | Worst drop | Losing years | Win rate | Skipped trades would have made |
|---|---|---|---|---|---|---|---|
| v2.2 alone | 10,871 | 9,874 | 6,047 | 2,053 | 2 | 39.4% | - |
| 1 Winners-only model (Akhil) | 5,241 | 6,249 | 4,177 | 1,221 | 3 | 39.8% | 3,625 (2,200 winners, 3,430 losers) |
| 2 Winners+losers model (Claude) | 3,084 | 4,370 | 3,120 | 1,148 | 2 | 41.0% | 5,504 (3,021 winners, 4,766 losers) |

Model 1 beats v2.2 in 2 of 9 years (bootstrap 4%); model 2 in 3 of 9 (6%).
Holdout 1 Jul 2024 - Dec 2026: v2.2 5,666; model 1 4,540 (1,322 of 2,294 trades); model 2 1,503 (328 trades).
Verdict: neither model picks winners well enough to beat taking every trade. Not ready for real money.
