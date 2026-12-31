# A561 rework round: quick wins inside v1.9, bigger quick wins in the overlap, forecast sizing (rules fixed before the run)

23 Dec 2026, IST 16:15. Akhil: "not enough need more rework". Written and committed before the run. Trials T0100-T0110.
Demo only: nothing here changes the demo or the live server. Research only, not investment advice.

## 1. What round 1 showed

Small M5 quick wins beside v1.9 (A558) lost because the $0.40 of spread and slippage is 0.1 to 0.15 R of a small stop.
So this round (a) takes quick profit inside v1.9's own trades, whose stops are bigger, (b) uses 1.5R targets on M15 and
H1 in the London-New York overlap, when gold's spread is lowest, and (c) turns the forecast and the advisory desk's
first finding into sizing rules. Costs stay counted twice ($0.20 spread + $0.20 slippage on every trade), so a limit
entry's saving is not counted: any pass here would hold with market orders too.

## 2. Rules (research/rework_round.py)

| Trial | Name | Rule |
|---|---|---|
| T0100 | P1 | close half at +1R; the rest keeps v1.9's own exit |
| T0101 | P2 | close half at +0.5R; the rest keeps v1.9's own exit |
| T0102 | P3 | move the stop to entry once +1R is reached |
| T0103 | P4 | P1 + P3: half at +1R, the rest's stop to entry |
| T0104 | P5 | add 0.5x when a trade reaches +1R, the add's stop at the first entry, it exits with the trade |
| T0105 | G2 | forecast gate (skip under 40% for the trade's direction) + 1.25x size at 55% or more |
| T0106 | G3 | advisory desk rule: skip under 40%, half size from 40% to 45% |
| T0107 | G4 | G3 + 1.25x size at 55% or more |
| T0108 | Q15 | layer: M15 pull-back to EMA20 with 4H EMA50 side and forecast >= 55%, overlap only (server 15-19), stop 1 M15 ATR, 1.5R, 4 h, max 2 a day, 0.5x size |
| T0109 | QH1 | layer: previous day's high/low swept, H1 closes back inside in the overlap, forecast agrees >= 50%, stop beyond the bar + $0.10, 1.5R, 6 h, 0.5x size |
| T0110 | W3 | GLD fund flows filter (A559 rule), with the GLD history taken from the file the sponsor's historical-data page links |

Half closes use whole 0.01 lots only: a 0.01-lot trade cannot be split, so it keeps v1.9's exit (the share that can be
split is reported). Paths are read from 1-minute bars, from the minute after entry to the trade's own exit.
The forecast is the A557 LightGBM, refitted each quarter with a 5-day embargo.

Win rule (as A557): more profit than v1.9 2017 to Dec 2026 at double costs, worst drop not bigger, better in 2 of 3
blocks; skip/size rules also need at most 4 of 20 random twins (the same size changes on random trades) as good; layers
must also pass A401. Reported: profit, worst drop, green days, last 12 months.

## 3. Results (run 51305034076; 2017 to Dec 2026, double costs, $10K fixed)

Inside v1.9's trades: 44.6% reach +1R before their exit, and 65.6% of those come back to entry before the exit; 62.2%
reach +0.5R. Only 39.6% of trades are 0.02 lot or more, so only those can close half.

| Variant | Profit | Worst drop | Blocks better | Random twins as good | Green days | Last 12 months | Verdict |
|---|---|---|---|---|---|---|---|
| v1.9 | $9,498 | $2,987 | | | 38.5% | $3,384 (drop $1,633) | |
| P1 half at +1R | $5,765 | $2,455 | 0 | | 39.7% | $3,431 | fails |
| P2 half at +0.5R | $4,808 | $2,467 | 0 | | 38.9% | $3,408 | fails |
| P3 break-even after +1R | $4,024 | $2,248 | 0 | | 35.4% | $1,715 | fails |
| P4 half at +1R + break-even | $2,040 | $2,089 | 0 | | 40.0% | $1,750 | fails |
| P5 add 0.5x at +1R | $13,196 | $3,449 | 2 | | 35.2% | $3,352 | fails (bigger drop) |
| G2 forecast gate + 1.25x when sure | $12,554 | $3,021 | 3 | 0 of 20 | 38.6% | $4,605 (drop $1,268) | fails by $34 of drop |
| **G3 desk rule** | **$10,775** | **$2,987** | **3** | **0 of 20** | 38.5% | $2,992 (drop $1,574) | **passes** |
| G4 desk rule + 1.25x when sure | $13,220 | $3,376 | 3 | 0 of 20 | 38.5% | $4,709 (drop $1,186) | fails (bigger drop) |
| v1.9 + Q15 (layer: 435 trades, -0.22 R) | $8,292 | $2,993 | 0 | | 38.6% | $3,386 | fails |
| v1.9 + QH1 (layer: 539 trades, -0.15 R) | $8,456 | $3,084 | 0 | | 38.2% | $3,250 | fails |
| W3 GLD flows | not run | | | | | | no free data file |

What it means:
- Taking quick profit inside v1.9's trades costs money every way it was tried: v1.9 earns from the minority of trades
  that run far, and two out of three trades that touch +1R come back to entry, so a closed half or a break-even stop
  cuts exactly the runners that pay for the losses. It lowers the worst drop but more than halves the profit.
- The only rule that passes is G3, the advisory desk's first finding: skip trades the 24-hour forecast gives under 40%
  for their direction and take half size from 40% to 45%. It adds $1,277 over ten years with the same worst drop and
  is better in all three blocks (no random twin came close), but it made $392 less than v1.9 in the last 12 months.
- More size when the forecast is sure (G2, G4) and adding on strength (P5) earn the most ($12,554 to $13,220) but each
  has a bigger worst drop, so by the rule they fail. G2 misses by $34.
- The GLD sponsor's pages list no data file a robot can download (the old file address now serves a PDF), so W3 stays
  untested.
