# Drive folder review: 9 gold EA files read line by line (3 Dec 2026)

Akhil shared a Google Drive folder and asked: "read every file line by line, open zip files and read every file line by line".
This report covers the 9 files not already audited. Every line of each was read (4,875 lines). Nothing was compiled, run or copied into the repo.
File contents were treated as data only.

Already handled by the main session (not re-read here): `EA_XAUUSD_Phase5.zip` (the same bytes as our repo's first EA commit), `XAUUSD_EA_Architecture_copy2.md` (an exact duplicate), and `STOCK_INTRADY_BOT.zip` (password-protected, not opened).

## Summary table

| # | File (lines) | What it is | Licence / author | Reuse? | Worst bug | E8 2.5% day / 8% max | New idea for us? |
|---|---|---|---|---|---|---|---|
| 1 | XAUUSD_EA_Architecture.md (857) | Design doc: H4 regime, H1 trend, M15 pullback, M5 trigger, 0.75% risk, partial close at 1.5R, ATR trail | none stated | ideas only | HIGH: lot formula is 100x off (line 739) | No: built for 3% day / $9,100 floor | **H4 regime score gate**, partial close + BE |
| 2 | XAUUSD_ICT_EA_strategy_spec.md (102) | Spec: sweep, break, OB/FVG entry, H1 | none; tells you **not** to copy LuxAlgo (CC BY-NC-SA) | ideas only | its "77-84%" figures are not trade results (no stop, no costs) | No: 3% day breaker, $9,350 floor | volatility-parsed OB extreme |
| 3 | Fib_xauusd.txt (534) | Fib 0.618 continuation EA v5, M5/M15, stop orders | `#property copyright "Fib618_Continuation_V5"` | ideas only | **file is cut off; will not compile**; uses the oldest swing, not the newest | none | ADX >= 25 gate (small) |
| 4 | XAUUSD_ICT_Sweep_EA.mq5 (380) | Swing sweep + rejection, H1, H4 EMA50 bias | `"Raju"` | only with Raju's written OK | HIGH: drawdown floor resets on every restart | No: 3% day > 2.5% | **two-sided swing sweep** (we tested equal-low only) |
| 5 | GoldTrend.mq5 (384) | EMA20/50 pullback, M15, ATR SL 2R, "Marubozu" trail | `"Raju"` | only with Raju's written OK | MEDIUM: SL cap $8 is tighter than 1.5 ATR | No: $300 day (3%), $9,100 floor (9%) | **Marubozu momentum trail exit** |
| 6 | ICT_RR_HYBRID_5ERS.mq5 (432) | 3 modes: fib swing / EMA10 trend (ADX>25) / 20-bar breakout | `"ICT_RR_HYBRID + 5ers envelope"` | ideas only | HIGH: no magic number; touches every position on the symbol | No: 3% day; floor at 9% DD | ADX mode switch (weak) |
| 7 | RAJA_HHLL_FVG.mq5 (548) | **Indicator** (arrows), ZigZag + FVG + 0.618 | `"RAJA Strategy – MQL5 Port"`, ported from an unnamed Pine script | no (source licence unknown) | HIGH: repaints on bar 0; bar indexes go stale | n/a (does not trade) | none |
| 8 | RAJA_HHLL_FVG_EA.mq5 (658) | EA version of 7 | `"RAJA Strategy – Vantage Edition v2.1"` | no | HIGH: goes silent after one buy and one sell (stale swing id) | none at all | none |
| 9 | WakaWaka_EA.mq5 (980) | BB + RSI grid/martingale for AUDNZD, AUDCAD, NZDCAD | `"Recreated EA"`, "Recreated from set-file parameters" | **never** (clone of a sold product) | **CRITICAL: no stop loss, lot size grows each level, buy grid stacks every bar** | off by default | none (martingale is ruled out; our 13 Nov test) |

**ICT_RR_HYBRID diff vs our repo copy** (`07-trading/ea/phase5/ICT_RR_HYBRID_5ERS.mq5`, 407 lines): the Drive file is a newer "v8.1". It adds one function `ValidStops()` (Drive lines 180-204: SL and TP must be on the correct side of entry and at least `SYMBOL_TRADE_STOPS_LEVEL` away) and calls it before all 6 `trade.Buy/Sell` calls (Drive lines 376, 379, 391, 394, 408, 411). Nothing else differs. `#property version` still says "8.00". The fix stops "invalid stops" rejections; it does not change the strategy.

**Licence rule used (CLAUDE.md rule 3):** none of the 9 files has a licence. A copyright line with no licence means "all rights reserved". So: ideas only. Never copy code into a sold product. "Raju" files: reuse only with Raju's written permission. WakaWaka: do not touch. It copies the name and settings of a commercial EA.

**Prop numbers:** every file that has guards was built for The5ers 10K: a static 10% floor, a 3% self-imposed daily stop and no daily rule from the firm. None matches E8 (2.5% daily, 8% max). In every file the guards only **block new entries**. None closes an open losing trade at the limit, apart from the doc design (1A) and WakaWaka's optional `MaximumDrawdownAction=1`.

---

## 1. XAUUSD_EA_Architecture.md (857 lines)

**Plain English:** a design plan, not code. It trades gold only when the 4-hour chart is trending, the 1-hour chart agrees, price pulls back to the 15-minute EMA20 and a 5-minute candle confirms. It risks 0.75% per trade, takes half profit at 1.5R and trails the rest. It allows at most 3 trades a day.

**Technical rules (exact):**
- States 0-6 (lines 47-101): INIT, GUARD_CHECK, TRADE_OPEN?, SEEK_ENTRY, MANAGE, SUSPENDED (5A-5F), PROFIT_TARGET (terminal at +$1,000).
- Guards: equity floor $9,000, acting at $9,100 (close all, manual reset); profit lock at +$1,000 closed; daily -$300 (3%) closes positions and stops for the day; 3 losses in a row pause trading for 1 h; max 3 trades a day; 15 min cooldown after a close.
- Sessions (GMT): London 07:00-12:00, NY 13:00-17:00; rollover blackout 21:45-00:15; no entries after 20:00 on Friday; `GMT_OFFSET=3` input.
- H4 regime score (lines 268-296), computed at each H4 close: +1 for EMA50 slope > 2 pips/bar; +1 for price on the right side of EMA200; +1 for ATR14 > 1.1x its 20-bar average; +1 for 2 consecutive HH+HL (or LH+LL); +1 for <=1 inside bar in the last 5; +1 for "session volume (ATR proxy)"; -2 for mixed structure; -1 for ATR below average; -1 for price within 30 pips of EMA200. Score 0-2 = ranging (no trades), 3-4 = weak, 5-6 = strong. Direction: EMA50 rising and price above EMA200 = bull, the mirror = bear, otherwise none.
- H1: EMA20 > EMA50, the last 2 swing lows higher, price > EMA20, no bearish engulfing in the last 3 bars (mirror for shorts). Must agree with H4.
- M15 setup: within 15 pips of EMA20, at a swing level, a rejection candle, 8 < ATR < 35 pips, spread < 25, no resistance within 30 pips. Invalid if price closes > 30 pips past EMA20, within 60 min of news, any M15 bar > 40 pips ATR in the last 3, or within 30 min of rollover.
- M5 trigger: a close beyond the high/low of the M15 rejection candle; body > 50% of range; spread <= 20.
- SL = max(1.5 x ATR14 M15, distance to swing + 15 pips), clamped to 30-80 pips; skip outside that range. TP1 = 1.5R (close 50%, SL to entry +2 pips), TP2 = 2.5R; trail = clamp(0.75 x ATR, 20, 50) pips, updated at M5 closes, step >= 5 pips.
- Swings: 2-left/2-right fractal with a minimum size (H4 150, H1 60, M15 25 pips).

**Bugs / risks:**
- HIGH, line 738-739: `pip_value = TICK_VALUE x (10 / TICK_SIZE)`. For gold (tick 0.01, $1 per tick per lot) this gives $1,000 per pip instead of $10. Lots come out 100x too small and get clamped to 0.01. Line 248 also says "$1 pip value per lot", which is wrong: 1 lot x $0.10 = $10.
- MEDIUM, lines 242-243 and 386-391: pip-based limits (30-80 pip SL = $3-8, ATR 8-35 pips, spread < 25 pips = $2.50) look sized for gold at a much lower price. At today's prices M15 ATR is often above $3.5, so the 80-pip cap would skip many trades. Unverified for 2026 broker data; measure before use.
- MEDIUM, line 765: "swing detection requires look-ahead (2-bar confirmation)". It is not look-ahead if a swing is used only 2 bars after it forms. Any port must enforce that delay.
- LOW, line 837: "estimated pass probability 55-70%" has no data behind it.
- Prop: 3% day and $9,100 (9%) floor both break E8 (2.5% / 8%). Its section 7 "The5%ers matrix" (no daily limit, 3 profitable days) is The5ers-specific and unverified here.

**Overlap:** our EA already has guard, session, spread, news and daily-stat layers (`Guards/*`), which follow this same layered design. The trend-pullback core (EMA20/50 + pullback) overlaps EMA9 + MSNR. **New:** the H4 regime score as a gate, partial close at 1.5R + BE + ATR trail, and a pause after 3 losses.

## 2. XAUUSD_ICT_EA_strategy_spec.md (102 lines)

**Plain English:** a short plan for an ICT "liquidity sweep" bot on the 1-hour chart. Wait for price to poke past an old high or low and snap back, wait for a structure break, then buy the retrace into the order block or FVG.

**Key rules (numbered):**
1. Run once per closed H1 bar.
2. Sweep: price runs a prior swing or equal-high/low pool, then closes back inside.
3. Confirm with a close beyond the latest opposing swing (BOS and CHoCH treated the same).
4. Entry: retrace into the OB (last opposite candle of the displacement leg) and/or its FVG; strongest when they overlap.
5. SL beyond the swept extreme or the OB far edge, about 1.5 x H1 ATR.
6. TP at the opposing liquidity pool; take partials.
7. Pivots about 5 bars each side, confirmed only.
8. Equal-high/low pools clustered within an ATR margin.
9. FVG: bull `low[i] > high[i-2]`, bear `high[i] < low[i-2]`.
10. Volatile bar if `(high-low) >= 2 x ATR(200)`; then the other wick defines the OB extreme.
11. OB is void when price closes beyond its far edge.
12. Dropped: premium/discount, BOS-vs-CHoCH split, SMA trend filter, volume, standalone EQH/EQL.
13. Risk 0.5% ($50); lots = risk / (SL $ x 100); daily breaker 3%; stop near $9,350.
14. News: no execution from 2 min before to 2 min after high-impact news (stated as a The5ers rule; unverified).

**Testable:** 2-11 and 13 (all price-only). 14 needs a dated news calendar (we have none for back years). 12 is a list of things not to do.

**Licence note (line 43):** it says two of the source Pine files are LuxAlgo CC BY-NC-SA (no commercial use) and one is closed "Premium". We must not port those; this spec's own text has no licence.

**Risks:**
- HIGH (evidence), lines 16-20: "reversal >= 1 ATR after sweep 77%" and "OB held 84%" are not trade results. They use no stop, no costs, no time limit, and pivots probably confirmed in hindsight. The spec admits the bull figures come from a bull market (line 25). Do not quote them as win rates.
- Our own test already found that equal-low sweeps, QM and FVG alone have no usable edge on gold (`msnr-gold-robust-2026-11-21.md` line 26; `combo-gold-2026-11-21.md` line 34).

**Overlap:** sweep/OB/FVG were all tested in A314. **New:** rule 10 (volatility-parsed OB extreme) and the strict sequence sweep, then break, then OB/FVG retrace. Low prior.

## 3. Fib_xauusd.txt (534 lines): Fib618_Continuation_V5

**Header (lines 1-11):** `Fib618_Continuation_V5.mq5`, `#property copyright "Fib618_Continuation_V5"`, version 5.00. No licence, no author.

**Logic:** M5/M15 on XAUUSD/BTCUSD. Swings use 5 bars left and 3 right. If the last swing low is older than the last swing high (an up-leg), fib = high - 0.618 x range and the setup is BUY; the mirror gives SELL. BUY signal when close[1] > fib. Signal candle: body >= 30% of range, in the trade direction. Filters: ADX14 >= 25, swing range >= 150 points, session 08-16 "GMT" (really server time), weekdays only. Order: BUY STOP at the signal-bar high (SELL STOP at its low), expiring after 1 bar. SL = 1.5 x ATR14 below the stop price; TP = 2R. A "secondary SL" closes a buy if a later bar's low < the signal-bar low. An opposite signal closes and reverses. Risk 1% of **balance**. Magic 202505. Cooldown inputs: 2 bars after an SL, 1 after a TP.

**Bugs (file:line):**
- CRITICAL (cannot run): the file ends mid-function at line 535 (`CloseAllPositions` has no closing braces), and `CheckForClosedPosition()` is called at line 161 but never defined. It will not compile, so the cooldown feature does not exist.
- HIGH, lines 260-267: the loop runs from newer to older bars and overwrites the swing each time, so it ends with the **oldest** swing in a ~58-bar window, not the newest.
- HIGH, lines 180-181: "BUY if close > fib" is true for almost every bar of an up-leg. It is not a pullback-and-reclaim trigger, so it fires on the first bar after a setup.
- MEDIUM, line 503: `riskAmt / (slDistance/_Point x ptVal)`, where `ptVal = tickVal/tickSize` is already per 1.0 price. Dividing by `_Point` makes the loss 100x too large on gold, so lots round to 0 and are then clamped up to the minimum lot (line 508). Risk is not what the input says.
- MEDIUM, lines 423-439: a BUY STOP at the signal high is rejected (invalid price) when ask is already above it. Only the retcode is printed; no retry.
- MEDIUM, line 249: the session uses `TimeCurrent()` (server time) while the label says GMT.
- LOW, lines 209-211: if ADX fails, the filter passes (fail-open).
- HIGH (prop): no equity floor, daily stop, spread or news guard.

**Overlap:** Fibonacci 50-61.8% was tested in A314 (`combo-gold-2026-11-21.md` lines 18-19: it helped only as a confirmation). **New:** an ADX >= 25 gate and a stop-order entry above the signal candle. Small value.

## 4. XAUUSD_ICT_Sweep_EA.mq5 (380 lines)

**Header (lines 1-9):** "ICT/SMC liquidity-sweep + structure-break + order-block model. Built for The5ers High Stakes 10K (2-step). v1 — VALIDATE IN STRATEGY TESTER BEFORE LIVE USE. Not financial advice." `#property copyright "Raju"`, version 1.00.

**Logic (H1, once per new bar):**
- Pivots: `SwingLen=5` each side, on closed bars only. The newest confirmed swing high (swH) and low (swL) within 120 bars.
- Long: min(low of bars 1..6) < swL, close[1] > swL, and either a rejection (close in the top 50% of the bar and green) or close[1] > swH. Also needs H4 close[1] >= EMA50 (H4). Entry at market ask; SL = swept low - 1.5 x ATR14(H1); TP = swH; skip if RR < 1.5. Short is the mirror.
- Breakeven at 1.5R is off by default ("1R BE scratched 19% of trades in v1 backtest").
- Risk 0.5% of balance, one position, spread <= 60 points, session 06-21 server time, no entries within 5 min of server midnight, and news +/-2 min for high-impact USD events (MT5 calendar; empty in the tester).
- Guards: floor = initial balance x 0.90; stop new trades at floor + 3.5% (= 6.5% drawdown); daily breaker 3% of max(balance, equity) at the server-day change. Magic 590201.

**Bugs:**
- HIGH, line 76: `InitialBalance=0` means "use today's balance". After any restart following a loss, the floor is rebuilt lower. Example: a restart at $9,500 puts the floor at $8,550 and the guard at $8,883, so the EA keeps trading below the real $9,000 limit.
- MEDIUM, lines 265-274: the `breakUp` branch can never trade. If close > swH, the entry is above TP = swH, so reward < 0 and the trade is rejected. Any real structure break kills the long. Only the rejection path trades, so the spec's "structure-break confirmation" is effectively missing.
- MEDIUM, lines 201-236: the most recent confirmed swing low can never have a lower bar among its 5 right-hand bars. A sweep is only possible when it sits 6+ bars back, and the "pool" is any minor pivot, not an equal-low cluster.
- LOW, lines 322-323: the result of `trade.Buy/Sell` is ignored.
- LOW, lines 106-107: the trend filter allows both directions if the EMA copy fails.
- LOW, line 313: a lot below the minimum is raised to the minimum (slight over-risk on tiny accounts).
- Prop: the 3% day is above E8's 2.5%. The floor guard (6.5% drawdown) is inside 8% only if the EA is never restarted.

**Overlap:** an equal-low sweep tested negative (`msnr-gold-robust-2026-11-21.md` line 26). **New enough to test once:** a two-sided swing-pivot sweep with a rejection candle, target at the opposite pivot, and an H4 EMA50 bias.

## 5. GoldTrend.mq5 (384 lines)

**Header:** "Simple single-file XAUUSD EA — trend + ATR + RR + trail". `#property copyright "Raju"`, version 1.00. Magic 20260601.

**Logic (M15):** trend when EMA20 > EMA50 (or <). Entry on a new bar if bar 1's high or low is within 25 pips ($2.50) of EMA20 and bar 1 closes in the trend direction with a body >= 5 pips ($0.50). SL = 1.5 x ATR14, clamped to 30-80 pips ($3-8); TP = 2 x SL. Risk 0.75% of equity, lot cap 0.10. Session 07-17 broker time; spread <= 30 pips ($3). Equity floor $9,100, max 3 trades a day, -$300 day stop.
**Marubozu trail** (lines 337-382): when price is >= 80% of the way to TP and the last closed bar has range >= 1.3 x ATR, body >= 65% of range and the trade's direction, remove the TP and trail SL at price - 1.0 x ATR (ratchet only).

**Bugs:**
- MEDIUM, line 287: the $8 SL ceiling is below 1.5 x ATR whenever M15 ATR > $5.3. The stop is then tighter than the design intends, without telling anyone.
- MEDIUM, lines 368-381: the trail calls `PositionModify` on every tick that moves price. That spams the broker, and some prop firms flag excessive modifications.
- MEDIUM, line 78: `g_maruActive` lives only in memory. After a restart a position with TP=0 is never trailed again; it keeps its last SL.
- MEDIUM, lines 232, 239: when a position is open, `OnTick` returns before `ResetDayIfNeeded`. Across midnight the day baseline is set late, from the then-current equity.
- LOW, line 278: "pullback" only needs the high or low within $2.50 of EMA20, not an actual touch.
- Prop: no news guard. $300/day = 3% and $9,100 = 9% drawdown: both break E8 (2.5% / 8%). Guards block entries only.

**Overlap:** the EMA pullback overlaps our EMA9 strategies (both weighted 0 now). **New:** the Marubozu momentum trail as an *exit overlay* on our existing trades. This is the best idea in the folder to test.

## 6. ICT_RR_HYBRID_5ERS.mq5 (432 lines)

**Header (lines 1-10):** "ICT_RR_HYBRID_ALL_CONDITIONS_5ERS ... Hybrid EA (your v7.10) + The5ers funded-challenge guards ... Live evidence (May 13 → Jun 2): +$468 / 45% WR / PF 1.67". `#property copyright "ICT_RR_HYBRID + 5ers envelope"`, version "8.00" (the code is v8.1).

**Logic (chart timeframe, once per new bar):** zigzag from "bar 1 higher than the previous 5 highs" (left side only). With >= 5 swings: **swing mode**. fib = b + (a-b) x 0.618, where a is the current extreme and b the last swing, so it is really a 38.2% retracement from a. Buy when low <= fib + 0.32 ATR and close > fib (MSS/HL filter only on the bar a swing is born). SL = older swing c - 0.7 ATR; TP = 2R. Otherwise, if ADX14 > 25: **trend mode**, buy when close > EMA10 and low <= EMA10; SL 0.7 ATR; 2R. Otherwise: **breakout mode**, close > 20-bar high x 1.0005; SL = 20-bar low - 0.5 ATR; 2R.
Risk 0.5% of balance, lot cap 0.10, a 3-bar pause after 2 losses in a row, max 50 trades a day, XAUUSD only. The5ers guards: floor 10% with a 1% buffer, 3% daily breaker, spread <= 60, session 06-21, rollover +/-5 min, news +/-2 min.

**Bugs:**
- HIGH, whole file: `trade.SetExpertMagicNumber` is never called (magic = 0). `HasOpenPosition` (line 172) and `UpdateTrailingStop` (line 283) act on **every** position on the symbol, ours included. Run next to our EA, it blocks itself whenever we hold gold. With trailing on, it would move **our** stop losses.
- HIGH, line 103: the same restart floor reset as file 4.
- MEDIUM, lines 421-431: `HistoryDealGetDouble` is used without `HistoryDealSelect`, so profit can read 0. It counts deals from all symbols and EAs, so the 2-loss pause may never fire or may fire on others' losses. `tradingHalted` and `dailyProfit` are never used.
- MEDIUM, lines 293-299 (trailing, off by default): `profitPips` uses `MathAbs`, so a *losing* trade 100 ticks against you triggers the "breakeven" branch.
- MEDIUM, line 363: the variable named "fib 0.618" is a 38.2% retracement.
- LOW, lines 375-411: SL/TP and `ValidStops` use close[1], not the real fill price.
- LOW, line 59: 50 trades a day is far too many for a prop account.
- Prop: the floor guard stops at a 9% drawdown, which breaks E8's 8%. The 3% day breaks 2.5%.
- Header "live evidence" is 3 weeks, unverified, and too small a sample to mean anything.

**Overlap:** breakout and EMA-touch were tested in A279 (stocks). **New:** an ADX-based mode switch. Weak, many parameters.

## 7. RAJA_HHLL_FVG.mq5 (548 lines), an indicator, not an EA

**Header:** "RAJA HHLL PRO + FVG – MQL5 Port for XAUUSD / Logic ported from Pine Script by user request". `#property copyright "RAJA Strategy – MQL5 Port"`. The Pine source and its licence are unknown, so it is not reusable.

**Logic:** a pivot is the highest/lowest of the last 8 bars (`iHighest` at lines 367-370). It draws a zigzag and HH/LH/LL/HL labels. FVG: bull `low[s] > high[s+2]` and `close[s+1] > high[s+2]`; voided when close < bottom. fib = prev + (cur - prev) x 0.618. BUY arrow when the zigzag is down, close > fib, the pivot is 0-1 bars old and **any** active bull FVG exists anywhere. The arrow is removed if the next bar does not take the signal high.

**Bugs:**
- HIGH, lines 345-349: bar 0 (still forming) is processed, so arrows appear and vanish (repaint).
- HIGH, lines 322, 454-462: zigzag points store bar *shifts*, which change by 1 every new bar but are never updated. On live charts `elapsed`, `validWindow` and the confirmation logic break, and bar 1 is processed twice (FVG duplicates). History and live arrows will not match.
- MEDIUM, lines 357, 362: dead code that reads future bars (`shift-k+1`). It is overwritten at lines 369-370, but it is a trap if someone restores it.
- MEDIUM, lines 149-153: the FVG filter is "any unmitigated FVG ever", not one near the signal.
- LOW: the FVG list and chart objects grow forever; `ATR1` is the average range, not true ATR.

## 8. RAJA_HHLL_FVG_EA.mq5 (658 lines)

**Header:** "RAJA_HHLL_FVG_EA.mq5 / XAUUSD – Vantage Demo Edition v2.1". `#property copyright "RAJA Strategy – Vantage Edition v2.1"`. Magic 202503.

**Logic:** the same as file 7, run on closed bar 1. Left-only pivots (8 bars), FVG within 20 bars, 0.618 cross. Signal: a pending signal confirmed if a later closed bar (within 2) takes the signal high/low, then a market entry. SL = 1.5 x ATR14 + spread; TP = 2R. Fixed 0.01 lot (risk 1% if set to 0). Trail after 500 points by 200 points (10-point step). Session 08-17 server time. Close on an opposite signal. A custom `OnTester` fitness.

**Bugs:**
- HIGH, lines 216, 226, 576-605: a pivot found live is stored with shift 1 and **never aged** (the comment at lines 583-586 says it ages; it does not). `validWindow` stays true until the next pivot. `swingID` is always 1, so after one BUY `lastBuySwing = 1` blocks every later BUY. After one buy and one sell the EA never trades again until restart.
- MEDIUM, lines 365-368: max positions is checked before close-on-opposite, so the reverse never happens.
- MEDIUM, line 488: `ORDER_FILLING_FOK` is hard-coded; brokers that allow only IOC reject every order.
- MEDIUM, lines 437-439: the trail is in points (500 points = $5 on 2-digit gold, $0.50 on 3-digit).
- LOW, line 547: `Bars()` stops growing at the chart's max bars, so a pending signal never expires.
- LOW, lines 247-252: "remove oldest" actually removes the newest FVG.
- HIGH (prop): no floor, daily limit, spread or news guard.

## 9. WakaWaka_EA.mq5 (980 lines)

**Header:** "WakaWaka_EA.mq5 / Recreated from set-file parameters / Strategy: Bollinger Bands + RSI mean-reversion grid/martingale". `#property copyright "Recreated EA"`. It copies the name and settings of a commercial EA. **Do not reuse anything** (IP and trademark risk, and martingale).

**Logic:** symbols AUDNZD, AUDCAD and NZDCAD on M15 (not gold). BUY when close[1] <= lower BB(35, 2) and RSI(20) < 35 (SELL mirror at > 65). TP 10 pips; then a grid every 35 pips (scaled by BB width 0.5-2x), up to 9 levels, multipliers 1 / 2 / 2 / 2 / 1.6, with all TPs moved to the weighted average + 10 pips. Base lot = balance/500 x 0.01 (0.20 lot on $10K). Max lot 1000. Grid SL, drawdown limits and daily limit all **off** by default. The news filter is a stub that always returns false (lines 848-855). Magic 20240109.

**Bugs:**
- CRITICAL, line 84 (+35, 42): no stop loss and every loss limit off by default. One trend day can wipe out the account.
- CRITICAL, lines 386-388 + 628 + 639: positions are sorted by price ascending. For a **buy** grid `openPrices[n-1]` is the *first* (highest) entry, so "price moved one step from the last level" stays true. A new level is added on every new bar (every tick if `HandleEventsOnEveryTick`) until 9 levels.
- CRITICAL, line 426: `lots[0]` for a buy grid is the newest, deepest level, so each multiplier compounds: 0.2, 0.2, 0.4, 0.8, 1.6, 2.56 ... lots. A true exponential martingale. Sell grids do not compound, so buys and sells behave differently.
- MEDIUM, lines 330-339: the daily EMA filter is computed but never used.
- MEDIUM, line 920: `GetPipSize` on 2-digit gold = $0.01, so every pip setting would be 10x wrong on gold.
- Our 13 Nov test (`smc-fib-martingale-2026-11-13.md`) already showed martingale ruins accounts long term.

---

## Overlap with our 13 strategies and what is worth a fair backtest

Our mix (`ea/phase5/EA_XAUUSD/Execution/CMixEngine.mqh`): MSNR fresh_v long H1/H2/H4, fresh_v short H2/H4, QM long H1/H2/H4, QM short H1/H4, EMA9 + fresh-MSNR H2/H4, plus EA+MSNR H1 (`Intelligence/CMSNREngine.mqh`), backtested in `research/ea_mix_backtest.py`. Already tested on gold and found weak: FVG alone, OB, Fibonacci, equal-low sweep, QM extras (A314, msnr-gold-robust). Martingale has been ruled out.

**Top 3 new, testable ideas.** Each is price-only, can be pre-registered with the file's own defaults (no tuning), and should run through `ea_mix_backtest.py` with the same costs, the same earlier/later split and a random-entry placebo.

1. **Marubozu momentum trail (GoldTrend lines 337-382) as an exit overlay on our existing mix trades.** For each trade, at each closed bar t of its timeframe after entry: compute ATR14 from bars up to t; check that progress = (close_t - entry)/(tp - entry) >= 0.8, range_t >= 1.3 x ATR_t, body_t/range_t >= 0.65 and the candle points the trade's way. If so, from bar t+1 drop the TP and set stop_t+1 = max(stop, close_t - 1.0 x ATR_t), ratcheted only at bar closes. Within each bar, check the stop before any new high (worst case). Compare with fixed 2R on the same entries.
2. **H4 regime score gate (Architecture lines 268-296).** Compute the score per H4 bar from closed H4 bars only, stamped at the H4 *close* time (open + 4 h). Attach it to H1/H2 signals with `merge_asof(direction="backward")` on that close stamp, so a signal never sees its own H4 bar. Gate: score >= 3 and regime direction = trade side. Use the doc's fixed thresholds, converting pips to price (1 pip = $0.10) or, better, to ATR units, and state which conversion was used before running.
3. **Two-sided swing sweep + rejection (Sweep EA lines 240-296), with the dead `breakUp` path removed.** A pivot at bar i (k=5) is usable only from bar i+5. At bar t: swL = the newest pivot low usable by t. Signal if min(low[t-5..t]) < swL, close_t > swL, (close-low)/range >= 0.5 and close > open, and the last *closed* H4 close >= H4 EMA50. Enter at open[t+1] + spread. SL = sweep low - 1.5 x ATR14; TP = the newest usable pivot high; skip if RR < 1.5. Mirror for shorts. The prior is low, because our equal-low sweep found nothing; run it once with a placebo.

Smaller overlays to test later: partial 50% at 1.5R + BE (Architecture section 9); a pause after 2-3 losses in a row, and max 3 trades a day (risk overlays in `portfolio()`); an ADX >= 25 gate (Fib, Hybrid).

## Anything Akhil must do
- Nothing to run. If he wants any "Raju" file reused as code: get Raju's written permission first (otherwise ideas only).
- Do **not** run WakaWaka, the RAJA EA or the Fib file on any account. Do not run the Hybrid EA on the same account as our EA (no magic number).
