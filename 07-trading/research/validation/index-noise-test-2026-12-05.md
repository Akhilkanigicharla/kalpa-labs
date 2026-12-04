# A377: a daily-trading bot whose live trades match its backtest: noise-area momentum on US index CFDs (5 Dec 2026)

Akhil (5 Dec 2026): "I want latest bot with results that match or beat in real time backtest, do whatever it
takes." Earlier the same day: he wants intraday trades every day, not 3 trades a month.
Reading taken: (1) the backtest must be something the live bot can reproduce trade for trade, so only market
orders at fixed clock times, filled at the next minute's open, with costs; (2) the strategy must trade most days;
(3) nothing is promised: it ships only if it passes the rules below.
Why this strategy: A367/A368 found noise-area momentum had a real before-cost edge on gold (+$0.25 to +$0.29/oz)
that gold's cost wiped out. The method was published for the S&P 500 (Zarattini, Aziz, Barbon, "Beat the Market:
An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)", SSRN 4824172), where cost is small next to the
intraday move. E8 and most CFD brokers offer US500 and NAS100.

## Data
HistData M1 index CFD quotes, Hugging Face `elthariel/histdata_fx_1m` (`spxusd`, `nsxusd`), 2010-11-15 to
2025-03-21, 3,696 sessions. The file's "UTC" stamps are New York wall-clock time + 5 h in every month (checked
before any strategy result: the opening-bell volatility peak sits at 09:30–09:34 after subtracting 5 h, in all
12 months, both symbols), so local time = stamp − 5 h. No volume, so the paper's VWAP stop is not used.

## 0. Pass rules (written and committed before any strategy result)
Session 09:30–16:00 New York. Open = the 09:30 bar's open. Sessions with fewer than 300 one-minute bars are skipped.
Noise area at minute t: σ_t = average over the previous 14 sessions of |close_t / open − 1|.
Upper = max(open, previous 16:00 close) x (1 + σ_t); lower = min(open, previous close) x (1 − σ_t).
Checks at 10:00, 10:30, … 15:30 on that minute's close. Flat: long if close > upper, short if close < lower.
In a trade: a long is closed when a check's close is below the upper line (and reversed if below the lower
line); mirror for shorts. Everything is closed at 16:00. Fills: the next minute's open (16:00 exit: the 15:59 close).
Size: 1 x the account in notional, no leverage, no volatility targeting.
Cost per round trip: S&P max(0.5 point, 2 bp of price); Nasdaq max(1.5 points, 2 bp of price). Stress: 2 x.
(The paper assumed about 0.2 bp per side for SPY; this is roughly five times that.)
Halves: 2010–2017 and 2018–2025. Sharpe = daily, √252, all sessions counted.

Trials (3): N-SPX, N-NAS, N-BOTH (half the account on each).
No-edge check first: the same code on each symbol's minute moves with random signs, 3 seeds, zero cost:
daily Sharpe must lie between −0.4 and +0.4 on average.
PASS: at least 300 trades; Sharpe ≥ 0.8 after cost in BOTH halves; Sharpe > 0 at 2 x cost; deflated Sharpe
probability ≥ 0.95 at 148 trials; at least 10 of 15 calendar years positive.
Reported, not trials: 15- and 60-minute check versions; long-only and short-only split; worst day; and the
E8 arithmetic (size at which the worst historical day stays under 1.25% and the worst drawdown under 4%, and
the average year at that size).
If N-BOTH or a single symbol passes: write the EA (market orders only), a Python mirror that replays the same
rules on the broker's own M1 bars, and a test that the two agree. If nothing passes: say so and stop.
Trials count: 145 + 3 = 148.

## 1. Results (`reports/index-noise-2026-12-05.json`; run after section 0 was pushed as 642ac0c)
No-edge check (zero cost, random signs): daily Sharpe S&P −0.52 / +0.32 / −0.29, Nasdaq −0.16 / −0.07 / +0.46;
average −0.04. The simulator is usable.

| Trial | Trades | Days traded | Avg trade after cost | Sharpe | 2010–17 | 2018–25 | At 2 x cost | Years positive | Worst drawdown (1 x) | Pass |
|---|---|---|---|---|---|---|---|---|---|---|
| N-SPX | 2,946 | 61% | −0.01 bp | 0.00 | −0.51 | +0.43 | −0.85 | 5/16 | −25.4% | no |
| N-NAS | 2,881 | 60% | +1.13 bp | 0.31 | −0.51 | +0.97 | −0.58 | 8/16 | −28.3% | no |
| N-BOTH | 5,827 | 72% | +0.28 bp | 0.18 | −0.55 | +0.79 | −0.76 | 5/16 | −23.8% | no |
Before cost the average trade earns +2.45 bp on the S&P and +4.36 bp on the Nasdaq; the assumed cost is 2 to 4 bp.
Deflated Sharpe probability at 148 trials: 0.06, 0.34, 0.19.
Information only: 60-minute checks are a little better (S&P Sharpe 0.20, Nasdaq 0.41, both negative in
2010–2017 and at 2 x cost); 15-minute checks are worse (−0.33, −0.14). Nasdaq long-only Sharpe 0.43.
E8 arithmetic for N-BOTH: to keep the worst drawdown inside 4% the size is 0.17 x the account, which gives
+0.2% a year.

Why it differs from the paper: the paper trades SPY shares at about 0.2 bp a side, uses a VWAP stop (needs
volume, which CFD data lacks) and sizes up to 4 x by volatility. With CFD-level cost and without those, the
edge that remains on these quotes is about the size of the cost.

## 2. Verdict
All 3 fail. No EA was built. Trials count: 148.
