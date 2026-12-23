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

## 3. Results

(filled in when the run finishes)
