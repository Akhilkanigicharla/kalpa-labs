# A399: quant brain bot made production ready, with the E8 account rules

Akhil, 5 Dec 2026: "Make it production ready for real money and use the same EA account rules I will deploy bot". Reading taken: "EA account rules" = the E8 Pro $10K rules already in `presets/E8_Pro_10K_challenge.set` (the only account rules the EA has); "it" = the brain bot at the last setting he asked for (19 strategies, target 0.3R, A398). If he meant something else, it goes to the CEO queue.

## 0. Rules, written before any result (trial 360)

**Three parts**
1. **Compile**: a GitHub Actions job (`.github/workflows/ea-compile.yml`) installs MetaTrader 5 with MetaQuotes' own installer on a Windows runner and compiles `EA_XAUUSD.mq5` with MetaEditor. Pass = "0 errors" and an `.ex5` file. Every compile error is fixed in this item. This EA has not been compiled since A376.
2. **E8 preset for the brain**: `presets/E8_Pro_10K_brain.set` = the E8 challenge preset's guard rails, unchanged (risk 0.30% a trade, EA day stop 1.5%, day profit cap 2%, closed-loss cap $150, firm limits 2.5% a day and 8% total, weekend budget 1.5%), with the 19 strategies, the brain cut-off and the 0.3R target.
3. **What happens to an E8 account**: the A398 trade list (53,435 trades, target 0.3R, out-of-sample picks) replayed under the E8 rules.

**E8 replay, fixed now**
- Account $10,000. A challenge starts on the first trading day of every month from Jan 2013 to Jun 2026.
- Size as the EA sizes: lots = risk budget / (stop distance + spread), rounded down to 0.01; if that is zero, 0.01 lot is used when it risks no more than 1.5 x the budget, else the trade is skipped. Budget = 0.30% of the current balance.
- EA day rules: no new trade after the day's closed result reaches -$150 or +2% of the day's opening balance.
- E8 rules: **fail** when the balance is at or under $9,200 (8% static loss) or a day's closed loss reaches 2.5% of that day's opening balance; **pass** when the balance reaches $10,800 (8% target). Open (floating) loss is not modelled, which favours the bot.
- A challenge that neither passes nor fails within 12 months is counted as "still open".
- Reported: number of passes, fails, still open; median days to the end; the same for the first and second half of the starts.

**When real orders are allowed (the gate, decided now; it is the repo's own rule in CLAUDE.md 4 and the A376 E8 rule)**
- Compile passes, and
- the E8 replay passes at least half of its challenges and fails fewer than a quarter, and
- the bot's average R is above zero in both halves of the backtest and over the last two years, and
- two weeks on the demo match the simulator trade for trade within the measured spread.
- Until all four hold, the E8 brain preset ships with `inp_DryRun=true`: the EA runs, scores, sizes and logs every order it would send, and sends none. Arming is one line in the preset and is Akhil's to change; the preset header says which line and what the replay showed.

Not investment advice; Claude is not a licensed adviser. No account is bought, no login or key is handled.
