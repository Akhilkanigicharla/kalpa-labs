# Gold final brain: hand-off (25 Dec 2026, A582-A588)

For the "quant grade gold ML brain" task. Everything here is simulated research on public OANDA XAU_USD 1-minute
prices; no figure is the demo's real record. Branch `gold-v21-guards`.

## Settings every test must keep (the EA's real behaviour, checked in code)
- Trades: `research/validation/final-bot-account-trades.csv`, variant v1.8, 2016-2026 (13,348), fixed $10K lots.
- Server clock = New York + 7 h. Spread $0.20/oz on every trade (`exits_v23.SPREAD`). Double costs = another $0.20/oz,
  i.e. `20 x lot` dollars a trade.
- First profit lock at +0.5R: stop to entry + max(0.05R, 2 x spread + $0.10) = at least entry + $0.50 (EA A570,
  `CProfitLock`). Earlier research used only 0.05R; that made his rule look $4-7K better than the EA really is.
- Stop slippage: $0.05/oz, or $1.00/oz on the first minute after a market pause over 30 minutes (weekend, holiday)
  and in the two minutes after 8:30 AM and 2:00 PM New York on weekdays (`no_loss_close.slip_array`). A gap past the
  stop fills at the minute's open. Own exits fill at the minute's open less the same slippage.
- Akhil's rules are fixed, not chosen by a model: +0.5R -> stop at entry + costs, then trailing (exits A/C/D);
  the bot never closes a trade in loss (25 Dec): the setup's own exit closes only at entry + $0.10/oz or better,
  else the stop decides (`no_loss_close.manage2`, `nlc=True`). v2.2 (exit B) breaks his rule on some trades.
- Live demo since 25 Dec: v2.5 = exit brain (A or B per trade) + lot sizer + no-loss-close; v2.6 adds no equity floor.

## Code
- `no_loss_close.py` - the exit simulator above (`manage2`) and the now/v2.5 comparison.
- `final_features.py` - 22 inputs from 9 idea groups (candles, order-block zones, order-block break, multi-timeframe,
  VWAP + RVOL, opening/closing candle, news tone + COT, Turtle, psychology), all from bars closed before entry.
  `_ob_zones` fixes two look-ahead bugs of `reel_patterns_ob.ob_zones` (zone death at the killing bar's close; zone
  killed by its first live bar kept until that bar closes). Checked on made-up prices: 0 of 20 mismatches.
- `final_brain.py` - walk-forward 2018-2024 for choosing (11 input sets x 2 systems = 24 versions with the 2 baselines),
  2025-2026 scored once per finalist. 2025-2026 has now been looked at TWICE (02:30 and 02:50 UTC 25 Dec), so it is only
  a weak check from here on.
- `untested_ideas.py` - the never-tested ideas alone: Critical Trading 13 rules (a249) on gold daily, Turtle S1/S2,
  London opening range, closing candle. Not yet run on real prices. Workflow `gold-brain-research.yml` (dispatch).
- `final_checks.py` - table on the real cost floor, leftover loss closes, weekend gaps, floor on/off (EA task keeps it).
- Live bot trade lists `validation/live-gold-bots/*.csv` (signalstart): local screen 25 Dec, gold trades only:
  DFway 192 trades, 91% wins, avg win $6.37 vs avg loss -$33.41, stop set on 2%, lot after a loss 0.042 vs after a win
  0.032 (sizes up after losses); Gold Breakout Low Risk 559, avg win $48 vs loss -$218, worst -$1,349; MSC Gold Fund Pro
  1,939, up to 12 trades open at once (grid sign), stops on 43%; Paul's 171, lot after a loss 0.22 vs 0.16 after a
  win (sizes up after losses); UpperX 536, up to 3 open, avg win $5 vs loss -$11. None shows rules we can rebuild from
  entries alone; all have small wins and large losses. Quantum Queen/Emperor, AI Gold Sniper, Mad Turtle, GoldWave and
  MSC Gold Stable Pro: no trade lists and closed code, so they cannot be tested on our data.

## Results so far (simulated, 2018-2024 walk-forward, double costs)
- His rule alone -$4,717; demo v2.4 (A/B + sizer) -$1,710; best rule-keeping brain (base + order-block zones, before
  the look-ahead fix) -$300; best v2.2-allowed brain (base + candles) +$711. 2025-2026 weak check: demo +$2,985,
  his rule +$539, best R -$26, best F +$675. No idea set beat the demo.
