# Gold brain, what it learned on 2026-12-30

Read 6 papers, 4 Hugging Face pages, 3 books; 13 new rules from them, 3012 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 21119 rules, 0 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [Constructing Time-Series Momentum Portfolios with Deep Multi-Task Learning](https://arxiv.org/abs/2306.13661) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Timing Excess Returns A cross-universe approach to alpha](https://arxiv.org/abs/2002.04304) (paper, arXiv, read only, full text): 3 rules, 3 new
- [Slow Momentum with Fast Reversion: A Trading Strategy Using Deep Learning and Changepoint Detection](https://arxiv.org/abs/2105.13727) (paper, arXiv, read only, full text): 3 rules, 3 new
- [Distributional Bayesian Robust Financial Trading with Adversarial Synthetic Market Data](https://arxiv.org/abs/2612.43403) (paper, arXiv, read only, full text): 0 rules, 0 new
- [ParallelLLC/algorithmic trading](https://huggingface.co/ParallelLLC/algorithmic_trading) (Hugging Face page, apache-2.0, its page): 3 rules, 2 new
- [adhistya/Qwen2.5-Trading-Architect-Merged](https://huggingface.co/adhistya/Qwen2.5-Trading-Architect-Merged) (Hugging Face page, apache-2.0, its page): 0 rules, 0 new
- [Refining and Robust Backtesting of A Century of Profitable Industry Trends](https://arxiv.org/abs/2412.14361) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Optimal trend following portfolios](https://arxiv.org/abs/2201.06635) (paper, arXiv, read only, full text): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 44% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 47% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 49% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [tekkick/xauusd-hourly-spread-volatility](https://huggingface.co/datasets/tekkick/xauusd-hourly-spread-volatility) (Hugging Face page, cc-by-4.0, its page): 2 rules, 2 new
- [THULab/xauusd ticks](https://huggingface.co/datasets/THULab/xauusd_ticks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| D1 both: momentum n 60; only if trend n 200 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | Timing Excess Returns A cross-universe approach to alpha | +5.9R in 21 trades | dropped: too few trades; could be luck |
| H4 both: breakout n 55; only if trend n 100 tf D1; stop 1.5x ATR; lock C; exit channel n 10 | Timing Excess Returns A cross-universe approach to alpha | +24.0R in 248 trades | dropped: too many losing years; could be luck |
| H1 both: ma cross fast 10 slow 50; only if momentum n 20 tf H1; stop 2.5x ATR; lock A; exit time bars 12 | Timing Excess Returns A cross-universe approach to alpha | -91.5R in 897 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: momentum n 20; only if against trend n 100 tf D1, trend n 100 tf D1; stop 2.0x ATR; lock A; exit none | Slow Momentum with Fast Reversion: A Trading Strategy Using  | +0.0R in 0 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| M30 both: breakout n 55; only if hours length 4 start 0, momentum n 20 tf H1; stop 1.5x ATR; lock C; exit time bars 24 | Slow Momentum with Fast Reversion: A Trading Strategy Using  | -124.2R in 463 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: big bar k 2.0 mode fade; only if trend n 50 tf H4; stop 1.0x ATR; lock D; exit channel n 10 | Slow Momentum with Fast Reversion: A Trading Strategy Using  | -475.6R in 1843 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: ma cross fast 20 slow 100; stop 2.5x ATR; lock A; exit channel n 10 | ParallelLLC/algorithmic trading | +7.0R in 10 trades | dropped: too few trades; too many losing years; could be luck |
| H1 both: momentum n 20; only if momentum n 20 tf H1; stop 1.5x ATR; lock C; exit none | ParallelLLC/algorithmic trading | -181.8R in 1428 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 buy: breakout n 30; only if against trend n 50 tf H4; stop 2.0x ATR; lock C; exit time bars 24 | reminiscences of a stock operator (1923), 47% read | -49.3R in 250 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 sell: big bar k 2.0 mode follow; only if trend n 100 tf D1; stop 1.5x ATR; lock A; exit channel n 10 | reminiscences of a stock operator (1923), 47% read | +24.0R in 58 trades | dropped: too few trades; could be luck |
| D1 buy: streak mode fade n 4; only if trend n 200 tf D1; stop 1.0x ATR; lock D; exit none | reminiscences of a stock operator (1923), 47% read | -1.1R in 4 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: breakout n 55; only if hours length 4 start 9; stop 2.0x ATR; lock D; exit none | tekkick/xauusd-hourly-spread-volatility | -105.5R in 523 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: big bar k 2.0 mode follow; only if hours length 4 start 9; stop 1.5x ATR; lock C; exit time bars 12 | tekkick/xauusd-hourly-spread-volatility | -37.1R in 643 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 127
- too many losing years: 111
- loses after costs: 82
- too few trades: 35
- wins too small for its losses: 10

## Demo trades (real demo record)

18 closed trades since 2026-12-22: 4 winners, 14 losers, net -8.70R. Few trades: a hint, not a proof.

- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: calm market, -8.70R in 18 trades, 14 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
