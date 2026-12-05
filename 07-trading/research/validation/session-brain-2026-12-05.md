# A419: the session brain: each session trades only what works in it

Akhil, 5 Dec 2026: "Combine all the best ... profit in all the time zones and build a full and final production grade real money quantitative brain bot".

## 0. Rules, written before any result (trials 427 to 428)

**What today's results say, session by session (server time)**
- Asia (00:00–09:59) and London (10:00–15:59): brain v3's entries make +0.229R here (A411, both halves).
- New York (16:00–23:59): brain v3's entries make +0.003R. The only rule with a result in this session is the news drift (A410: +0.129R overall, almost all its entries in New York hours, fading since 2018).
- Not included, because they lose or break even after the spread: every M15/M5 rule with a high win rate (A396, A398, A416), opening-range breakouts, mean reversion, the forecasting brain. A strategy that breaks even adds trades and drawdown, not profit. The M15 entry / H4 exit rule (A414) and the H1 and M30 trend rules are profitable alone but are the same bet as H4 and failed the account test (A406, A413, A414).

**The session brain**
- Asia and London: the 12h buy and Donchian H4, entries in those sessions only.
- New York: the news drift only.
- Two sizes for the news trades, both reported: full risk (trial 427) and half risk (trial 428).

**Test**: E8 Pro $10K replay with risk weights (A414), 186 monthly starts Jan 2010–Jun 2025, 60-day rule on, at 0.50% and 0.30% base risk. Benchmark = brain v3 as it is.

**More-money rule (A406)**: more risk-weighted R a year than brain v3 **and** no fewer than 179 of 186 passes at 0.50%.

**The final bot (decided now)**: if a session brain meets the rule it becomes the final brain and its two parts not yet in the EA (the session switch, the news trade) are built, compiled and tested before any preset is offered. If neither meets it, brain v3 is the final brain and the E8 preset built in A414 is the final bot. Either way the gate for real orders is unchanged (A399): the fourth item, two demo weeks that match the simulator, cannot be met from here. Until it is, the E8 preset stays log-only.

In-sample warning, said now: the session split and the news drift were both found in this data today; a pass here is weaker evidence than its numbers look.

Research only, not investment advice.

### Added after the first run, before its own result (trial 429): the version the EA can run exactly
The first run's session brain meets the rule. Building it showed one part the EA cannot do as tested: the 12h strategy uses resting limit orders that wait up to 10 days, and "entered in Asia or London" was measured at the fill, so the EA would have to pull and restore those orders at every session change. **Variant to build**: Donchian H4 entries in Asia and London only (a market order, so the session is known when it is sent); the 12h buy in all sessions as it runs today; news drift in New York at full risk. Same test, same more-money rule. If this variant does not meet the rule, nothing is built and brain v3 stays.
