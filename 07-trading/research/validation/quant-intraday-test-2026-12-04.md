# A367: quantitative intraday strategies for gold, from published research (4 Dec 2026)

Akhil (4 Dec 2026): use quantitative trading techniques and do it best.

## Sources (fetched 4 Dec 2026; ideas only, no code copied)
- Gao, Han, Li, Zhou (2018), "Market intraday momentum", Journal of Financial Economics 129(2): the first
  half-hour return measured from the previous close predicts the last half-hour return; Jin et al. (2020,
  J. Futures Markets) find the same in Chinese metal futures.
- Zarattini, Aziz, Barbon (2024/2025), "Beat the Market: An Effective Intraday Momentum Strategy for SPY"
  (SSRN 4824172): "noise area" = open x (1 ± average absolute move from the open to that minute over the last
  14 days); trade a break out of it, trail the boundary, flat at the close.
- Donati & Jung (CBS thesis) and Blose & Gondhalekar (J. Economics and Finance): gold rises in eastern
  hours / overnight and falls in western day hours.
- Bailey & López de Prado: deflated Sharpe ratio (corrects for the number of strategies tried).

## 0. Pass rules (written before any result)
Data: HistData M1 2009-03 to 2026-01 (UTC, converted to New York time with DST). COMEX day session =
08:20–13:30 NY. Cost $0.40/oz per round trip (a flip pays twice); stress 2x. Results in $ per oz per trade
and a daily P&L series (1 oz). Sharpe = annualised daily Sharpe (√252), days with no trade count as 0.

Strategies (fixed list):
- Q1 noise-area momentum (Zarattini et al. adapted): open = price at 08:20 NY; boundaries = max(open, prior
  13:30 price) x (1 + σ_t) and min(open, prior 13:30) x (1 − σ_t), σ_t = mean over the previous 14 days of
  |price at minute t / open − 1|. Checked every 30 min from 08:50 to 13:20: above upper → long, below lower →
  short; an open position exits (or flips) when price closes back beyond its own-side boundary at a check;
  all flat at 13:30.
- Q2 intraday momentum (Gao et al. adapted): sign of the return from prior-day 13:30 to 08:50 NY; trade
  13:00 → 13:30 NY in that direction.
- Q3 walk-forward time-of-day seasonality: for each year, the mean return of every UTC hour over the previous
  5 years; hours with |t| > 2 are traded the next year in the sign of the mean, held one hour (back-to-back
  same-side hours pay one cost).
- Q4 news drift: at each scheduled CPI / jobs / FOMC event, trade at event + 15 min in the direction of the
  move from event − 1 min to event + 15 min; exit at event + 75 min.
- Q5 Asian-session mean reversion (Ornstein–Uhlenbeck style): 19:00–02:00 NY on M5, z = (close − mean of
  48 bars) / std of 48 bars; fade |z| > 2.5 when the 5-day variance ratio VR(12) of M5 returns < 1; exit at
  z = 0, |z| > 4, or after 12 bars.
- Q6 ensemble: Q1–Q5 daily P&L, each scaled by 1 / its trailing 60-day volatility (lagged one day), equal weight.

PASS: at least 300 trades (Q6: 300 days with a position), Sharpe ≥ 0.8 in BOTH halves (2009–2017,
2018–2026), Sharpe > 0 at 2x cost, deflated Sharpe probability ≥ 0.95 with 88 trials (82 earlier + 6 here),
and a 50/50 volatility-matched mix with the bot's daily P&L has a higher Sharpe than the bot alone.

## 1. Results (`reports/quant-intraday-2026-12-04.json`), $ per oz, cost $0.40 round trip
| Strategy | Trades | Before cost $/trade | After cost $/trade | Sharpe | 2009–17 | 2018–26 | Years positive | Pass |
|---|---|---|---|---|---|---|---|---|
| Q1 noise-area momentum | 3,165 | +0.245 | −0.155 | −0.27 | −0.56 | −0.07 | 8/18 | no |
| Q2 intraday momentum | 4,331 | +0.081 | −0.319 | −2.01 | −2.01 | −2.04 | 1/18 | no |
| Q3 time-of-day seasonality | 10,902 | +0.174 | −0.226 | −2.03 | −3.70 | −1.50 | 3/18 | no |
| Q4 news drift | 570 | +0.028 | −0.372 | −0.26 | +0.04 | −0.48 | 6/18 | no |
| Q5 Asian mean reversion | 4,694 | +0.029 | −0.371 | −1.79 | −3.02 | −1.16 | 1/18 | no |
| Q6 ensemble | 4,297 days | — | — | −3.58 | −3.84 | −3.29 | — | no |
Deflated Sharpe probability 0.00 for all (88 trials). Every strategy has a small real edge before cost
(Q1 the largest at $0.245/oz), all smaller than the $0.40 cost. Break-even cost: Q1 $0.245, Q3 $0.174 round trip.
This makes A361 (measure the real broker cost) the deciding question for any intraday gold strategy.
Bot research harness daily Sharpe on the same days: 3.11 (R-based harness, optimistic; see A360 cost warning).

## 2. Verdict
All 6 fail. EA unchanged. Trials count: 88.
