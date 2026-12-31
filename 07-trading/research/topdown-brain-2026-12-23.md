# A552 Top-down check (4H direction, 1H liquidity, 15M setup, 5M confirmation) added to the gold ML brain (23 Dec 2026)

Research only, not investment advice. The demo bot, its server, presets and EA are unchanged. A switch waits for
Akhil's yes after he has seen the numbers.

Akhil, 23 Dec 2026 12:31 IST: "Use this add as additional to ml brain", with a screenshot of an Instagram reel
(chartingtogether, caption "Zoom out before you get chopped up"): *Before you enter a trade: 4H, what's the direction?
1H, where is liquidity? 15M, where is my setup? 5M, what's my confirmation? If you're looking for all four on the
1-minute chart, we need to talk.* No tool, repo or indicator is shown; the usable part is the checklist itself.

## 1. How traders turn the checklist into rules (sources checked 23 Dec 2026)

| Step | Rule used here | Sources that agree |
|---|---|---|
| Swings | fractal: a high above the 2 bars before it and not below the 2 after; known only after the 2nd bar after it closes | MQL5 blog "How to read Liquidity Sweep Zones" (fractal with N bars each side, "confirmed only after N more candles close"); LuxAlgo Liquidity Swings page (pivots confirmed after the lookback, "not real-time", noted in reel-luxalgo-liquidity-2026-12-18.md); TradingView education "Multi-timeframe analysis" |
| 4H direction | break-of-structure state: up after a close above the last confirmed swing high, down after a close below the last confirmed swing low; plus side of EMA50 | tradingstrategyguides.com "Day 10: Multi-timeframe analysis ICT & SMC" (higher highs/lows vs "a series of bearish BOS events" set the bias); TradingView "Top Down Analysis: the correct approach" idea; quantifiedstrategies.com "Multi-timeframe analysis and strategy" (trend filter on a slower frame) |
| 1H liquidity | untaken swing highs/lows (resting stops) and the previous day's high/low; distance to the nearest one ahead (target room) and behind; a sweep = a bar trades past a swing and closes back | MQL5 blog above ("a later candle's wick goes beyond the level, then a candle closes back"); TradingView "What is a liquidity sweep"; tradingstrategyguides (BSL/SSL targets, PDH/PDL) |
| 15M setup | entry inside or near an unfilled in-direction fair value gap (3-bar gap, at least 0.25 ATR); entry in the discount half of the last 32 bars' range for a buy | MQL5 blog (three candles, first and third do not overlap, gaps under 0.5 x average range ignored, valid until a close through it); TradingView education "Fair value gap"; tradingstrategyguides (POI = FVG/OB in discount/premium) |
| 5M confirmation | a close beyond the last confirmed 5M swing in the trade's direction (break of structure) in the last 6 bars, or an engulfing bar | tradingstrategyguides ("a CHoCH showing the retracement is ending, plus a displacement candle"); TradingView BOS/CHoCH ideas |

What the evidence does NOT say: none of these sources gives a costed, out-of-sample test showing the checklist adds
profit. Quantified Strategies' multi-timeframe example has no run without the filters, and the author says
multi-timeframe analysis "is not a standalone edge". Kalpa's own earlier tests of similar recipes as stand-alone bots
on gold all failed after costs (A502 reel sniper 1H/15M/5M, T0059-T0064; A467 valid FVG; ICT sweep EA). So here the
checklist is tested the way Akhil asked: as extra inputs and filters on the bot that already makes money.

## 2. Rules fixed before the run (trials.csv T0072-T0079)

Inputs (research/topdown_features.py, all read at the entry minute from bars that had already closed):
td_h4_bos, td_h4_ema, td_liq_room, td_liq_risk, td_sweep, td_m15_fvg, td_m15_pos, td_m5_bos, td_m5_engulf, td_score.
`tests/test_topdown_features.py` cuts the prices at each entry and checks every value is unchanged (no lookahead).

Versions, all on v1.9's trade list with the same data (OANDA gold 1-minute, 2009 to Dec 2026), costs (0.20 spread +
0.20 stress = double costs) and fixed $10K account as the v1.8/v1.9 comparison (A516-A519):
- a: v1.9 as it runs on the demo.
- b1 / c1: skip brain (A517 M1, LightGBM predicts R after double costs, skip below -0.10 R) without / with the 10 inputs.
- b2 / c2: sizing brain (A516, LightGBM score sets size 0.5x-1.5x) without / with the 10 inputs.
- d1: only trades that go with the 4H direction. d2: only trades with all four steps true. d3: lowest score kept,
  picked each quarter on earlier trades.

Walk-forward: every model and cut is refitted each quarter from 2017 on trades closed before the quarter minus a 5-day
embargo; 2017 to Dec 2026 is all out of sample. Win rule: more profit at double costs than v1.9 over 2017 to Dec 2026,
worst drop not bigger, better in at least 2 of the 3 blocks (2017-2020, 2021-2024, 2025 to Dec 2026), and the luck test
passes (5 label shuffles: at most 1 reaches the real profit; 20 random skips of the same size: at most 4 do).
research/verify_ml.py recomputes the headline numbers from the saved trade list.

Code: research/topdown_features.py, research/topdown_brain.py; run by .github/workflows/topdown-brain-replay.yml.

## 3. Results (run 51272656206, data 1 Jan 2009 to 11 Dec 2026; reports/topdown-brain-2026-12-23.json; verify_ml.py PASS, 200 checks)

2017 to Dec 2026, all out of sample, fixed $10K, double costs. The v1.9 line reproduces A519 exactly ($9,498, drop $2,987).

| Version | Trades | Win | Profit (2x cost) | PF (2x cost) | Worst drop | 2017-20 | 2021-24 | 2025-Dec 26 | Luck test |
|---|---|---|---|---|---|---|---|---|---|
| a v1.9 (demo now) | 11,712 | 24.9% | $9,498 | 1.12 | $2,987 | $1,918 | $3,358 | $4,223 | - |
| b1 skip brain, old inputs | 3,756 | 35.5% | $4,915 | 1.14 | $2,102 | $3,251 | -$354 | $2,018 | 0/20 random |
| c1 skip brain + top-down | 3,812 | 35.4% | $4,632 | 1.13 | $2,337 | $2,761 | -$622 | $2,494 | 0/5 shuffles |
| b2 sizing brain, old inputs | 11,485 | 25.5% | $9,273 | 1.10 | $3,445 | $2,847 | $1,852 | $4,574 | - |
| c2 sizing brain + top-down | 11,483 | 25.5% | $8,138 | 1.09 | $3,433 | $2,360 | $1,638 | $4,140 | 2/5 shuffles (fails) |
| d1 4H direction filter | 10,008 | 23.0% | $9,008 | 1.15 | $2,412 | $2,348 | $1,405 | $5,254 | 2/20 random |
| d2 all four steps | 529 | 24.2% | $1,213 | 1.39 | $251 | -$8 | $443 | $778 | 2/20 random |
| d3 score cut, walk-forward | 7,776 | 22.9% | $6,745 | 1.13 | $2,468 | $810 | $1,934 | $4,002 | 11/20 random (fails) |

No version passes the win rule. Adding the top-down inputs made both ML brains worse than the same brain without them
(skip $4,632 vs $4,915; sizing $8,138 vs $9,273): the brain already has H1/H4/D1 RSI, EMA slope, D1 EMA50 side, the
20-day trend and distance to the 20-day high/low, so the new inputs mostly repeat what it knows and add noise.
The 4H direction filter (d1) cut the worst drop by $575 and raised PF to 1.15, but gave up $490 and lost $1,953 in
2021-2024. Taking only trades with all four steps (d2) leaves 0.2 trades a day.

What each step says about v1.9's own trade list (2017 to Dec 2026, before the account's size and risk rails; average R after double costs, trades in brackets):

| Step | Yes | No |
|---|---|---|
| 4H break-of-structure direction with the trade | +0.067 (10,993) | +0.147 (1,795) |
| 4H EMA50 side with the trade | +0.108 (10,700) | -0.074 (2,088) |
| 1H room to untaken liquidity >= 1 H1 ATR | +0.108 (10,410) | -0.054 (2,378) |
| opposite-side sweep in the last 4 H1 bars | +0.228 (2,076) | +0.049 (10,712) |
| inside a 15M fair value gap | +0.179 (915) | +0.070 (11,873) |
| 15M discount side for a buy / premium for a sell | +0.147 (5,673) | +0.022 (7,115) |
| 5M break of structure | +0.057 (6,111) | +0.097 (6,677) |
| 5M engulfing | +0.093 (479) | +0.077 (12,309) |
| score 0 / 1 / 2 / 3 / 4 | -0.000 / -0.032 / +0.006 / +0.112 / +0.165 | trades 45 / 721 / 3,395 / 8,021 / 606 |

So the checklist's ideas do line up with better trades (higher score, better average), but v1.9 already takes mostly
score-3 trades, and dropping the weaker ones also drops winners and frees room the account rails then fill with
average trades. The 4H break-of-structure direction pointed the wrong way (trades against it did better), while the
4H EMA50 side and the 1H liquidity room pointed the right way; those two were tested next.

## 4. Follow-up A552b, written after section 3's tables and before its own run (trials T0080-T0082)

Two pieces of the check split v1.9's trades clearly in the first run: trades against the 4H EMA50 and trades with less
than 1 H1 ATR of room to the next untaken liquidity both averaged below 0 R after double costs. Because they were
picked after looking, they are tested only as walk-forward switches (research/topdown_followup.py): each quarter the
filter is turned on for the next quarter only if, on earlier v1.9 trades, the trades it would drop numbered at least 100
and averaged below 0 R. e1 = 4H EMA50 switch, e2 = liquidity-room switch, e3 = both. Stricter win rule: more profit
than v1.9 at double costs, worst drop not bigger, better in ALL three blocks, and at most 2 of 20 random skips of the
same size reach its profit.

## 5. Follow-up results (run 51274214710; reports/topdown-followup-2026-12-23.json; verify_ml.py PASS)

| Version | Trades | Win | Profit (2x cost) | PF (2x cost) | Worst drop | 2017-20 | 2021-24 | 2025-Dec 26 | Last 12 m | Random skips at least as good |
|---|---|---|---|---|---|---|---|---|---|---|
| a v1.9 | 11,712 | 24.9% | $9,498 | 1.12 | $2,987 | $1,918 | $3,358 | $4,223 | $3,384 | - |
| e1 4H EMA50 switch | 10,095 | 24.4% | $9,959 | 1.15 | $3,484 | $815 | $3,461 | $5,684 | $3,921 | 0/20 |
| e2 liquidity-room switch | 9,603 | 23.0% | $8,025 | 1.13 | $2,304 | $2,290 | $2,424 | $3,310 | $2,861 | 11/20 |
| e3 both | 8,187 | 22.7% | $8,613 | 1.17 | $2,868 | $1,085 | $3,111 | $4,417 | $3,425 | 2/20 |

None passes the stricter rule. e1 (skip trades against the 4H EMA50 when that has been losing) earned $461 more and no
random skip of the same size matched it, but it lost $1,103 in 2017-2020, raised the worst drop by $497 and cut green
days from 38.5% to 35.0%. Its edge is recent: in 2017-2020 the trades it drops did slightly better than the rest
(-0.048 R vs -0.062 R); in 2021-2024 -0.010 vs +0.123; in 2025-Dec 2026 -0.254 vs +0.401.

## 6. Decision

v1.9 stays on the demo unchanged. Nothing from the top-down check goes into the live brain, because no version beat
v1.9 on profit and worst drop together across the blocks. Worth re-checking with 2027 data: the 4H EMA50 switch (e1),
which has worked since 2021 but not before. Research files stay on branch research/topdown-brain for that re-check.
