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
