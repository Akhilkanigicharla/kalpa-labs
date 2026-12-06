# A433: World Cup Trading Championship methods on gold (rules written before any result)

Akhil, 6 Dec 2026 (23:59): "Use robins worldcup winner methods and enhance ml and brain". Research only, not investment advice.

## 0. Rules (pushed before any of these is simulated)

**Whose methods (sources read 6-7 Dec 2026):**
- **Larry Williams** (1987 winner): the volatility breakout. Buy when price rises above the day's open plus a fraction k of the previous day's range, sell when it falls below the open minus k x that range; k = 0.5 is the common default; exit with his "bailout", the first profitable open. (TradingView and LuxAlgo write-ups of Williams' rule; Williams' bailout described in a TradingView guide.)
- **Andrea Unger** (winner 2008, 2009, 2010, 2012): starts from simple breakout or reversal ideas such as buying a break of yesterday's high; checks that the average trade clearly beats costs before adding size. (Algorithmic Advantage podcast notes.)
- **Kevin Davey** (top-two three years running): one-shot walk-forward (no re-tuning after seeing results), then Monte Carlo on the trade list to measure risk, then live incubation. (Interactive Brokers / Algo Advantage notes; his book.) This repository already works one-shot with rules pushed first; the Monte Carlo is added below.

**Strategies (fixed now, no tuning; trials 523 and 524):**
1. *Williams volatility breakout (daily, server day):* range = previous server day's high - low. Long trigger = day open + 0.5 x range; short trigger = day open - 0.5 x range. Entry at the open of the minute after the first M1 bar that trades through a trigger; at most one trade a day. Stop 0.5 x range from the entry (at least $1.50). Exit: the first server-day open at which the trade is in profit (bailout), or the open of the 6th day after entry.
2. *Unger yesterday's-extreme breakout (daily):* long when price trades above the previous server day's high, short below its low; entry at the open of the next minute; at most one trade a day; stop 0.5 x previous day's range (at least $1.50); exit at 23:45 server time the same day.

Both use the brain's gates (no entry 23:50-00:20, 120 minutes around big US news, after the M15 spike rule, weekend), spread $0.20, one trade at a time per strategy (the market-order simulator of A408).

**Pass rule, step 1 (A401, unchanged):** at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread ($0.40).
**Step 2, only for a strategy that passes step 1:** release v1.0.1 plus that strategy at full weight, on the final simulator (E8 rules, 2% open-risk cap, starts monthly Jan 2010 to Nov 2023, 3 years, payout at 4%): more mean paid on $100K at 0.50% than v1.0.1 ($1,661) with lost at or below 10%, and no more lost accounts on $10K at 0.30% than v1.0.1 (0). Counts as one more trial each.

**Davey's Monte Carlo (not a trial):** v1.0.1's 1,240 trade results resampled 10,000 times (random order, with replacement) through a $10K E8 challenge at 0.30% and 0.50%: share that pass, fail, or are still open after 3 years. It tells how much of the replay's "0 failed" rests on the actual order of history.

**What ships:** a strategy that passes both steps goes into the EA (off by default, a line-for-line test), compile green, release v1.1 with the E8 presets switched on for it, still log-only. Otherwise v1.0.1 stays.

## 1. Results (run 7 Dec 2026; section 0 pushed first in `43f71a4`)

**Short answer: Larry Williams' volatility breakout, as published with its default setting, works on gold: +0.099R a trade, 51% winners, about 2.4 trades a week, positive before and after 2018, in the last two years and at doubled spread. Added to release v1.0.1 it doubles the R a year (+25.4R against +12.9R) and on $10K at 0.30% it paid 8 times as much ($360 against $43 mean) with no account lost. But at the pre-set test risk for $100K (0.50%) it lost 49 of 167 accounts, over the 10% limit, so by the rule it does not ship to the E8 presets. It goes into demo incubation (Davey's last step) instead.**

### 1a. Step 1: each method on its own (market-order simulator, gates, $0.20 spread)

| Method | Trades | A week | Wins | Avg R | Before / after 2018 | Last two years | At $0.40 spread | Pass |
|---|---|---|---|---|---|---|---|---|
| Williams volatility breakout | 2,264 | 2.4 | 51% | +0.099 | +0.098 / +0.100 | +0.159 | +0.074 | yes |
| Unger yesterday's-extreme breakout | 2,861 | 3.1 | 42% | +0.056 | +0.041 / +0.070 | +0.084 | +0.028 | yes |

### 1b. Step 2: added to v1.0.1 (final simulator; passed / withdrew / lost with nothing; 167 starts 2010-2023, 3 years)

| Brain | Trades a year | R a year | Worst drop | 2026 | $100K 0.50% | Mean paid | $10K 0.30% | Mean paid |
|---|---|---|---|---|---|---|---|---|
| v1.0.1 | 69 | +12.9R | 16.6R | -0.8R | 139 / 91 / 5 | $1,661 | 126 / 40 / 0 | $43 |
| v1.0.1 + Williams volatility breakout | 196 | +25.4R | 28.0R | +25.2R | 142 / 117 / 49 | $3,476 | 152 / 132 / 0 | $360 |
| v1.0.1 + Unger yesterday's-extreme breakout | 229 | +21.8R | 29.3R | +14.8R | 120 / 95 / 65 | $2,043 | 144 / 116 / 0 | $246 |

Neither passes: both lose far more than 10% of the $100K accounts at 0.50% risk (49 and 65 of 167). Unger's breakout is weaker on every line.

### 1c. Looked at after step 2 (not a pass test, chosen after seeing the results)

The $100K test risk (0.50%) was carried over from A422, where it was picked for the slower v1.0 brain. With Williams the bot trades three times as often, so the same risk is effectively three times more aggressive. The other two risk levels:

| Brain and account | passed / withdrew / lost / waiting | Mean paid | Median days to pass | Median days to first payout |
|---|---|---|---|---|
| v1.0.1 | $100K 0.3% | 133 / 56 / 0 / 111 | $771 | 606 | 852 |
| v1.0.1 | $10K 0.5% | 137 / 84 / 0 / 83 | $145 | 483 | 691 |
| v1.0.1 + Williams | $100K 0.3% | 157 / 141 / 0 / 26 | $4,241 | 390 | 600 |
| v1.0.1 + Williams | $10K 0.5% | 145 / 129 / 37 / 1 | $457 | 269 | 432 |
| Williams alone | $100K 0.3% | 110 / 82 / 0 / 85 | $1,181 | 647 | 716 |
| Williams alone | $10K 0.5% | 115 / 94 / 2 / 71 | $233 | 538 | 652 |

- v1.0.1 + Williams at 0.30% on $100K: 157 passed, 141 withdrew, 0 lost, mean $4,241 against v1.0.1's $1,661 (its best setting). This is the strongest result in this repository so far, and it was found by looking: it needs confirmation that does not come from this data.
- What speaks for it: the rule is Williams' published rule with its default k = 0.5, written down before it was ever run here, not tuned on this data; it is positive on buys and sells separately and in every period.

### 1d. Davey's Monte Carlo on v1.0.1 (10,000 reshuffles of its trades, $10K challenge from 2010, 3 years)
- 0.30%: pass 54.3%, fail 0.23%, still open after 3 years 45.5%.
- 0.50%: pass 70.6%, fail 5.7%, still open 23.7%.
- So the replay's "0 failed" depends partly on the actual order of history: with the same trades in a random order, about 1 in 18 challenges fails at 0.50% (1 in 430 at 0.30%).

### 1e. What happens next
- E8 presets unchanged (rule not met).
- A434: Williams' breakout goes into the EA (off by default, line-for-line test, compile) and into a demo preset at 0.30% for incubation. If two to four demo weeks match the simulator, a new pre-registered E8 test at 0.30% decides whether it reaches an E8 preset.

### 1f. Limits
- 526 trials to date (2 methods + 2 step-2 tests). The risk levels in 1c were chosen after seeing step 2. Same gold data as everything else.

Run again: `cd 07-trading && python3 research/world_cup.py /tmp/gold_m1_stitched_srv.parquet` (about 20 minutes with the Monte Carlo). Research only, not investment advice.
