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
