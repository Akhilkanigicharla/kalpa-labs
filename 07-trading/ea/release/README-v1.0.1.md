# Kalpa gold EA, release v1.0.1 (6 Dec 2026)

The final version: the EA and only the settings that passed every test from A394 to A430. The EA code is the same as v1.0;
v1.0.1 fixes the numbers (one engine for all of them) and adds two demo-check presets. Every file is listed with its
checksum in `MANIFEST-v1.0.1.txt`. Research only, not investment advice. Nothing here is a reason to buy a challenge.

## What it trades (gold, XAUUSD)

- **12h buy** (all sessions): the MSNR fresh_v long on the 12-hour chart, target 2R.
- **H4 trend breakout** (Asia and London only): close beyond the last 20 H4 bars, exit on a 10-bar break the other way.
- **News drift** (New York only): 125 minutes after a US jobs, CPI or Fed release, trade in the direction of the move if it was at least one hourly ATR(14); hold 24 hours. Release dates are built in to December 2027; after the last date the EA stops trading news on its own.

## The presets

| File | Use | Account | Risk | Sends orders |
|---|---|---|---|---|
| `E8_Pro_10K_brain.set` | E8 Pro $10K challenge and funded account | $10,000 | 0.30% a trade | no, log-only until armed |
| `E8_Pro_100K_brain.set` | E8 Pro $100K challenge and funded account | $100,000 | 0.50% a trade | no, log-only until armed |
| `Demo_E8_10K_check.set` | Demo account opened with $10,000: the E8 $10K preset, sending orders | $10,000 | 0.30% a trade | yes (demo only) |
| `Demo_E8_100K_check.set` | Demo account opened with $100,000: the E8 $100K preset, sending orders | $100,000 | 0.50% a trade | yes (demo only) |

The two demo-check presets are the E8 presets line for line except `inp_DryRun=false`. Run them on demo accounts opened
with exactly that balance, so the demo shows the same sizes, skips and guard rails the E8 account will.

## The numbers (one engine: trades replayed minute by minute, E8 daily profit cap, 2% open-risk cap, payouts)

- Backtest 2009-01-09 to 2026-11-27, spread $0.20: 1,240 trades, about 69 a year; +12.9R a year (+14.57R before 2018, +11.34R after); worst drop 16.6R; 15 of 18 years up; 2026 so far -0.8R.
- E8 $10K challenge (186 monthly starts, no time limit): at 0.30% 180 passed, 0 failed, 6 closed for 60 idle days, median 741 days to pass; at 0.50% 183 passed, 0 failed, median 516 days.
- E8 Pro $100K at 0.50%, 3 years, payout asked at 4% new profit (167 starts): 139 passed, 91 withdrew at least once, 5 lost with nothing withdrawn, 71 still waiting; mean paid to the trader $1,661, median $1,633; first payout a median 662 days after the start. Fee not counted.
- E8 Pro $10K at 0.30%, same test: 126 passed, 40 withdrew, 0 lost; mean paid $43. On $10K about half of the recent signals are too wide to place even 0.01 lot at 0.30%.
- 522 ideas were tried on this same data. Expect real results below these numbers.

## Why earlier reports showed other numbers for the same bot

| Where | Shown | Why it differs |
|---|---|---|
| A419/A420 (5 Dec) | +13.2R a year | trade list as first simulated; years counted 2009-2026 including the part year 2009 |
| A422 (6 Dec) | $1,696 mean paid on $100K | no open-risk cap in the simulator; trade list as first simulated |
| A426, A429 (6 Dec) | $1,433 mean paid on $100K | starts only from 2012 (the ML needed two years of trades to learn from) |
| A430 (6 Dec) | $1,661 mean paid on $100K | same engine as the final numbers; this file is that run, saved once |

## What was tested and left out

| Tried | Why it is not in v1.0.1 |
|---|---|
| H1, M30, M15, M5 rules (A420) | on E8 rules 110 of 186 challenges passed and 76 failed at 0.50% |
| ML layer v1 and v2: LightGBM, XGBoost, ExtraTrees, Chronos-2 (A426, A429) | real but small skill; the best paid $1,846 against $1,433 but lost 25 of 143 funded accounts against 5 |
| Trailing stops, breakeven, half off (A430) | none paid more; letting the 12h buy trail made +16.1R a year but lost 60 funded accounts under the daily profit cap |
| Earned size, ADX gate, cushion sizing (A421); 60-70% win-rate versions; price forecasters | paid less or lost money after spread |

## Code checked against the simulator (A431)

News timing (pre close 5 minutes before, post close 120 minutes after, entry at +125), the ATR used for the news move and
stop, the 24-hour hold (wall clock, so a Friday trade closes at Monday's first price), lot sizing with the 0.01-lot rule
(skip if 0.01 lot risks more than 1.5 x the budget), the 2% open-risk cap: the EA source matches the simulator. The Donchian
and trend rules have line-for-line tests (`tests/test_ea_donchian.py`, `tests/test_all_tf_brain.py`).

## Road to an E8 account

1. Compile 0 errors: done in GitHub Actions on every EA change.
2. E8 replay with no failed challenge: done (above).
3. Average R above zero before and after 2018 and in the last two years: done; 2026 alone is below zero so far.
4. **Two weeks of `Demo_E8_10K_check.set` (or the $100K one) on a demo opened with that balance, every trade matching the simulator: not done.** Send the MT5 History.
5. Only then: the matching E8 preset with `inp_DryRun` changed by Akhil. Buying a challenge and arming are his decisions.

## Install (on the server, by Akhil)

`sudo PRESET=Demo_E8_10K_check.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v1.0.1.zip`. Full steps: `07-trading/ea/cloud/README.md`. Akhil types the MT5 password himself; it is never stored in this repository.

## Safety built in

Day loss stop below the firm's daily limit and a cap on the day's closed loss; a 2% daily profit cap; the firm's overall
loss limit in the settings; a guard around the broker's daily rollover; no new entries 120 minutes either side of big US
news (the news drift enters 125 minutes after); from Friday 22:00 server time pending orders are cancelled, open risk is cut
and no new trades start; at most 2% of equity at risk in open trades; a lot cap; log-only mode. No martingale and no grid.

## Undo

Remove the EA from the chart, or set `inp_DryRun=true` and restart it: no new orders are sent. Earlier versions stay in the
repository history; `git log -- 07-trading/ea` lists every change.
