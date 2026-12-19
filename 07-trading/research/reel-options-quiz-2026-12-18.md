# Reel check: "Test your trading skills (Level 1-5)" options quiz, solved and tested (18 Dec 2026 IST)

Asked by Akhil, 18 Dec 2026 23:04 IST, on the third Facebook reel of the day (Kishan Chawla, options-selling quiz):
"Solve them test them and use some skill to ml or check that". Research only, not investment advice. The running gold
bot, its presets, its server and its account are unchanged (07-trading/CLAUDE.md).

## 1. Rules, written before any result (T0050 to T0055)

### Part A: the five quiz cards, checked with numbers (`research/reel_options_quiz.py --maths`)
No market data. Black-Scholes (no dividends), r = 5%, the card's own numbers where it gives them.
1. **IV Rank** (Level 1). Card: IV 45%, 52-week low 15%, high 55% gives 75%, "sell zone" above 50%.
   Check: the formula, and that IV rank differs from IV percentile on a skewed history.
2. **Gamma bomb** (Level 2). Card: gamma of an at-the-money option explodes near expiry; close or roll short options
   21-14 days before expiry. Check: ATM gamma at 45, 21, 14, 7, 1 days; and the loss of a short ATM put from the same
   1% overnight move at 45 vs 7 days.
3. **Delta hedging** (Level 2). Card: short call delta -0.40, buy 40 shares, net delta 0. Check: the share count per
   100-share contract, then 20,000 simulated price paths (GBM, realised vol = implied vol): spread (standard
   deviation) of the seller's profit with no hedge vs a daily delta hedge.
4. **Volatility crush** (Level 3). Card: IV 120% to 45% after earnings; vega -0.10 and a 40-point IV drop "strips
   $4.00". Check: vega x points against a full re-pricing, and the stock move at which the seller stops winning.
5. **Correlation spikes** (Level 3). Card: in a crash correlation goes to about 1 and "everything drops together",
   bonds included. Check on real prices in Part C.

### Part C: real free market data (GitHub runner, yfinance; `--market`)
- Gold's own implied volatility index (CBOE GVZ, `^GVZ`) and VIX (`^VIX`): IV rank and IV percentile today.
- Average pairwise 20-day correlation of daily returns of XLK, XLE, XLF, XLU, TLT (the card's tech, energy, financials,
  utilities, bonds) and GLD, in calm 2019 vs the crashes 2008-10/11, 2020-02-20/04-01 and 2022.

### Part B: would any of the card ideas help the gold bot? (`--bot`, trials T0050-T0055)
Base: the v1.7 trade list exactly as `research/stack_hours_v17.py` builds its "up to 2 per setup, last entry hour 23"
row, on public OANDA 1-minute gold 2016 to today, through the same v1.6 account model ($10K, 0.30% risk x weight,
$150 day stop, 2% open-risk cap). Daily inputs use only the close of the day before the trade's server day.
- **T0050 F1-high**: skip entries when gold's GVZ IV rank (252 trading days) >= 80%.
- **T0051 F1-low**: skip entries when GVZ IV rank <= 20% (the card's "options are cheap" zone).
- **T0052 F2-0**: news window 0 minutes (no event guard) on the lower-frame lists, to measure what the guard v1.7
  already has (120 minutes either side of high-impact US releases) is worth.
- **T0053 F2-240**: news window 240 minutes on the lower-frame lists.
- **T0054 F3-crash**: skip entries when the 20-day correlation of gold and S&P 500 daily returns >= 0.5 AND the
  S&P 500 is 7% or more below its 20-day high (gold falling with stocks in a panic).
- **T0055 F3-corr**: skip entries when the 20-day gold/S&P correlation >= 0.5 alone.

**Pass rule (all three needed):** more profit AND a worst drawdown no larger than v1.7, on 2016-to-today AND on
2025-to-today. A filter that passes goes into a PR as an input that is OFF by default, for Akhil's yes; nothing else
changes. If GVZ or S&P history cannot be fetched, that trial stops as blocked. 6 trials, count 49 -> 55.

## 2. Results (18 Dec 2026, 23:25 IST; workflow run 50351678627, reports/reel-options-quiz-*.json)

### The five cards (Part A maths + Part C real prices)
| Card | Answer | What the numbers showed | Verdict |
|---|---|---|---|
| 1 IV Rank | (45 - 15) / (55 - 15) = **75%**; above 50% options are dear, the seller's zone | Formula right. IV rank is not IV percentile: a calm year with one spike to 55 gives rank 32% but percentile 99.6% for IV 30. Today (18 Dec close): gold's GVZ 27.45, rank 27%, percentile 59%; VIX 17.88, rank 20%, percentile 54% | true, but say which one |
| 2 Gamma bomb | ATM gamma rises as expiry nears; close or roll short options at 21-14 days | ATM gamma 0.056 at 45 days, 0.083 at 21, 0.144 at 7, 0.381 at 1 day: x2.55 from 45 to 7 days (theory sqrt(45/7) = 2.54). Same 3% drop: short ATM put loses $159 at 45 days, $174 at 21, $202 at 7 (per contract); its delta jumps -0.17 vs -0.39 | true |
| 2 Delta hedging | Short call delta -0.40 -> **buy 40 shares** per 100-share contract, net delta 0 | 20,000 paths, 30-day call, realised = implied vol: profit spread $295 naked vs $35 hedged daily (-88%), average about $0 both ways; worst path -$2,115 vs -$246 | true (it removes direction risk, not cost) |
| 3 Volatility crush | Vega -0.10 x 40 points = **$4.00** a share ($400 a contract) | Weekly ATM straddle, IV 120% -> 45% overnight: worth $13.24 before, $4.60 after with no move (seller +$8.64; vega line estimate $8.25). The seller loses once the stock moves more than **13.1%** (+$2.92 at 10%, -$1.87 at 15%) | true only while the move stays inside the implied move |
| 3 Correlation spikes | In a panic, stocks fall together | Average correlation of XLK, XLE, XLF, XLU: 0.36 in calm 2019, **0.82** Sep-Nov 2008, **0.85** Feb-Mar 2020, 0.47 in 2022. Bonds (TLT): +12% in 2008 and +15% in 2020 with negative correlation to the sectors; they fell with stocks only in 2022 (-32%, rates rising) | stocks: true; "bonds drop too": false in 2008 and 2020 |

Outside checks: IV percentile definition (tastylive, "percentage of days over the last 52 weeks that implied
volatility traded below the current level"); "correlation increases in bear markets, but not in bull markets"
(Longin and Solnik, Journal of Finance 56(2), 2001, 649-676); Black-Scholes pinned to Hull's example 15.6
(call 4.76, put 0.81) and 10.4506 in `tests/test_reel_options_quiz.py`. The 21-day rule is tastylive's practice
(enter at about 45 days, manage at 21); the gamma numbers support it, they do not prove it pays.

### Part B: the gold bot (v1.7 replay, OANDA 1-minute gold, $10K, same account model)
The v1.7 row reproduces A497 exactly ($25,452 / $4,478), so the replay is the same bot.

| Trial | 2016-on profit / worst drawdown | 2025-on profit / worst drawdown | Passes |
|---|---|---|---|
| v1.7 (now) | $25,452 / $4,478 | $15,174 / $4,478 | - |
| T0050 skip when GVZ rank >= 80% | $23,184 / $4,652 | $12,367 / $4,652 | no |
| T0051 skip when GVZ rank <= 20% | $6,576 / $3,474 | $2,692 / $2,834 | no |
| T0052 no news window | $24,042 / $4,103 | $15,890 / $4,084 | no |
| T0053 news window 240 minutes | $26,220 / $4,846 | $14,827 / $4,846 | no |
| T0054 gold-stocks panic guard | $24,079 / $4,273 | $14,786 / $4,273 | no |
| T0055 gold-stocks correlation >= 0.5 | $24,406 / $4,631 | $14,832 / $4,631 | no |

**No filter passes; v1.7 stays as it is.** Gold's own implied volatility does not pick the bot's bad days: skipping
high-IV days loses money and adds drawdown; skipping low-IV days cuts drawdown but throws away three quarters of the
profit. The event guard v1.7 already has (no entries 120 minutes either side of US payrolls, ISM and ADP in this
replay) is a trade-off, not a free win: +$1,410 over 2016-on for +$375 of drawdown; a wider window adds profit over
2016-on but more drawdown and less 2025-on profit. The gold/stocks panic guard skips few trades and costs money.

Limits: the full high-impact event file is not in the cloud, so the replay's news gate uses payrolls by rule plus
ISM/ADP (the live bot's calendar has more events); the A443 tree gate is not modelled (same as A497); the demo has run
v1.7 only since 18 Dec 2026, too few trades to test on. Trials 49 -> 55.
