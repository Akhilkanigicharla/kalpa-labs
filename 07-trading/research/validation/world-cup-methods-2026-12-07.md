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
