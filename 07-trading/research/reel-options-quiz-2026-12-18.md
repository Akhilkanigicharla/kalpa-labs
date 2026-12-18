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

## 2. Results
(filled in after the runs)
