# A391: a 60% win rate, a two-year debug log, and last week trade by trade (5 Dec 2026)

Akhil (5 Dec 2026): "You are lying the numbers ... tweak the whole bot, increase the win % to 60 and do debugging
for last 2 year and show me trade by trade for last 1 week."
Reading taken: (1) find the target at which the 12-hour buy strategy wins at least 60% of its trades and see
whether it still makes money; (2) list every setup of the last two years with what the bot did and why, so the
bot's behaviour can be inspected line by line; (3) list last week's trades; (4) give price-and-time checkpoints
he can compare with his own MT5 chart, so the numbers do not rest on trust.

## 0. Runs and pass rule (written and committed before any result)
Part 1, broker data only (MetaQuotes-Demo 5-minute bars 2004–2026, `research/broker_backtest.py` method, live
gate rules, $0.20 spread, no commission; stress = $0.40 spread + $0.20 a trade): fresh_v long 12h at targets
0.7R and 0.6R. A380/A387/A388 already ran 2R, 1R, 0.75R (59.9% wins) and 0.5R (fails), so the 60% line lies
between 0.75R and 0.5R. 2 new trials (count 348 + 2 = 350).
PASS: win rate at least 60% over all years; average R above zero in 2004–2008, in 2009–2017 and in 2018–2026;
average R above zero at the stress cost over all years. A pass gets a demo preset. A fail is reported as a fail.
Part 2, read-out with no pass rule: the bot with the A389 demo settings (0.01 lot, stops up to $120) on the
minute data from 5 Dec 2024 to 4 Dec 2026, for 2R, 1R and whatever passes part 1: every setup with its outcome
(trade, skipped and why, rejected, cancelled), totals in R and in dollars at 0.01 lot, month by month.
Part 3: the setups and trades of 30 Nov–4 Dec 2026 for the same settings.
Research only, not investment advice.
