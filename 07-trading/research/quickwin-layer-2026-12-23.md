# A558 quick-win layer beside v1.9, and A559 big-player positioning (rules fixed before the runs)

23 Dec 2026, IST 15:15. Written and committed before either script has run on data. Trials T0089-T0099.
Demo only. Nothing here changes the demo or the live server. Research only, not investment advice.

## 1. Why

Akhil, 23 Dec: "The main purpose of all the things is to take quick wins", and "our ML brain needs to go from month
time frame to minute time frame". The A557 quick-win version (q: close half at 1R, let the rest run) cut v1.9's
runners and fell to $1,783. So quick wins are tested here as a separate layer of trades BESIDE v1.9: v1.9's own trades,
stops and runners stay exactly as they are.

## 2. A558 quick-win layer (research/quickwin_layer.py)

Each quick trade risks half a v1.9 trade (weight 0.5 = 0.15% of $10K) and sits inside the same account rails (2% open
risk, $150 day stop, minimum-lot rule). Every idea takes profit fast (1R or a set point) and leaves within 2 hours.

| Trial | Name | Rule |
|---|---|---|
| T0089 | A0 session sweep fade | London morning (server 09-12): the first M5 bar that trades beyond the Asian range (server 01-09) and closes back inside is faded; stop beyond that bar + $0.10; 1R; out after 120 min |
| T0090 | A1 = A0 + forecast | only when the 24-hour forecast gives the trade's direction >= 50% |
| T0091 | B forecast-aligned M5 pull-back | 4H EMA50 side and forecast (>= 55%) agree; M5 bar dips to EMA20 and closes back; stop 1 M5 ATR; 1R; 60 min; max 3 a day |
| T0092 | C prior-day level fade + forecast | first touch of yesterday's high/low; M5 closes back inside; fade; stop beyond touch + $0.10; 1R; 90 min; forecast agrees >= 50% |
| T0093 | D news-spike fade | 5 min after a high-impact release, move > 2 M5 ATRs: fade; stop beyond spike + $0.10; target half the spike back; 60 min |
| T0094 | E ML quick picker | B + C signals, kept only when LightGBM (quarterly walk-forward on earlier quick trades, purge + 5-day embargo) predicts R after double costs > 0 |
| T0095 | v1.9 + each layer | money test per layer |
| T0096 | v1.9 + all passing layers | every layer that passes A401 together (A1 instead of A0 when both pass) |

The forecast is the A557 LightGBM 24-hour model, quarterly walk-forward, read from the last closed hour.

Costs: the A408 simulator ($0.20 spread, stop checked first inside a minute) plus $0.20 slippage per trade (double
costs) in every figure. Window: 2017 to Dec 2026 out of sample.

A layer passes A401 when it has 200+ trades and average R after double costs above zero before 2018, from 2018 and in
the last two years. It then WINS only if v1.9 + layer beats v1.9 on profit at double costs, has no bigger worst drop,
and has more green days. Reported for every variant: profit, worst drop, green-day share, worst day, last 12 months.

## 3. A559 big-player positioning as a filter on v1.9 (research/whale_positioning.py)

Free public data only:
- CFTC Commitments of Traders, disaggregated futures, COMEX gold (code 088691): managed-money (hedge fund) longs and
  shorts as of Tuesday, published Friday 15:30 New York; used from the Saturday after, never earlier.
- SPDR Gold Shares (GLD) daily tonnes, if the sponsor's history file downloads on the runner; otherwise W3 is skipped
  and the report says so.
- Central-bank buying: World Gold Council publishes it quarterly as reports, not as a free daily feed, so it is a
  reading item for the research agent, not a backtest input.

| Trial | Name | Rule |
|---|---|---|
| T0097 | W1 crowding | skip v1.9 buys when hedge funds' net long (share of open interest) is in its top 10% of the last 3 years; skip sells in the bottom 10% |
| T0098 | W2 follow the funds | skip trades against a strong 13-week change in hedge funds' net long (top or bottom third, thresholds from earlier data only) |
| T0099 | W3 ETF flows | skip buys after a 20-day fall in GLD tonnes larger than 1%; skip sells after a rise larger than 1% |

Win rule, same as A557: more profit, no bigger worst drop, better in 2 of 3 blocks, and at most 4 of 20 random skips
of the same size reach its profit.

## 4. Results (runs 51300307231 and 51302201584; 2017 to Dec 2026, double costs)

v1.9 alone: $9,498, worst drop $2,987, green days 38.5%, worst day -$188; last 12 months $3,384, drop $1,633.

| Variant | Layer alone | v1.9 + layer | Worst drop | Green days | Last 12 months |
|---|---|---|---|---|---|
| A0 session sweep fade | -$1,051 (499 trades, -0.16 R) | $8,424 | $3,001 | 38.6% | $3,207 |
| A1 sweep fade + forecast | -$540 (271, -0.16 R) | $8,939 | $3,001 | 38.4% | $3,214 |
| B M5 pull-back + forecast | -$686 (678, -0.08 R) | $8,825 | $3,011 | 38.7% | $3,425 |
| C prior-day level fade + forecast | -$386 (541, -0.05 R) | $9,196 | $3,049 | 38.7% | $3,502 |
| D news-spike fade | -$122 (33, -0.25 R) | $9,369 | $3,001 | 38.5% | $3,362 |
| E ML quick picker (B + C) | +$86 (215, +0.02 R) | **$9,589** | **$2,987** | 38.7% | **$3,555** (drop $1,429) |

No layer passes A401, so no layer wins. E is the only one that adds money without a bigger drop (+$91 over ten years,
+$171 and a smaller drop in the last 12 months), but on 215 trades and +0.02 R a trade it is too thin to call an edge:
it goes to the forward test (the shadow desk scores it), not to the demo.

Why the quick wins lose: they win about half the time at 1R, so before costs they are near zero. Each trade pays $0.40
(spread + slippage) on a stop of a few dollars on M5, about 0.1 to 0.15 R a trade, and that is the whole loss. v1.9's
trades risk more per trade, so the same cost is a smaller share. Two things that did help: forecast-agreement and the
ML picker cut the loss each time (A0 to A1, B and C to E), and recent years are better for B, C and E than 2017-2020.

Big players (A559), filters on v1.9:

| Rule | v1.9 with the rule | Worst drop | Blocks better | Random skips as good | Verdict |
|---|---|---|---|---|---|
| W1 skip when hedge funds are crowded | $7,413 | $2,837 | 1 of 3 | 15 of 20 | fails |
| W2 follow the 13-week change in hedge funds' position | $6,373 | $2,480 | 0 of 3 | 15 of 20 | fails |
| W3 skip against GLD fund flows | not run | | | | not tested yet |

The trades W1 and W2 skip were winners on average (+0.18 R and +0.14 R): following what hedge funds hold would have
removed good trades. W3 was not tested: the sponsor's history address now returns a PDF, not the data file, so the
test waits for a free daily source of GLD tonnes (queued for the research agent). COT stays in the daily plan as context (where the crowd is), not as a trading rule.
