# A522 Top-down check (4H direction, 1H liquidity, 15M setup, 5M confirmation) added to the gold ML brain (23 Dec 2026)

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

## 3. Results

(filled in from the run)

## 4. Follow-up A522b, written after section 3's tables and before its own run (trials T0080-T0082)

Two pieces of the check split v1.9's trades clearly in the first run: trades against the 4H EMA50 and trades with less
than 1 H1 ATR of room to the next untaken liquidity both averaged below 0 R after double costs. Because they were
picked after looking, they are tested only as walk-forward switches (research/topdown_followup.py): each quarter the
filter is turned on for the next quarter only if, on earlier v1.9 trades, the trades it would drop numbered at least 100
and averaged below 0 R. e1 = 4H EMA50 switch, e2 = liquidity-room switch, e3 = both. Stricter win rule: more profit
than v1.9 at double costs, worst drop not bigger, better in ALL three blocks, and at most 2 of 20 random skips of the
same size reach its profit.

## 5. Follow-up results

(filled in from the run)
