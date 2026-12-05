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

## 1. Results (run 5 Dec 2026; section 0 pushed first in `158e4f5`, the buildable variant's rule in `50efb77`)

**Short answer: this is the first combination today that beats brain v3 on the account test. The buildable session brain (Donchian H4 in Asia and London, the 12h buy in all sessions, news drift in New York) passed 185 of 186 replayed E8 challenges at 0.50% risk with no failures, in a median of 1.0 year, against 179 passes, 5 failures and 1.6 years for brain v3. It makes more R a year (+13.2R against +10.8R) with a smaller worst drop (16.6R against 26.9R). It is now in the EA and compiles clean. Read it with the warning written before the run: the session split and the news drift were both found in this same data today, the gain comes mostly from 2009–2017, and in 2026 it is slightly negative.**

### 1a. The brains, March 2009–4 Dec 2026; E8 Pro $10K replay from 186 monthly starts (pass / fail / idle or open)

| Brain | Trades | A year | R a year | Worst drop | Years up | 2026 | E8 at 0.50% | Median pass | E8 at 0.30% | Median pass |
|---|---|---|---|---|---|---|---|---|---|---|
| Brain v3 (benchmark) | 1,351 | 76 | +10.8R | 26.9R | 15 of 18 | +8.0R | 179 / 5 / 2 | 1.6 y | 175 / 0 / 11 | 2.8 y |
| Session brain, news at full risk (trial 427) | 1,164 | 65 | +13.3R | 18.6R | 15 of 18 | -1.2R | 181 / 0 / 5 | 1.0 y | 180 / 0 / 6 | 1.8 y |
| Session brain, news at half risk (trial 428) | 1,164 | 65 | +12.0R | 22.5R | 16 of 18 | +1.1R | 180 / 1 / 5 | 1.3 y | 167 / 0 / 19 | 2.4 y |
| **Buildable session brain (trial 429, in the EA)** | 1,240 | 69 | +13.2R | 16.6R | 15 of 18 | -0.8R | 185 / 0 / 1 | 1.0 y | 181 / 0 / 5 | 1.9 y |

- More-money rule (more R a year and no fewer than 179 passes at 0.50%): met by all three session brains.

### 1b. Where the gain is and is not (buildable version against brain v3)

| | To 2017: trades / avg R / R a year | From 2018: trades / avg R / R a year | Last two years: trades / avg R / total |
|---|---|---|---|
| Brain v3 | 675 / +0.111 / +8.5R | 676 / +0.176 / +13.3R | 137 / +0.292 / +39.9R |
| Buildable session brain | 581 / +0.234 / +15.5R | 659 / +0.154 / +11.3R | 137 / +0.284 / +38.9R |

- Before 2018 the session brain earns almost twice what brain v3 does. Since 2018 it earns a little less a year (+11.3R against +13.3R), and over the last two years about the same (+38.9R against +39.9R). 2026: -0.8R against +8.0R, because the news trades lost 6.6R this year.
- What it reliably changes is the shape: fewer trades at the wrong time of day and a third less drawdown, which is what an account with an 8% loss limit rewards. That is why the replay improves even where the yearly profit does not.
- Members: 12h buy 598 trades at +0.146R; Donchian H4 (Asia + London) 316 at +0.326R; news drift (New York) 326 at +0.144R.

### 1c. What was built
- `CMixEngine.mqh`: strategy 22 "News drift" (uses the official US release schedule already in the EA for its news gate, to Dec 2027: 125 minutes after a jobs, CPI or Fed release, if gold moved at least 1 x ATR(14, H1) from 5 minutes before to 120 minutes after, enter with the move, stop 2 x ATR, exit after 24 hours; New York session only); input `inp_DonchLastEntryHour` (15 = Donchian entries in Asia and London only). Both off by default: every older preset behaves as before.
- Compile: `Result: 0 errors, 0 warnings` (Actions run 47546675437).
- `presets/Demo_SessionBrain_10K.set` (0.01 lot) and `presets/E8_Pro_10K_brain.set` rebuilt for the session brain, E8 guard rails unchanged, **log-only**.
- Gate for real orders (A399): compile **pass**; E8 replay **pass**; average R above zero in both halves and the last two years **pass** (+0.234R, +0.154R, +0.284R); two demo weeks matching the simulator **not done**.

### 1d. Limits
- 429 trials to date. The two ingredients that make this brain were discovered in this data on the same day; a combination of in-sample findings always looks better than it will trade. The honest expectation is "about brain v3's profit with a smaller drawdown", not the replay's 185 of 186.
- The EA's news trade needs a price bar exactly 10 minutes before the release and reads the server-to-UTC offset from the terminal; both can only be checked on the demo. The schedule ends in Dec 2027 and must be extended.
- Not in the replay: floating loss, the Friday rule (a jobs-report trade is opened on a Friday and would be closed or cut before the weekend), the EA's open-risk cap.

Run again: `cd 07-trading && python3 research/session_brain.py /tmp/mq/5m /tmp/gold_m1_stitched_srv.parquet` (about 2 minutes). Trade lists: `session-brain-trades-2009-2026.csv`, `session-brain-buildable-trades-2009-2026.csv`. Research only, not investment advice.
