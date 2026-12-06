# A435: which prop firm's rules fit the gold bot best (rules written before any result)

Akhil, 7 Dec 2026: "check any other trading challenges out there in the world and check all the strategies and methods and rules they follow"; asked to order the jobs, he chose: prop-firm comparison, then Williams into the EA (A434), then an order-flow test. Research only, not investment advice; nothing here is a reason to buy a challenge.

## 0. Rules (pushed before any result)

**Firm rules used (read 7 Dec 2026; firm's own page where it had the rule, a second source otherwise; marked):**

| Firm and program | Target | Daily loss | Max loss | Other | Payout |
|---|---|---|---|---|---|
| E8 Pro (as A422) | 8% | 2.5%, terminate | 8% static; moves to the start balance after the first payout | 2% daily profit cap, excess removed; 60 idle days | any day from 1% profit, 50% of it paid, 80% share |
| FTMO 2-Step (ftmo.com, ftmo.oanda.com) | 10%, then 5% | 5% of initial capital below the day's start balance, terminate | 10% static | 4 trading days a phase; no time limit; Swing account (weekend holds allowed) | first request 14 days after the first funded trade, then on demand (on-demand modelled as every 14 days); 80% share; fee refunded with the first reward (second sources) |
| FTMO 1-Step (FTMO OANDA page + second sources) | 10% | 3%, terminate | 10% trailing on end-of-day closing balance | Best Day: no day above 50% of the profit from winning days (for the pass and for each reward) | day 14, then every 14 days; 90% share; no refund |
| The5ers Hyper Growth (the5ers.com, 25 Jun 2026) | 10% | 3% pause: no new trades that day, account survives | 6% static from initial balance | no minimum days; account closes after 30 inactive days | bi-weekly, minimum $150; 50% starting share; first-payout timing not on the page (assumed: 14 days after the funded start) |
| The5ers High Stakes (the5ers.com) | 8%, then 5% (the page also says 10%; 8% used) | 5%, terminate | 10% static | 3 profitable days a step, each at least 0.5% | bi-weekly, minimum $150; 80% share; first payout assumed 14 days after funded start |

**Funded stage, all firms:** fresh account one day after the last phase; a payout takes all profit above the start balance (E8: half, as its rule says), balance back to start; loss limits stay where the firm puts them (E8 moves the floor up; the others keep theirs); 3 years from the challenge start.

**Brains (all already built):** release v1.0.1; v1.0.1 + Williams volatility breakout (A433); v1.0.1 with the 12h buy run on a trailing stop (A430 "let the 12h buy run"). Risk 0.30% and 0.50% a trade. $10K account (all firms offer it except The5ers Hyper Growth, where $10K is one of the sizes). Same EA limits as the release (EA day stop 1.5%, 2% open-risk cap, lot cap).

**Grid:** 5 firm programs x 3 brains x 2 risk levels = 30 settings; trials 527 to 556 (the brains are fixed; only the pairing is new).

**Starts:** first trading day of every month, Jan 2010 to Nov 2023.

**Measures:** share with a first payout within 8 weeks, 6 months and 3 years; share lost with nothing paid; median days to first payout; mean paid to the trader in 3 years (before fees; fees listed where the firm's page shows them).

**Pick rule:** among settings with lost-with-nothing at or below 10%, the highest mean paid in 3 years; reported also: the fastest median first payout among them.

**What ships:** if the pick is on a firm other than E8 and its rules can be met by the EA's existing guard settings (daily loss, max loss, profit cap off, lot cap), a log-only preset for that firm and size. Best Day (FTMO 1-Step) is not in the EA: a pick there gets no preset until it is. Buying a challenge is Akhil's decision.

**Known limits:** rule details where the pages were silent are assumptions listed above; no floating loss; one-off events (rule changes, firm closure) not modelled.

## 1. Results (run 7 Dec 2026; section 0 pushed first in `993941c`)

**Short answer: no firm and no brain pays within 8 weeks (at most 1 of 167 starts). By the rule the pick is v1.0.1 + Williams on The5ers High Stakes at 0.50% (mean $1,375 paid per $10K start in 3 years, 16 of 167 lost). Close behind and safer: the same brain on FTMO 2-Step at 0.50% ($1,269, 8 lost) and on FTMO 1-Step at 0.30% ($870, 0 lost). Every top row needs the Williams breakout, which is not in the EA yet (A434), so no preset ships now.**

### 1a. All 30 settings ($10K; 167 monthly starts Jan 2010 to Nov 2023, 3 years; counts of starts)

| Brain | Firm | Risk | Passed | Withdrew | Lost with nothing | Paid within 8 weeks | Paid within 6 months | Median days to first payout | Mean paid |
|---|---|---|---|---|---|---|---|---|---|
| v1.0.1 | E8 Pro | 0.30% | 126 | 80 | 0 | 0 | 0 | 817 | $37 |
| v1.0.1 | E8 Pro | 0.50% | 137 | 120 | 0 | 0 | 5 | 606 | $101 |
| v1.0.1 | FTMO 2-Step | 0.30% | 19 | 12 | 0 | 0 | 0 | 1026 | $9 |
| v1.0.1 | FTMO 2-Step | 0.50% | 97 | 92 | 0 | 0 | 0 | 721 | $226 |
| v1.0.1 | FTMO 1-Step | 0.30% | 95 | 77 | 0 | 0 | 0 | 834 | $129 |
| v1.0.1 | FTMO 1-Step | 0.50% | 152 | 135 | 0 | 0 | 2 | 585 | $595 |
| v1.0.1 | The5ers Hyper Growth | 0.30% | 95 | 63 | 1 | 0 | 0 | 840 | $69 |
| v1.0.1 | The5ers Hyper Growth | 0.50% | 150 | 114 | 33 | 0 | 1 | 584 | $338 |
| v1.0.1 | The5ers High Stakes | 0.30% | 44 | 15 | 11 | 0 | 0 | 987 | $18 |
| v1.0.1 | The5ers High Stakes | 0.50% | 115 | 92 | 0 | 0 | 0 | 724 | $305 |
| v1.0.1 + Williams | E8 Pro | 0.30% | 152 | 149 | 0 | 0 | 10 | 527 | $248 |
| v1.0.1 + Williams | E8 Pro | 0.50% | 145 | 139 | 27 | 0 | 26 | 340 | $188 |
| v1.0.1 + Williams | FTMO 2-Step | 0.30% | 111 | 107 | 0 | 0 | 0 | 686 | $428 |
| v1.0.1 + Williams | FTMO 2-Step | 0.50% | 148 | 148 | 8 | 0 | 5 | 595 | $1,269 |
| v1.0.1 + Williams | FTMO 1-Step | 0.30% | 150 | 150 | 0 | 0 | 8 | 580 | $870 |
| v1.0.1 + Williams | FTMO 1-Step | 0.50% | 144 | 144 | 23 | 1 | 22 | 362 | $1,726 |
| v1.0.1 + Williams | The5ers Hyper Growth | 0.30% | 150 | 147 | 0 | 0 | 5 | 609 | $483 |
| v1.0.1 + Williams | The5ers Hyper Growth | 0.50% | 140 | 121 | 43 | 1 | 19 | 367 | $656 |
| v1.0.1 + Williams | The5ers High Stakes | 0.30% | 133 | 111 | 0 | 0 | 0 | 735 | $536 |
| v1.0.1 + Williams | The5ers High Stakes | 0.50% | 146 | 145 | 16 | 0 | 8 | 549 | $1,375 |
| v1.0.1, 12h buy runs | E8 Pro | 0.30% | 113 | 66 | 0 | 0 | 0 | 824 | $42 |
| v1.0.1, 12h buy runs | E8 Pro | 0.50% | 93 | 69 | 32 | 0 | 0 | 665 | $43 |
| v1.0.1, 12h buy runs | FTMO 2-Step | 0.30% | 29 | 22 | 0 | 0 | 0 | 940 | $49 |
| v1.0.1, 12h buy runs | FTMO 2-Step | 0.50% | 112 | 94 | 6 | 0 | 0 | 725 | $274 |
| v1.0.1, 12h buy runs | FTMO 1-Step | 0.30% | 114 | 81 | 0 | 0 | 0 | 834 | $159 |
| v1.0.1, 12h buy runs | FTMO 1-Step | 0.50% | 145 | 135 | 21 | 0 | 3 | 553 | $696 |
| v1.0.1, 12h buy runs | The5ers Hyper Growth | 0.30% | 85 | 51 | 46 | 0 | 0 | 826 | $93 |
| v1.0.1, 12h buy runs | The5ers Hyper Growth | 0.50% | 100 | 85 | 77 | 0 | 1 | 539 | $317 |
| v1.0.1, 12h buy runs | The5ers High Stakes | 0.30% | 51 | 16 | 46 | 0 | 0 | 873 | $69 |
| v1.0.1, 12h buy runs | The5ers High Stakes | 0.50% | 91 | 71 | 50 | 0 | 0 | 721 | $317 |

### 1b. What the table says
- **8 weeks is out of reach everywhere.** The fastest first payouts come a median of about a year after the start; within 6 months at most 26 of 167 (E8 with Williams at 0.50%, which loses 27 accounts).
- **E8's daily profit cap is the main brake.** The same Williams brain pays $248 a start on E8 at 0.30% and $870 on FTMO 1-Step at 0.30%, both with no account lost; at 0.50% FTMO 2-Step pays $1,269 against E8's $188.
- **Williams is what makes the money** on every firm: v1.0.1 alone never pays more than $595 a start (FTMO 1-Step at 0.50%).
- **Tight loss limits punish the trailing 12h buy:** The5ers Hyper Growth (6% max) loses 46 to 77 accounts with it.
- Fees are not counted. FTMO's own page lists the $10K 2-Step from €89, refunded with the first reward.

### 1c. What ships
- Nothing yet: the pick and the runners-up all use the Williams breakout, which the EA cannot trade until A434. After A434 compiles and matches its test, a log-only preset for the pick (and FTMO 2-Step as the safer runner-up) can be added; buying a challenge stays Akhil's decision.

### 1d. Limits
- 556 trials to date. Firm rules where the page was silent are assumptions (section 0), chiefly The5ers' first-payout timing and High Stakes' 8% target; the pick sits on those assumptions, so FTMO 2-Step (rules from FTMO's own pages) is the safer reading.
- The Williams brain's result at 0.50% on E8 $100K failed A433's rule; here it is tested afresh on $10K, but it is still the same data.

Run again: `cd 07-trading && python3 research/prop_firms.py` (about 5 minutes). Research only, not investment advice.
