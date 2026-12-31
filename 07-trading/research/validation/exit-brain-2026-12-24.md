# Exit brain: ML picks Akhil's rule (A) or v2.2 (B) per trade (A571, 24 Dec 2026)

Simulated test, not demo results. Script research/exit_brain.py, GitHub run 51588958042 (commit 51d15e6).
v1.8 entries 2016-2026, fixed $10K list sizes, OANDA 1-minute, $0.20/oz per new exit; "double costs" adds $0.20/oz.
Walk-forward: each year 2018-2026 predicted by a LightGBM model trained only on trades closed before 1 Jan of that year.
Two models tried (LightGBM picker, simple per-setup pick). One fixed setting, not tuned on test years.

| Walk-forward 2018-2026 (10,871 trades) | Profit | Double costs | Worst drop | Losing years | Profit->loss trades | Winners cut near zero |
|---|---|---|---|---|---|---|
| A Akhil rule alone | 2,045 | -1,782 | 2,333 | 5 | 53 | 823 |
| B v2.2 alone | 9,874 | 6,047 | 2,053 | 2 | 2,530 | 1 |
| ML brain picks A or B | 5,828 | 2,000 | 1,637 | 3 | 723 | 562 |
| Simple per-setup pick | 7,393 | 3,566 | 2,037 | 3 | 1,138 | 362 |
| Perfect hindsight (impossible) | 37,319 | 33,492 | 483 | 0 | 47 | 0 |

Brain beats B in 3 of 9 years; resampling the years, brain beats B in 4% of draws. Picks A on 71% of trades.
Fixed holdout 1 Jul 2024 - Dec 2026: A 1,566, B 5,666, brain 2,509, per-setup 4,642.
Verdict: the brain lands between the two rules. It does not beat v2.2 alone out of sample.
