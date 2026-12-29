# Gold brain, what it learned on 2026-12-29

Read 10 papers, 4 Hugging Face pages, 3 books, 1 GitHub project; 18 new rules from them, 3017 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 16593 rules, 0 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [Performance analysis of the optimal strategy under partial information](https://arxiv.org/abs/1510.03596) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Financial Applications of Gaussian Processes and Bayesian Optimization](https://arxiv.org/abs/1903.04841) (paper, arXiv, read only, full text): 2 rules, 2 new
- [Market behavior and performance of different strategy evaluation schemes](https://arxiv.org/abs/1002.4744) (paper, arXiv, read only, full text): 2 rules, 2 new
- [Optimal Dynamic Strategies on Gaussian Returns](https://arxiv.org/abs/1906.01427) (paper, arXiv, read only, full text): 2 rules, 2 new
- [Few-Shot Learning Patterns in Financial Time-Series for Trend-Following Strategies](https://arxiv.org/abs/2310.10500) (paper, arXiv, read only, full text): 2 rules, 2 new
- [reminiscences of a stock operator (1923), 26% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 28% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 2 rules, 2 new
- [reminiscences of a stock operator (1923), 30% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 1 rules, 1 new
- [adhistya/Qwen2.5-Trading-Architect-Merged-Q4 K M-GGUF](https://huggingface.co/adhistya/Qwen2.5-Trading-Architect-Merged-Q4_K_M-GGUF) (Hugging Face page, apache-2.0, its page): 0 rules, 0 new
- [fuchenru/Trading-Hero-LLM](https://huggingface.co/fuchenru/Trading-Hero-LLM) (Hugging Face page, mit, its page): 0 rules, 0 new
- [Using Internal Bar Strength as a Key Indicator for Trading Country ETFs](https://arxiv.org/abs/2306.12434) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Optimizing Returns Using the Hurst Exponent and Q Learning on Momentum and Mean Reversion Strategies](https://arxiv.org/abs/2205.11122) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Gold Standard Pairs Trading Rules: Are They Valid?](https://arxiv.org/abs/2010.01157) (paper, arXiv, read only, full text): 3 rules, 3 new
- [Black was right: Price is within a factor 2 of Value](https://arxiv.org/abs/1711.04717) (paper, arXiv, read only, full text): 3 rules, 3 new
- [Extrapolating the term structure of interest rates with parameter uncertainty](https://arxiv.org/abs/1312.5073) (paper, arXiv, read only, full text): 0 rules, 0 new
- [nieledran/backtesting-engine  23 stars](https://github.com/nieledran/backtesting-engine) (GitHub project, mit, readme and 3 strategy files): 1 rules, 1 new
- [klevai/xauusd-prop-firm-benchmarks](https://huggingface.co/datasets/klevai/xauusd-prop-firm-benchmarks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [ta4500/xauusd](https://huggingface.co/datasets/ta4500/xauusd) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| H4 both: ma cross fast 10 slow 50; stop 2.0x ATR; lock C; exit none | Financial Applications of Gaussian Processes and Bayesian Op | +36.0R in 227 trades | dropped: could be luck |
| M15 both: momentum n 10; only if adx level 20 side above tf H1; stop 1.5x ATR; lock A; exit time bars 24 | Financial Applications of Gaussian Processes and Bayesian Op | -2356.0R in 10701 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 buy: breakout n 55; only if trend n 100 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | Market behavior and performance of different strategy evalua | -0.6R in 142 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: momentum n 20; only if adx level 25 side above tf H1, momentum n 20 tf H1; stop 1.5x ATR; lock C; exit channel n 10 | Market behavior and performance of different strategy evalua | -49.0R in 1031 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: ma cross fast 10 slow 30; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit none | Optimal Dynamic Strategies on Gaussian Returns | +21.3R in 149 trades | dropped: too few trades; could be luck |
| M30 both: band k 2.0 mode fade n 20; only if momentum n 20 tf H1; stop 1.5x ATR; lock C; exit time bars 12 | Optimal Dynamic Strategies on Gaussian Returns | -197.6R in 1488 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: momentum n 250; stop 1.5x ATR; lock C; exit none | Few-Shot Learning Patterns in Financial Time-Series for Tren | -1.9R in 19 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H4 both: ma cross fast 10 slow 50; only if trend n 50 tf D1; stop 2.0x ATR; lock A; exit time bars 24 | Few-Shot Learning Patterns in Financial Time-Series for Tren | +10.2R in 126 trades | dropped: too few trades; could be luck |
| H1 buy: breakout n 20; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | reminiscences of a stock operator (1923), 28% read | -38.4R in 608 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 sell: breakout n 20; only if against trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | reminiscences of a stock operator (1923), 28% read | -53.8R in 526 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: breakout n 55; only if trend n 50 tf H4; stop 2.0x ATR; lock C; exit time bars 24 | reminiscences of a stock operator (1923), 30% read | +19.3R in 338 trades | dropped: too many losing years; could be luck |
| H4 both: ma cross fast 10 slow 30; only if trend n 50 tf H4; stop 2.0x ATR; lock D; exit time bars 24 | Gold Standard Pairs Trading Rules: Are They Valid? | +21.8R in 299 trades | dropped: could be luck |
| D1 both: momentum n 40; only if against trend n 20 tf H4; stop 1.5x ATR; lock C; exit channel n 10 | Gold Standard Pairs Trading Rules: Are They Valid? | +0.4R in 15 trades | dropped: too few trades; too many losing years; could be luck |
| H4 both: breakout n 80; only if trend n 100 tf D1; stop 2.5x ATR; lock A; exit none | Gold Standard Pairs Trading Rules: Are They Valid? | +0.9R in 181 trades | dropped: wins too small for its losses; too many losing years; could be luck |
| D1 both: ma cross fast 20 slow 50; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit none | Black was right: Price is within a factor 2 of Value | +2.2R in 17 trades | dropped: too few trades; too many losing years; could be luck |
| D1 both: band k 2.0 mode fade n 50; only if against trend n 50 tf D1; stop 1.5x ATR; lock C; exit time bars 24 | Black was right: Price is within a factor 2 of Value | -12.4R in 49 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H4 both: breakout n 55; only if momentum n 20 tf H4; stop 1.0x ATR; lock A; exit channel n 10 | Black was right: Price is within a factor 2 of Value | +8.2R in 474 trades | dropped: wins too small for its losses; could be luck |
| H1 both: streak mode fade n 3; stop 2.0x ATR; lock D; exit time bars 6 | nieledran/backtesting-engine  23 stars | -223.3R in 4022 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 99
- too many losing years: 89
- loses after costs: 67
- too few trades: 26
- wins too small for its losses: 8

## Demo trades (real demo record)

18 closed trades since 2026-12-22: 4 winners, 14 losers, net -8.70R. Few trades: a hint, not a proof.

- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: calm market, -8.70R in 18 trades, 14 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
