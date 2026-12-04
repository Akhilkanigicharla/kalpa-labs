# A361: real cost check before the paid E8 account (5 Dec 2026)

Research on a demo account only. Not investment advice.

## Answer
- Our model already charges **$1.00 per ounce round trip**: $0.40 strategy cost plus $0.30 per side extra.
- E8's real cost on gold is about **$0.44 to $0.52 per ounce round trip**. Our model is about 2x the real cost, so it is careful, not optimistic.
- The bot stops working at about **$1.75 to $2.00** round trip. That is about 3.4x the measured cost.
- **Spread guard:** the EA already refuses entries when the spread is above **$0.80** (`inp_SpreadHardCap = 0.80`, `CConfig.mqh`). An entry at that cap costs about $1.06 with $0.10 slippage per side, which is still under the $1.75 edge. **No change needed.**

## Measured costs (sources fetched 5 Dec 2026)
| Item | Value | Source | Status |
|---|---|---|---|
| E8 XAUUSD raw spread | day avg $0.32, week avg $0.46, sessions $0.28–0.37 | fxverify.com/tools/prop-firm-spreads/e8-markets-2472?sym=XAUUSD | 1 source, live tracker |
| E8 gold spread | raw 38 cents, all-in 45 cents | fxempire.com/prop-firms/e8markets | 2nd source, agrees |
| E8 metals commission (raw account) | $6 per lot round trip ($0.06/oz) | fxempire.com (also propfirmtag.com: "$6 per lot") | 2 sources; **E8's own symbol page did not show XAUUSD to our reader (needs a click), so unverified on E8's own page** |
| E8 instruments page | Classic Markets offer "no commissions or raw spreads" and swap-free options | help.e8markets.com/en/articles/5514977 | E8's own page |
| Demo commission | $0 | MetaQuotes-Demo, 7 trades (HANDOFF 4 Dec, from Akhil's screenshots) | demo, not E8 |
| Demo swap | −$0.10 over 7 trades | same | demo, not E8 |

Real round trip = spread + $0.06 commission: $0.32 + 0.06 = **$0.38** (day average) up to $0.46 + 0.06 = **$0.52** (week average).
The no-commission account at 45 cents all-in is about the same, **$0.45**.
Swap was −$0.10 on 7 trades (about 1 cent a trade), so it is too small to change the result.

The demo MT5 history file was not available in this cloud run. No spread per fill was recorded. The demo numbers above come from the 4 Dec screenshots.

## Rerun of the final bot at each cost
Script: `research/validation/cost_check.py` (same settings as `final_e8.py`; cost split 40/60 like the model). It uses about 2 years of gold H1, rolled to 5 Dec, so the $1.00 row is a little different from the 26 Nov report ($8,696).

| Round trip $/oz | Trades | Profit on $10K | Lowest equity | Worst drop | Worst day | Result |
|---|---|---|---|---|---|---|
| 0.52 (measured, E8 week avg) | 2,191 | +$10,524 | $9,957 | −$508 | −$163 | OK |
| 0.72 (measured + $0.10 slip/side) | 2,193 | +$9,719 | $9,931 | −$532 | −$167 | OK |
| 1.00 (model today) | 2,197 | +$8,458 | $9,769 | −$498 | −$162 | OK |
| 1.25 | 2,194 | +$7,513 | $9,739 | −$528 | −$165 | OK |
| 1.50 | 2,187 | +$6,298 | $9,607 | −$565 | −$168 | OK |
| 1.75 | 2,183 | +$5,093 | $9,316 | −$853 | −$171 | OK, but only $16 above the floor |
| 2.00 (A360 "double cost") | 287 | −$723 | $9,277 | −$889 | −$166 | FAIL: hits the $9,300 floor |

## What this means
- At the measured E8 cost the bot does **better** than the backtest we already showed: +$9,700 to +$10,500 against +$8,458.
- The A360 warning was about $2.00 round trip, which is about 4x the real cost. The risk is real only if fills are much worse than the spread trackers show, for example in news spikes.
- The $0.80 entry cap stops the worst news-spike entries. Exits at stop-loss can still fill wider. That is why the model keeps the $1.00 budget and does not drop to $0.52.

## Before paying for E8 (CEO queue)
- E8's own symbol page says the Classic Markets prices also apply to "E8 Trial". Price and terms of that trial are **unverified**. If it costs nothing, run the same EA on it for a week, then export MT5 History. Then we can check the real spread and commission per fill against this report.

## Tests
- `python3 -m pytest -q tests/test_cost_check.py`: 7 passed.
- Full 07-trading suite: 449 passed.
