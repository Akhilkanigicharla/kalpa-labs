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

## 3. Results

(filled in when the run finishes)
