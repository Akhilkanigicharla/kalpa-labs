# Quick exits on v1.5 (A495), 17 Dec 2026

Asked after the 16 Dec volume-profile sell came within about $3 of its target and was then closed by its 24-hour timer at -$12.69. Research only, demo only; the live bot was not changed.

**Limits in v1.5 today:** no trades-per-day cap on the mix (inp_MaxDailyTrades=3 blocks only the main strategy, which has weight 0). Per strategy, one trade or pending at a time. `inp_MixLowerOneAtATime=true` (A438, research rule from 7 Dec after "fix all the time frames"; in the v1.4 preset 61e7dea and v1.5 preset 39c4b3b): an EMT, Donchian H1/M30 or pullback M15/M5 entry waits while another of them is open. E8 rails: 2% daily profit cap, $150 day stop.

**Method:** the v1.5 trade list (brain_all walk-forward, 2016 to Dec 2026, plus the four tree-gated members), $10K, 0.30% x weight, lot rounding and the min-lot skip. Exits replayed on OANDA 1-minute prices (broker gap removed at the entry minute; median gap $0.19); a trade that reaches no new exit level ends as the list says. Cost 0.20 per oz on entry and exit. E8 daily profit cap not modelled.

| Exits | One at a time | Trades | Win | Avg win | Avg loss | Total R | $10K | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| v1.5 now | yes (live) | 5,382 | 36.4% | +1.95R | -0.95R | +356.6 | +9,183 | 1,155 |
| v1.5 now | no | 8,217 | 32.4% | +2.18R | -0.96R | +335.4 | +8,726 | 2,042 |
| Breakeven at +0.5R | yes | 6,412 | 64.0% | +0.53R | -0.96R | +76.1 | +2,062 | 1,878 |
| Half off at +0.5R, rest breakeven | yes | 6,326 | 64.0% | +0.52R | -0.96R | +13.2 | +548 | 1,659 |
| Target 1R, breakeven at +0.5R | yes | 7,097 | 64.1% | +0.47R | -0.97R | -70.9 | -1,528 | 2,559 |
| Target 0.5R | yes | 7,171 | 64.5% | +0.46R | -0.97R | -110.9 | -2,656 | 3,027 |
| Trail 0.5R after +0.5R | yes | 7,095 | 64.2% | +0.47R | -0.97R | -85.6 | -2,006 | 2,429 |

Quick exits double the win rate but cut the average win to about half an R while losses stay near a full R. Removing the one-at-a-time rule adds 2,835 trades, lowers profit and nearly doubles the drawdown. Volume profile alone: now +$818, breakeven at +0.5R +$782, target 1R +$324, target 0.5R -$166.

**The 16 Dec trade** (Yahoo GC=F 1-minute, futures gap removed): sell 0.01 at 3665.76, stop 3696.25, target 3609.78 (1.84R). Best 3612.76 at 16:36 UTC (1.74R, about $3 short), then back up; the 24-hour exit closed it 17 Dec 09:00 UTC at 3678.45 (-$12.69).
