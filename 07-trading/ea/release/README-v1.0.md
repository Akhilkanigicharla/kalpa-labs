# Kalpa gold EA, release v1.0 (6 Dec 2026)

One final version: the EA and only the settings that passed every test from A394 to A426. Built from the repository's
own reports by `make_release.py`; every file is listed with its checksum in `MANIFEST-v1.0.txt`.
Research only, not investment advice. Nothing here is a reason to buy a challenge or put in real money.

## What it trades (gold, XAUUSD)

- **12h buy** (all sessions): the MSNR fresh_v long on the 12-hour chart, target 2R.
- **H4 trend breakout** (Asia and London only): close beyond the last 20 H4 bars, exit on a 10-bar break the other way.
- **News drift** (New York only): 125 minutes after a US jobs, CPI or Fed release, trade in the direction of the move if it was at least one daily ATR; hold 24 hours. The release dates are built in to December 2027; after the last date the EA stops trading news on its own.

## What was tested and left out, and why

| Tried | Result | Why it is not in v1.0 |
|---|---|---|
| H1, M30, M15, M5 rules (A420) | more R a year | on E8 rules 110 of 186 challenges passed and 76 failed at 0.50% |
| Earned size, ADX gate, cushion sizing (A421) | small gain on the old simulator | paid less once the daily profit cap was modelled (A422) |
| ML layer: LightGBM + Chronos-2 (A426) | real but small skill | best version paid $1,550 against $1,433 but lost 63 of 143 funded accounts against 5 |
| 60%, 67%, 70% win-rate versions, 19-strategy brain, price forecasters | lose money after spread | see A394-A410 |

## The presets in this release

| File | Use | Account | Risk |
|---|---|---|---|
| `E8_Pro_10K_brain.set` | E8 Pro $10K challenge and funded account, log-only until armed | $10,000 | 0.30% a trade |
| `E8_Pro_100K_brain.set` | E8 Pro $100K challenge and funded account, log-only until armed | $100,000 | 0.50% a trade |
| `Demo_SessionBrain_10K.set` | Demo account $10K: the two-week check against the simulator | $10,000 | 0.01 lot |

The two E8 presets have `inp_DryRun=true`: they log every decision and send no order. Arming one is Akhil's decision
alone, and only after the demo check below matches the simulator.

## Numbers (backtest and simulation, March 2009 to 4 December 2026, spread $0.20)

- 1,240 trades, about 69 a year; +13.2R a year; worst drop 16.6R; 15 of 18 years up; 2026 so far -0.8R.
- E8 challenge only (186 monthly starts, daily profit cap modelled): at 0.30% 180 passed, 0 failed, 6 closed for 60 idle days; at 0.50% 183 passed, 0 failed.
- E8 Pro $100K at 0.50%, 3 years, payout asked at 4% new profit (167 starts): 139 passed, 92 withdrew at least once, 5 lost with nothing withdrawn; mean paid to the trader $1,696, median $1,642; first payout a median 652 days after the start. Fee not counted.
- E8 Pro $10K at 0.30%, same test: 40 of 167 withdrew within 3 years, mean paid $42. On $10K at 0.30%, about half of the 2025-26 signals (68 of 132; the H4 breakout only 29%) had stops too wide to place even 0.01 lot, so the EA skipped them.
- 513 ideas were tried on this same data. Expect real results below these numbers.

## Before any real money (all four needed: three done, one not)

1. The EA compiles with 0 errors (done in GitHub Actions on every change to the EA).
2. The E8 replay passes (done: numbers above).
3. Average R above zero in both halves of the data and in the last two years (done; 2026 alone is below zero so far).
4. **Two weeks on a demo account whose trades match the simulator (not done).** Run `Demo_SessionBrain_10K.set`, then send the MT5 History screenshot.

## Install (on the server, by Akhil)

`sudo PRESET=E8_Pro_10K_brain.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v1.0.zip` (or another preset from the table). Full steps: `07-trading/ea/cloud/README.md`. Akhil types the MT5 password himself; it is never stored in this repository.

## Safety built in

Day loss stop below the firm's daily limit and a cap on the day's closed loss; a 2% daily profit cap on the E8 presets;
the firm's overall loss limit in the settings; a guard around the broker's daily rollover; no new entries 120 minutes either
side of big US news (the news drift enters 125 minutes after); from Friday 22:00 server time pending orders are cancelled,
open risk is cut and no new trades start; a lot cap; log-only mode. No martingale and no grid.

## Undo

Remove the EA from the chart, or set `inp_DryRun=true` and restart it: no new orders are sent. Earlier zips stay in the
repository history; `git log -- 07-trading/ea` lists every change.
