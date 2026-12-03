# A360: Drive-folder ideas tested on the final E8 bot (3 Dec 2026)

Source of the ideas: `research/drive-folder-review-2026-12-03.md`. None of those files has a licence, so only the
ideas were used. All code here was written from scratch (`research/drive_ideas.py`, `research/validation/drive_ideas_run.py`).

## Pass rule (written before any run)

A change is kept only if it passes ALL four:

- **(a) Out of sample:** profit in the walk-forward second half (calendar midpoint of the 2-year GC=F data) is higher
  than the baseline's second half, AND the worst day and the worst drop (peak-to-trough equity, full period) are not
  worse than the baseline's by more than 10%.
- **(b) 2x costs:** with every cost doubled (strategy cost $0.40 -> $0.80 round trip, extra $0.30 -> $0.60 per side,
  EA cost $0.40 -> $0.80), full-period profit is still higher than the baseline's at 2x costs.
- **(c) 21 years:** on XAU/USD 1h 2004-2025 (same harness as `long_history_test.py`), the variant's yearly profit is
  lower than the baseline's in at most 1/3 of the years.
- **(d) Nearby settings:** moving any one threshold by +-25% (integers rounded to the nearest whole number) never flips
  the result: every nearby setting must still beat the baseline's full-period profit on the 2-year data.

Engine and data: `final_e8.py` settings (`video_tweaks.KW` + `mix_risk 0.003`, `gap_budget 0.015`, news de-risk
windows), `ea_mix_scenarios.run` -> `ea_mix_backtest.portfolio`, cached GC=F 1h `/tmp/gc_h1_730d.parquet`.
Multiple testing: every variant run (main + nearby) is counted, and the deflated Sharpe ratio (same formula as
`quant_validate.dsr`) is reported for the best variant.

## Rules fixed before testing

1. **Marubozu trail** (exit overlay on the 7 live MSNR strategies; the EA+MSNR H1 strategy keeps its own TP1/BE/ATR
   trail). At the close of every bar from the entry bar on, if the trade is still open and the bar is a strong
   full-body candle in the trade's direction (body >= 80% of range, range >= 1.0 x ATR14 from bars up to that close)
   and price has covered >= 80% of the way from entry to target, the target is removed and the stop becomes
   max(stop, close - 1.0 x ATR14). From then on the stop ratchets the same way at every bar close. Every change takes
   effect from the NEXT bar. Inside each bar the stop is checked before the target. The time limit stays.
2. **H4 regime gate** (H1/H2 trades only; 4h trades untouched). Per H4 bar, from closed H4 bars only, stamped at the
   H4 close (open + 4h) and joined to each trade's entry time backward, so a trade never sees its own H4 bar.
   Pips converted to ATR units with the doc's implied H4 ATR of 80 pips (M15 ATR band midpoint ~20 pips x 4):
   2 pips = 0.025 ATR, 30 pips = 0.375 ATR. Direction: bull if EMA50 rising and close > EMA200, bear the mirror,
   else none. Score: +1 |EMA50 slope| > 0.025 ATR; +1 close on the right side of EMA200; +1 ATR14 > 1.1 x its 20-bar
   mean; +1 last two confirmed 2/2 fractal highs AND lows both rising (bull) / both falling (bear); -2 if they
   disagree (mixed); +1 <= 1 inside bar in the last 5; +1 last bar range >= ATR14 (activity proxy for "session
   volume"); -1 ATR14 below its 20-bar mean; -1 |close - EMA200| < 0.375 ATR. Clipped to 0..6. Keep a trade only if
   score >= 3 and direction = trade side.
3. **Two-sided swing sweep + rejection** (new H1 strategy, weight 0.5). Pivot = strictly lowest low (highest high)
   of bars i-5..i+5, usable from bar i+5. At bar t: swL = newest usable pivot low; long if min(low[t-5..t]) < swL,
   close > swL, close > open, (close - low)/range >= 0.5, and the last closed H4 bar's close >= H4 EMA50. Entry at
   open[t+1]. Stop = sweep low - 1.5 x ATR14; target = newest usable pivot high; skip if reward/risk < 1.5. Short is
   the mirror. One trade at a time, 48-bar time limit, stop checked before target, $0.40 round-trip cost.
4. **Combinations:** 1+2, 1+3, 2+3, 1+2+3.

Nearby (+-25%) settings: idea 1 body 0.6/1.0, range 0.75/1.25 ATR, progress 0.6/1.0, trail 0.75/1.25 ATR;
idea 2 score >= 2/4, slope 0.019/0.031 ATR, ATR ratio 0.825/1.375, EMA200 band 0.281/0.469 ATR;
idea 3 pivot 4/6 bars, stop 1.125/1.875 ATR, minimum reward/risk 1.125/1.875, rejection 0.375/0.625.

## Results

Data: GC=F 1h 2024-07-01 to 2026-11-20, OOS split 2025-09-10 (calendar midpoint). The rewritten simulator
reproduces the baseline trades exactly (checked in the run). Baseline = the final E8 numbers (2,201 trades, $8,696).
21 years: XAU/USD 1h 2004-06 to 2025-07, `btc_test` harness (R-based, 0.30% x weight), 22 calendar years.

| Variant | Profit 2y | Trades | Win % | Worst day | Worst drop | OOS (2nd half) | 2x costs | 21y profit | 21y years worse than base | a b c d | Keep |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baseline | $8,696 | 2,201 | 42.0 | -$174 | $503 | $3,329 | -$705 (hits $9,300 floor) | $130,371 (22/22 yrs +) | - | | |
| 1 Marubozu trail | $8,775 | 2,197 | 42.1 | -$174 | $438 | $3,391 | $4,381 | $130,457 | 11/22 | Y Y n n | No |
| 2 H4 regime gate | $3,144 | 638 | 45.0 | -$170 | $543 | $1,070 | $1,840 | $46,247 | 22/22 | n Y n n | No |
| 3 Swing sweep (w 0.5) | $8,681 | 2,203 | 42.0 | -$174 | $503 | $3,329 | -$708 | $130,121 | 15/22 | n n n n | No |
| 1+2 | $2,993 | 635 | 44.9 | -$170 | $631 | $1,039 | $1,696 | $45,769 | 22/22 | n Y n n | No |
| 1+3 | $8,741 | 2,199 | 42.1 | -$174 | $438 | $3,391 | -$701 | $130,206 | 13/22 | Y Y n n | No |
| 2+3 | $3,124 | 639 | 44.9 | -$170 | $558 | $1,070 | $1,819 | $45,968 | 22/22 | n Y n n | No |
| 1+2+3 | $2,978 | 636 | 44.8 | -$170 | $631 | $1,039 | $1,680 | $45,489 | 22/22 | n Y n n | No |

**Verdict: no variant passes all four rules. Nothing is added to the engine or the EA.**

- **1 Marubozu trail:** +$79 (+0.9%) on 2 years and a smaller worst drop ($438 vs $503), but it is worse than the
  baseline in 11 of 22 years (coin flip; +$86 over 21 years), and nearby settings flip it (range 0.75/1.25 ATR give
  $8,510/$8,484, body 1.0 never fires). Its 2x-cost "win" is mostly the baseline hitting the $9,300 floor; with the
  floor off (post-hoc check, not part of the rule) the gain at 2x costs is +$300 ($4,381 vs $4,081). Noise-sized.
- **2 H4 regime gate:** keeps 29% of trades, win rate +3 points, but profit falls 64% and the 21-year result is lower
  in every year. The gate throws away profitable trades.
- **3 Swing sweep:** 557 signals in 2 years, but the 1.5 x ATR stop beyond the sweep and the nearest-pivot target
  leave only 16 trades with reward/risk >= 1.5 (avg -0.01 R). It adds almost nothing and is slightly negative.
- **Multiple testing:** 31 runs (7 variants + 24 nearby). Deflated Sharpe: best variant (1) 0.991 vs baseline 0.990;
  the expected best-of-31 Sharpe from luck alone is 1.28 annualised. The tiny edge of idea 1 is within luck.

**Side finding (important):** with every cost doubled the final bot as configured hits its own $9,300 floor and stops
(-$705, worst drop $1,015). With the floor off it still makes $4,081 over 2 years. Real spreads should be measured on
the E8 account before going live (the existing $0.30/oz/side assumption carries the result).

Tests: `tests/test_drive_ideas.py` (7 tests: simulator identical to `src.smc.simulate` with the trail off, truncation
tests for the trail, the H4 regime, the H4 join and the sweep signals). Full suite `python3 -m pytest -q`: 401 passed.
Files: `reports/drive-ideas-test-2026-12-03.json`, `research/drive_ideas.py`, `research/validation/drive_ideas_run.py`.
