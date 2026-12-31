# Let the winners run: chosen by what is known at entry (31 December 2026)

Why: the audit of 31 December (branch `audit/gold-demo-vs-test-2026-12-31`) found that in the simulated list of 2018 to 2026 the trades held a day or longer made +$43,830 and the shorter ones lost $31,839.
That split is made after the fact: nobody knows at entry how long a trade will last. This test uses only what is known at entry. Nothing here touches the bot, its presets or its account.

## Settings, written before any result (code: `fb_runners.py`)
- **Trades:** the 26,000 or so signals of the final brain's own list, 2010 to 11 December 2026, with the broker's costs doubled, overnight swap, lot steps of 0.01 and the bot's account rules on a fixed $10,000.
- **Which trades (3):** the H1 and H4 breakouts; all trend setups (those, the M30 and Williams breakouts, news drift, the H12 level setup, both pullbacks); every setup.
- **Trend strength (4), from yesterday's closed day:** no filter; price on the trade's side of its 50-day average; the same with ADX(14) of 25 or more; on the trade's side of the price a year ago.
- **Exit (6):** the setup's own exit; first stop left alone and out after 1 week or 4 weeks (a trade in loss then waits for its stop or for entry plus costs); stop trailing the best price at 3, 5 or 8 daily ATR, nothing else.
- 3 x 4 x 6 = 72 settings, all counted. Akhil's exact rule (stop to entry plus costs at half the risk, then steps) runs on the same trades beside them.

## How one is chosen, and the marks
- **Choose on 2010 to 2017:** at least 150 trades, a profit at double costs, 5 or more good years of 8; of those, the highest t-value of the weekly results. One setting, no second try.
- **Check on 2018 to 2024, one look:** profit, profit factor of at least 1.10, 5 or more good years of 7, better than his rule on the same trades, better than 95 of 100 copies with the same trades on random days. It must also stay
  in profit without its best 1% of trades; if only that fails, it is said plainly and the last years are still opened.
- **2025 to 2026 are opened once,** only for a setting that gets that far.
- A win counts only from a quarter of the trade's risk, after costs. Smaller plus results are listed as tiny wins.

## What this can't settle
- The setups themselves were picked over the years by looking at this same price history, so 2018 to 2024 is not fully unseen.
- Gold rose from about $1,100 to over $3,500 in these years. Holding buys longer earns from that rise, so buys and sells are shown apart.
- A loose stop breaks his rule that a trade in profit must not close at a loss. How often that happens is counted. It could only go to the demo on his own yes.

## Result (run 52953717599, 31 Dec 2026, simulated)

Chosen on 2010 to 2017: every setup, only with the 12-month trend, the stop left alone for one week (+$9,834, 4,651 trades, t 1.96; luck line for 72 tries 2.41).

| 2018 to 2024, $10,000, double costs | Trades | Wins (a quarter of the risk or more) | Tiny wins | Losers | Result | Worst drop | Profit factor | Good years |
|---|---|---|---|---|---|---|---|---|
| Let it run a week | 3,911 | 524 (13%) | 17 | 3,370 | +$1,982 | $5,054 | 1.07 | 4 of 7 |
| His exact steps, same trades | 4,602 | 756 (16%) | 2,147 | 1,699 | -$1,492 | $2,095 | 0.88 | 2 of 7 |

At normal costs: +$3,177 against -$106. **Failed**: profit factor under 1.10, four good years, the best 1% of trades carry it (without them -$6,510), and the same trades on
random days do as well (it beats 42 of 100). So holding longer earns from gold's long trend and not from the entries. The longest run of losers was 174. 2025 to 2026 was not opened.
