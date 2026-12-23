# A562 final gold bot: v2.0 = v1.9 + the advisory desk rule, checked before any real money

23 Dec 2026, IST 16:45. Akhil: "i want one final gold bot because i am planning to add real money". Rules fixed before
the run (trials T0111-T0118). Demo only: nothing here touches real money or switches the demo. No promise of daily profit.

## 1. The candidate

v2.0 = v1.9 (on the demo since 22 Dec) + the advisory desk rule that passed A561 (T0106): skip a trade when the 24-hour
forecast gives its direction under 40%, half size from 40% to 45%. Everything else is v1.9.

## 2. Checks (research/final_round.py, research/copytrade_screen.py)

| Trial | Check |
|---|---|
| T0111 | v2.0 vs v1.9, 2017 to Dec 2026, fixed $10K, costs twice: profit, per year, win rate, worst drop, green days, green months, every year, last 12 months |
| T0112 | costs three times and four times ($0.40 / $0.60 slippage on top of the $0.20 spread) |
| T0113 | broker spread $0.35 instead of $0.20 |
| T0114 | swap: nights held x $50 per lot per night against the trade (an assumption; v2.0 logs the broker's real swap at start) |
| T0115 | Monte Carlo: 5,000 one-year paths of 20-day blocks of real days: profit range, chance of a losing year, worst-drop range |
| T0116 | the 13 Critical Trading daily rules (A249) on XAUUSD daily bars, long or flat, $0.40 a round trip + 3% a year financing |
| T0117 | Turtle breakout (20/10, 55/20 days, 2N stop), long or flat, same costs |
| T0118 | copy-trading screen of the 5 queued live bots from their trade lists: record length, size-up after losses, trades open at once, stop-loss use |

v2.0 is the final candidate only if it beats v1.9 at double AND triple costs with no bigger worst drop. A daily idea joins
only if it passes all A249 gates. A live bot is rebuilt only if its screen is clean.

## 3. Results (run 51310637708; 2017 to Dec 2026, fixed $10K)

Correction to earlier notes: the worst drop quoted since A516 ($2,987 for v1.9) was measured at single costs while the
profit was at double costs. At double costs the worst drop is $3,947 for v1.9 and $3,864 for v2.0 (39% of $10K).

| | v1.9 | v2.0 (v1.9 + desk rule) |
|---|---|---|
| Profit, costs twice | $9,498 | **$10,775** |
| Per year | $957 (9.6%) | **$1,085 (10.9%)** |
| Win rate (trades) | 24.4% | 24.6% |
| Worst drop | $3,947 | **$3,864** |
| Green days / green months | 38.5% / 47.5% | 38.5% / **51.7%** |
| Worst day | -$188 | -$188 |
| Trades a day | 4.52 | 4.12 |
| Costs three times | $5,073 | **$6,885** |
| Costs four times | $649 | **$2,995** |
| Spread $0.35 | $6,180 | **$7,857** |
| Swap $50 a lot a night (assumed) | -$1,714 | **$797** |
| Costs three times + spread $0.35 + swap | -$9,458 | -$6,010 |
| Last 12 months | **$3,366** (drop $1,698) | $2,973 (drop $1,627) |
| Losing years | 2018, 2021 | 2018, 2021 |
| Monte Carlo, one year, costs twice: middle / bad 5% / good 5% | $759 / -$2,058 / $4,149 | **$885 / -$1,705 / $3,969** |
| Chance of a losing year | 33.6% | **29.8%** |
| Worst drop in a year, bad 5% | $2,811 | **$2,455** |

v2.0 beats v1.9 on every cost level and on the Monte Carlo, with a smaller worst drop; it is the final candidate.
It trails v1.9 in the last 12 months (-$393). Its edge is thin: at three times the costs it keeps $694 a year, and swap
decides the rest: trades are held 1.13 nights on average, so a broker charging $50 a lot a night on every trade would
take almost all of it. The broker's real spread, commission and swap must be measured before any real money
(v2.0 logs them when it starts).

The 13 Critical Trading daily rules and the Turtle breakout on XAUUSD: none passes the A249 gates (best: month-end
calendar rule, train Sharpe 0.45, deflated Sharpe 0.91 < 0.95). The 5 live copy-trading bots: all out
(research/validation/copytrade-screen-2026-12-23.md): records of 9 to 21 months, size-up after losses, up to 12 trades
open at once, or most trades without a stop-loss.

Daily profit cannot be promised: v2.0 has green days 38.5% of the time and green months about half the time.

## 4. Real broker costs (23 Dec, v2.0 on the demo since 13:38 server)

v2.0 logged the demo broker's own figures at start: spread 15 points ($0.15), swap long -12.60 and short -4.60 points
($12.60 / $4.60 a lot a night). Re-run (run on commit d331773c), 2017 to Dec 2026, fixed $10K:

| | v1.9 | v2.0 |
|---|---|---|
| Broker costs + $0.20 slippage a trade | $8,439, drop $4,173 | **$9,779 ($985 a year), drop $4,032** |
| Broker costs + $0.40 slippage a trade | $4,014, drop $5,883 | **$5,889, drop $5,301** |
| One year (Monte Carlo): middle / bad 1 in 20 / chance of a losing year | $651 / -$2,130 / 35.6% | **$784 / -$1,769 / 31.9%** |

Swap is far below the $50 assumed, so it no longer decides the edge; slippage does. The real-money broker's figures
still need the same check on its first day.
