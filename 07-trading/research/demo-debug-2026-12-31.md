# Every real demo trade opened up, and what the gold brain learns from it (A645), written before any result

Akhil, 31 December 2026: "test with the live data where gold bot is deployed where it wrong where our analysis wrong and hit the sl what is the reason everything needs to debug and add to
gold.braon". Four parts, all in one run. REAL = the demo's own closed trades from the broker's lines (44, 30 November to 31 December, 12 won, 32 lost, -$250.36). SIMULATED = everything else.

**Prices.** OANDA 1-minute gold to 11 December 18:07 UTC. After that no free spot minutes exist, so gold futures minutes from Yahoo are moved onto the broker's prices at the demo's own fills,
as in the audit A598. The best and worst points of the later trades can be off by about a dollar.

**1. What the bot saw.** At each real entry the 103 inputs and the 32 opinions of the brain (trend, order flow, volume profile, order blocks, gaps, VWAP and the rest) are worked out from
closed bars only. The old bot did not write these down; this is what the same charts said, not its log.

**2. Why it lost.** Every losing trade gets one main reason, the first that is true in this order, so the counts add up to all of them. All flags are printed too, because one trade can have several.

| Reason | When it counts |
|---|---|
| Gave back a profit | It was up by half its risk or more, then lost. His stop rule exists for this |
| Stop too tight | The stop was hit, and within 24 hours gold went the trade's way by the whole risk |
| News | A big US release came in the hour before the trade closed or 15 minutes after, or the bot closed it because of news |
| Same losing idea again | The same setup and side had lost in the 24 hours before, or was still open and losing |
| Against the trend | The 4-hour trend and the last 5 days both pointed the other way |
| Late entry | Gold had already moved a full normal day the trade's way in 24 hours |
| Wrong direction | None of these: gold went the other way |

With 32 losers these counts describe what happened. They are too few to prove a rule, so every rule is tested on the past.

**3. The new formula on the same days.** The four-part formula with his exact stop rule, 0.01 lot a trade, over the same dates. For each real trade: did the formula hold the same side, the other
side or nothing at that time, and is that better, the same or worse (within 50 cents).

**4. Each reason as a rule.** On the formula and on today's bot's list, 2013 to 2017, 2018 to 2024 and 2025 to 2026: skip it, and half size instead (his rule is that no trade is skipped, so half
size is the one that fits). Stops 1.5 and 2 times wider with a smaller lot stand for "stop too tight". Each rule counts as a try for the luck line. **Helps** = more profit for each dollar of worst
drop in both 2013 to 2017 and 2018 to 2024. Only such a rule is offered for the gold brain.
