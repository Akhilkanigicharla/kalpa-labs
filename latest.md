# Gold brain, what it learned on 2026-12-30

Read 11 papers, 6 Hugging Face pages, 6 books, 3 GitHub projects; 35 new rules from them, 4533 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 22640 rules, 0 looks at the unseen years.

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
- [Cross-Market Alpha: Testing Short-Term Trading Factors in the U.S. Market via Double-Selection LASSO](https://arxiv.org/abs/2601.06499) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Market information of the fractional stochastic regularity model](https://arxiv.org/abs/2409.07159) (paper, arXiv, read only, full text): 0 rules, 0 new
- [From microscopic price dynamics to multidimensional rough volatility models](https://arxiv.org/abs/1910.13338) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Is Factor Momentum More than Stock Momentum?](https://arxiv.org/abs/2009.04824) (paper, arXiv, read only, full text): 3 rules, 3 new
- [Compounding Effects in Leveraged ETFs: Beyond the Volatility Drag Paradigm](https://arxiv.org/abs/2504.20116) (paper, arXiv, read only, full text): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 51% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 1 rules, 1 new
- [reminiscences of a stock operator (1923), 54% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 56% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [Krexind/quant-trading  47 stars](https://github.com/Krexind/quant-trading) (GitHub project, mit, readme and 1 strategy files): 3 rules, 3 new
- [josephchenhk/qtrader strategies  38 stars](https://github.com/josephchenhk/qtrader_strategies) (GitHub project, apache-2.0, readme and 0 strategy files): 0 rules, 0 new
- [zihhn/Kairos-v2  34 stars](https://github.com/zihhn/Kairos-v2) (GitHub project, mit, readme and 2 strategy files): 3 rules, 3 new
- [JonusNattapong/xauusd-trading-ai-smc-v2](https://huggingface.co/JonusNattapong/xauusd-trading-ai-smc-v2) (Hugging Face page, mit, its page): 3 rules, 3 new
- [JonusNattapong/xauusd-trading-v4-quantum-hourly](https://huggingface.co/JonusNattapong/xauusd-trading-v4-quantum-hourly) (Hugging Face page, mit, its page): 0 rules, 0 new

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
| H1 sell: momentum n 5; only if against trend n 20 tf H1; stop 1.5x ATR; lock A; exit time bars 12 | Is Factor Momentum More than Stock Momentum? | -194.5R in 1650 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 buy: momentum n 60; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit channel n 10 | Is Factor Momentum More than Stock Momentum? | +2.5R in 13 trades | dropped: too few trades; too many losing years; could be luck |
| D1 both: breakout n 20; only if momentum n 20 tf D1; stop 2.5x ATR; lock C; exit none | Is Factor Momentum More than Stock Momentum? | +7.5R in 44 trades | dropped: too few trades; too many losing years; could be luck |
| H4 buy: breakout n 55; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | Compounding Effects in Leveraged ETFs: Beyond the Volatility | -7.9R in 161 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 sell: breakout n 100; only if against trend n 20 tf H4; stop 1.5x ATR; lock C; exit time bars 12 | Compounding Effects in Leveraged ETFs: Beyond the Volatility | +0.0R in 0 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: momentum n 20; only if momentum n 20 tf D1; stop 1.0x ATR; lock A; exit none | Compounding Effects in Leveraged ETFs: Beyond the Volatility | -207.1R in 1998 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: breakout n 55; stop 1.5x ATR; lock D; exit none | reminiscences of a stock operator (1923), 51% read | +29.7R in 323 trades | dropped: could be luck |
| H4 both: breakout n 80; only if trend n 100 tf D1; stop 2.0x ATR; lock D; exit channel n 20 | reminiscences of a stock operator (1923), 54% read | +20.5R in 190 trades | dropped: could be luck |
| D1 both: ma cross fast 10 slow 50; only if trend n 50 tf D1; stop 2.5x ATR; lock C; exit time bars 24 | reminiscences of a stock operator (1923), 54% read | -1.7R in 17 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: momentum n 60; only if trend n 20 tf H4; stop 1.5x ATR; lock A; exit none | reminiscences of a stock operator (1923), 54% read | -8.6R in 958 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: breakout n 55; only if momentum n 20 tf H1, trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | reminiscences of a stock operator (1923), 56% read | +17.1R in 278 trades | dropped: too many losing years; could be luck |
| H1 both: big bar k 2.0 mode follow; only if momentum n 20 tf H1; stop 1.5x ATR; lock A; exit time bars 12 | reminiscences of a stock operator (1923), 56% read | -28.8R in 985 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: momentum n 20; only if adx level 20 side above tf D1, trend n 100 tf D1; stop 2.5x ATR; lock C; exit channel n 10 | reminiscences of a stock operator (1923), 56% read | +4.4R in 13 trades | dropped: too few trades; too many losing years; could be luck |
| H1 both: ma cross fast 10 slow 30; stop 2.0x ATR; lock D; exit none | Krexind/quant-trading  47 stars | +67.5R in 829 trades | dropped: too many losing years; could be luck |
| M15 both: session break length 1 mode follow start 2 window 2; only if trend n 50 tf D1; stop 1.5x ATR; lock C; exit time bars 24 | Krexind/quant-trading  47 stars | -183.2R in 932 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: breakout n 55; only if momentum n 20 tf H4; stop 2.5x ATR; lock A; exit channel n 10 | Krexind/quant-trading  47 stars | -4.9R in 297 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: breakout n 55; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit none | zihhn/Kairos-v2  34 stars | +70.5R in 532 trades | dropped: could be luck |
| H4 both: ma cross fast 20 slow 50; only if trend n 20 tf H1; stop 1.5x ATR; lock C; exit time bars 24 | zihhn/Kairos-v2  34 stars | -12.3R in 178 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: momentum n 20; only if adx level 20 side above tf H4; stop 2.0x ATR; lock A; exit channel n 10 | zihhn/Kairos-v2  34 stars | -2.9R in 51 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H4 both: ma cross fast 20 slow 50; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit none | JonusNattapong/xauusd-trading-ai-smc-v2 | +43.0R in 95 trades | dropped: too few trades; could be luck |
| M15 both: breakout n 55; only if momentum n 20 tf H1; stop 1.5x ATR; lock C; exit time bars 12 | JonusNattapong/xauusd-trading-ai-smc-v2 | -889.7R in 4556 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: momentum n 20; only if adx level 20 side above tf H4; stop 2.5x ATR; lock A; exit channel n 10 | JonusNattapong/xauusd-trading-ai-smc-v2 | -15.0R in 1464 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 149
- too many losing years: 129
- loses after costs: 95
- too few trades: 42
- wins too small for its losses: 10

## Demo trades (real demo record)

18 closed trades since 2026-12-22: 4 winners, 14 losers, net -8.70R. Few trades: a hint, not a proof.

- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: calm market, -8.70R in 18 trades, 14 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
