# A376: rebuild the gold bot on a simulator that trades the way the EA trades (5 Dec 2026)

Akhil (5 Dec 2026): "Rebuild". A375 found that `src/smc.simulate` drops losing trades after the fact
(+0.23R per trade on no-edge data). This item retests every strategy the EA runs, and the same setups on
more timeframes, on a simulator that copies the EA's order logic, and rebuilds the EA from what passes.

## How the live EA places orders (read from `ea/phase5/EA_XAUUSD/Execution/CMixEngine.mqh`, 5 Dec 2026)
- fresh_v and qm: on each new bar, if the strategy has no position and no pending order (`Act`: "one trade OR
  one pending per strategy"), it takes the first zone that became known on the bar just closed and places one
  limit order, valid for `wait` bars. New zones are ignored while that order is pending or its trade is open.
  Setups are rebuilt from the last `inp_MixBars` = 3,000 closed bars.
- EMA9: market order at the next bar's open, one position at a time (`gold_ema9_msnr.run`, already in clock order).
- EA+MSNR: `ea_design_gold.simulate` with every signal taken.
"EA order" below = that logic. It differs from A375's "clock order" (all pending zones compete) and from the
repo's order (a later zone is traded if an earlier one is known, afterwards, not to have filled).

## 0. Pass rules (written and committed before any result)
Data: HistData M1 2009-03 to 2026-01 in broker server time, resampled (as A375). Holdout: 21-year H1 file,
2004-06 to 2009-02. Cost: fixed $0.40/oz round trip on every trade; stress $0.80. Halves 2009–2017 / 2018–2026.
Zones: numba ports of `src/msnr.fresh_v` and `src/msnr.qm` with the EA's 3,000-bar window; each port must match
the repo functions zone for zone on 1h 2019–2020 (window off) before results are read.
Bars to wait / hold: 1h (20, 48), 2h (10, 24), 4h (10, 20) as live; 6h, 8h, 12h, 1d (10, 20).
EMA9 hold: 1h 48, 2h 24, 4h 12 as live; 12h and 1d 12.

### N. No-edge check for every simulator (real gold minute moves with random signs, 2014–2021, zero cost, 3 seeds)
fresh_v EA order, qm EA order (1h and 4h, buy and sell), EMA9 (2h, 4h), EA+MSNR (1h).
A simulator is usable only if its average R over the runs is between −0.08 and +0.05.

### S. Sleeves (34 trials)
fresh_v and qm, buy and sell, on 1h, 2h, 4h, 6h, 8h, 12h, 1d (28); EMA9 on 1h, 2h, 4h, 12h, 1d (5); EA+MSNR 1h (1).
PASS-1 (2009–2026): at least 300 trades (150 on 12h and 1d); average R ≥ +0.05 after cost in BOTH halves;
average R > 0 at $0.80; average R above every one of 10 placebo runs (EMA9 and EA+MSNR: their own placebo).
PASS-2 (holdout 2004–2009, only for PASS-1 sleeves): at least 60 trades (30 on 1d), average R ≥ +0.05 after
cost, and above the mean of 10 placebo runs.
Also reported, not a trial: the 13 live strategies in EA order with their live weights (the honest picture of
the bot that has been running).

### P. Portfolio and the EA
The new bot = every sleeve that passes PASS-1 and PASS-2, weight 1.0 each, nothing else.
Reported for it: total R, R by year, worst drawdown, daily Sharpe by half, deflated Sharpe probability at
145 trials, and the dollar result on $10K at the risk per trade that keeps 2 x the worst historical drawdown
inside 5% of the account.
EA change: `CMixEngine` runs exactly those sleeves; every strategy that failed gets weight 0 in code and in the
presets. If nothing passes, the presets are set to dry-run and b7 is parked.
E8: the paid account stays off the table unless the portfolio's worst drawdown at the chosen risk is under 4%
(half of E8's 8% limit) AND its average year reaches the 8% target; otherwise the report says so plainly.

Trials count: 111 + 34 = 145.


## 1. Results (`reports/rebuild-2026-12-05.json`; run 5 Dec 2026 after section 0 was pushed as 6ec4a28)
Port check: `ea_order.py --verify`: fresh_v 32,391 / 31,135 zones and qm 1,253 / 1,133 zones (buy / sell, 1h 2019–2020)
identical to the repo functions.

### N. No-edge check (zero cost; fair value 0R)
| Simulator | Avg R | Usable |
|---|---|---|
| fresh_v, repo order | +0.232 | no |
| fresh_v, EA order | −0.038 | yes |
| qm, repo order | +0.090 | no |
| qm, EA order | −0.057 | yes |
| EMA9 (`gold_ema9_msnr.run`) | +0.003 | yes |
| EA+MSNR (`ea_design_gold.simulate`) | −0.088 | no (outside the band on the low side: too harsh, cannot invent profit) |

### S. All 34 sleeves in EA order, 2009–2026, fixed $0.40: average R per trade (trades)
| Strategy | 1h | 2h | 4h | 6h | 8h | 12h | 1d |
|---|---|---|---|---|---|---|---|
| fresh_v long | -0.136 (6070) | -0.072 (3545) | -0.013 (1804) | +0.008 (1232) | +0.041 (920) | +0.120 (591) | +0.145 (295) |
| fresh_v short | -0.175 (6286) | -0.123 (3503) | -0.068 (1755) | -0.082 (1219) | -0.097 (854) | -0.135 (587) | -0.062 (288) |
| qm long | -0.134 (1139) | -0.134 (489) | -0.146 (245) | +0.068 (161) | +0.112 (98) | +0.127 (76) | +0.021 (34) |
| qm short | -0.190 (1227) | -0.154 (574) | -0.200 (287) | -0.217 (175) | -0.211 (131) | -0.146 (91) | -0.102 (45) |
| EMA9 | -0.150 (10525) | -0.098 (6309) | -0.054 (3987) | — | — | +0.011 (1368) | +0.048 (685) |
| EA+MSNR | +0.086 (755) | — | — | — | — | — | — |
Passed PASS-1: **fresh_v long 12h only** (591 trades, 38.7% wins, +0.089 / +0.153 by half, +0.090 at $0.80,
13 of 18 years positive, placebo mean +0.044, max +0.109).
Near misses, not adopted: fresh_v long 1d (+0.145R, first half +0.031, inside the placebo range); EA+MSNR 1h
(+0.086R, 755 trades, placebo mean −0.255, but second half +0.045 < +0.05 and its simulator failed the band).
The bot that was live (8 strategies, live weights) in EA order: **-1,702R** over 2009–2026
(-1,000 / -702 by half), i.e. about -51,051 dollars on $10K at 0.30% risk.

### H. Holdout 2004-06 to 2009-02
fresh_v long 12h: 146 trades, 41.1% wins, +0.133R after cost, placebo mean -0.016 (max +0.088). PASS-2.

### P. The rebuilt bot = one sleeve, fresh_v long on the 12-hour chart
| | Value |
|---|---|
| Trades | 591 in 17 years (2.9 a month) |
| Total | +70.9R (+26.9 / +44.0 by half), +3.9R a year |
| Worst drawdown | -22.9R |
| Daily Sharpe | 0.48 (0.35 / 0.62) |
| Deflated Sharpe probability, 145 trials | 0.60 (below 0.95: not proven after this many tries) |
| Risk per trade that keeps 2 x worst drawdown inside 5% | 0.109% → about $43 a year on $10K |
| E8 rule (drawdown < 4% and average year ≥ 8%) | **not met** (0.43% a year at 2.5% drawdown) |
Worst years: 2015 −17.4R, 2013 −9.4R. Best: 2025 +25.6R.

With the live EA's clock rules (order expires by wall clock, cancelled for good at the weekend, trade closed
20 x 12 h after entry by wall clock; `ea_order.run_live`): 652 trades, +0.126R
(+0.090 / +0.163), 14/18 years positive, worst drawdown -26.0R; holdout
163 trades, +0.188R. The sleeve does not depend on those details.

Sizing on a real $10K account: the 2025 stop averages $39.6 (12h ATR), so the smallest order (0.01 lot) risks
about $40 = 0.4% of $10K. At that size the history gives about +1.9% a year (about $193) with a worst
drawdown of about 10%. It cannot be sized down to the 0.109% above.

## 2. What changed in the EA (commit below)
- `CMixEngine.mqh`: 13th strategy "MSNR fresh_v long H12" (weight 1.0); the 7 strategies that were on are now
  weight 0.0; streak sizing off for the mix (`inp_MixStreakSizing=false`); a 12h+ limit order now rests through
  soft gates (rollover, spread, news, spike) and is still cancelled by hard ones (session/weekend, circuit
  breaker, daily and account limits, safety stop).
- `CPositionSizer.mqh`: main EA+MSNR strategy off (`inp_MainWeight=0.0`).
- Presets: new `Demo_Rebuild_10K.set` (demo only, orders on, 0.45% so the minimum lot is allowed);
  the E8 and The5ers presets are log-only (`inp_DryRun=true`) with a warning.
- Not compiled here (no MetaEditor in the cloud): the server's install script compiles it and prints FAIL
  safely if anything is wrong. Not modelled: news/spread/spike gates delaying an order, the Friday open-risk cut.

## 3. Verdict
1. In the order the EA really trades, 33 of 34 sleeves fail and the old live mix loses about 1,700R over 17 years.
2. One sleeve passes both tests: buy limits at fresh levels on the 12-hour chart. It is a small edge
   (+0.12R a trade, about 3 trades a month, deflated Sharpe 0.60) and earns roughly $40–$200 a year on $10K.
3. E8 or any paid account: no. The demo can run the rebuilt EA at no cost, but 35 trades a year cannot prove
   or disprove an edge this small in less than several years.
Trials count: 145.
