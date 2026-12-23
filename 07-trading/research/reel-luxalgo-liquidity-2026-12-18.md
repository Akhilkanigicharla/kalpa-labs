# Reel check: "Top 5 free liquidity indicators on TradingView", all by LuxAlgo (19 Dec 2026 IST)

Research note only, not investment advice. The gold bot, its server, presets and EA are unchanged. No code copied.

## What the reel is
Facebook reel sent by Akhil (18 Dec, 23:53 IST), page "Technical Trading", public, about 40 s. Opened logged out in the
cloud browser; caption, Facebook's own summary and the frames read (a login pop-up covered the last frames on two
loops, so the #1 detail and the end grid were read from the caption and summary). No links, repos or offers in it.

Its example: Nasdaq futures, 5 min, "Wed Dec 9", FOMC 2 PM ET. Price dipped under the overnight low, took the stops and
closed back above, then rallied. All five indicators are put on that same move, counted down:

| # | Indicator (reel) | What the reel shows | Boosts on the frame |
|---|---|---|---|
| 5 | Liquidity Delta Profiler | swing zones with a volume "health" % | 12.7K |
| 4 | Liquidity Pools | a level only after two touches | 20.4K |
| 3 | Liquidity Sweeps | wick below + close back above = sweep box | 25.1K |
| 2 | Buyside & Sellside Liquidity | marks the low as sell-side liquidity | 31.8K |
| 1 | Liquidity Swings | swing lows as zones + volume traded there | not read (pop-up) |

The reel's own end line: the indicators do not predict the turn, they show where stops were.

## Checked at the source (18 Dec 2026)
| Claim | Found | Verdict |
|---|---|---|
| All five by LuxAlgo | TradingView pages for Liquidity Swings (`1S2VOnJP`), Liquidity Sweeps (`JRqryeJ5`), Liquidity Delta Profiler (`irBBNoEe`) by LuxAlgo; LuxAlgo's own library page for Buyside & Sellside Liquidity ("Original indicator, built in-house"). Liquidity Pools: seen on the reel frame with the LuxAlgo badge; its own page not found in two searches | true for 4, frame-only for 1 |
| Free, open source | Pages show source code; LuxAlgo library: "Free to use" | true |
| Licence | luxalgo.com/library/license: "All indicators published by LuxAlgo are licensed under CC BY-NC-SA 4.0" (non-commercial, share-alike). Same note already in `drive-folder-review-2026-12-03.md` line 77 | **not for any Kalpa product** |
| "Most popular" | TradingView today: Swings ~43.2K boosts, Sweeps ~25.2K, Delta Profiler ~12.4K (page snapshots, may lag) | roughly true |
| Real-time use | Liquidity Swings page: "not real-time … swing points are confirmed after Pivot Lookback bars … displayed retrospectively". ProEA code read of Liquidity Sweeps: decides on the live candle, no alerts | chart reading only, not a signal |

## Against what Kalpa already has
Every rule these indicators draw has already been tested on gold here, with costs and out-of-sample halves:

| Reel item | Kalpa test | Result |
|---|---|---|
| Sweep of a swing low, close back above (#3, #1) | A314 / `msnr-gold-robust-2026-11-21.md` | nothing usable |
| Two-touch pool, then sweep (#4) | equal-low sweep in the same study | nothing usable |
| Sweep + rejection, both sides | `validation/drive-ideas-test-2026-12-03.md` (swing sweep) and ICT Sweep EA (`drive-bots-standalone`) | fails (-0.15R over 21 years) |
| Sweep + CHoCH (+0.618 entry) | `reel-ote-2026-12-17.md` T0046-48 | fails (-0.010R, -0.047R, -0.007R) |
| Sweep of yesterday's low (PDL) | `validation/three-candle-2026-12-09.md` | fails (-0.055R) |
| Sweep of the Asian high at the open | `validation/asia-eq-2026-12-10.md` | fails (-0.158R) |
| Sell/buy-side pools as levels (#2) | EA `Intelligence/CLiquidityEngine.mqh` already tracks PDH/PDL, Asian H/L, equal H/L, round numbers and a sweep state machine (observations only) | in use as context |
| Volume / delta inside the zone (#5, #1) | not used: the bot trades XAUUSD on MT5, where volume is tick count, not real buy/sell delta | not applicable |
| Fed-day stop run | the bot's 120-minute news guard (T0050-55 replay: +$1,410 profit for +$375 drawdown vs none) | already handled by standing aside |

## Verdict
Nothing to add to the bot or any product. The five are free chart drawings, licensed non-commercial, and the trading
rules behind them have failed on gold in six earlier tests. Useful only as a personal chart view on TradingView, and
the reel itself says they mark where stops sat, not where price turns. No new trial run, so the trial count is
unchanged.
