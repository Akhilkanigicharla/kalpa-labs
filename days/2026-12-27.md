# Gold brain, what it learned on 2026-12-27

Read 10 papers, 6 books, 6 GitHub projects, 4 Hugging Face pages; 23 new rules from them, 3021 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 7543 rules, 0 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study](https://arxiv.org/abs/2605.04004) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Overreaction as an indicator for momentum in algorithmic trading: A Case of AAPL stocks](https://arxiv.org/abs/2602.18912) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Rise of the Machines? Intraday High-Frequency Trading Patterns of Cryptocurrencies](https://arxiv.org/abs/2009.04200) (paper, arXiv, read only, full text): 1 rules, 1 new
- [Hidden Markov Models Applied To Intraday Momentum Trading With Side Information](https://arxiv.org/abs/2006.08307) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Hyperbolic Geometry of Correlation](https://arxiv.org/abs/2612.20289) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Studies in tape reading (1910), 62% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 2 rules, 2 new
- [Studies in tape reading (1910), 68% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 3 rules, 3 new
- [Studies in tape reading (1910), 74% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 3 rules, 3 new
- [chrism2671/PyTrendFollow  475 stars](https://github.com/chrism2671/PyTrendFollow) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [tschm/cs  48 stars](https://github.com/tschm/cs) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [ArturSepp/TrendFollowingSystems  36 stars](https://github.com/ArturSepp/TrendFollowingSystems) (GitHub project, mit, readme and 2 strategy files): 1 rules, 1 new
- [jstarks/Inkling-2-Mini-Aurora-Quant-Trading-Weight-Space-Programming](https://huggingface.co/jstarks/Inkling-2-Mini-Aurora-Quant-Trading-Weight-Space-Programming) (Hugging Face page, apache-2.0, its page): 0 rules, 0 new
- [talyon/Talyon-Open-Trading-Models](https://huggingface.co/talyon/Talyon-Open-Trading-Models) (Hugging Face page, mit, its page): 0 rules, 0 new
- [LLMs as Automated Trading Strategy Generators](https://arxiv.org/abs/2612.17405) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Convex Modeling of Price Cross-Impact over Time](https://arxiv.org/abs/2609.04712) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Hedging with Sparse Reward Reinforcement Learning](https://arxiv.org/abs/2503.04218) (paper, arXiv, read only, full text): 0 rules, 0 new
- [In-Sample and Out-of-Sample Sharpe Ratios for Linear Predictive Models](https://arxiv.org/abs/2501.03938) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Deep reinforcement learning with positional context for intraday trading](https://arxiv.org/abs/2406.08013) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Studies in tape reading (1910), 80% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 3 rules, 3 new
- [Studies in tape reading (1910), 86% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 3 rules, 3 new
- [Studies in tape reading (1910), 93% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 3 rules, 3 new
- [keptaduona/wickline  536 stars](https://github.com/keptaduona/wickline) (GitHub project, mit, readme and 0 strategy files): 1 rules, 1 new
- [Kernel-Hunter/kandle  86 stars](https://github.com/Kernel-Hunter/kandle) (GitHub project, mit, readme and 0 strategy files): 1 rules, 1 new
- [jasgin/backtrader-backtests  31 stars](https://github.com/jasgin/backtrader-backtests) (GitHub project, mit, readme and 0 strategy files): 2 rules, 2 new
- [Pcitycrypto/xauusd](https://huggingface.co/datasets/Pcitycrypto/xauusd) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [Arpanbh/xauusd-ticks](https://huggingface.co/datasets/Arpanbh/xauusd-ticks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| M15 both: momentum n 20; stop 1.5x ATR; lock A; exit none | Rise of the Machines? Intraday High-Frequency Trading Patter | -2023.6R in 10024 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: streak mode fade n 3; stop 1.5x ATR; lock A; exit none | Studies in tape reading (1910), 62% read | -14.8R in 97 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: breakout n 55; stop 2.0x ATR; lock D; exit channel n 10 | Studies in tape reading (1910), 62% read | -40.2R in 1138 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: breakout n 55; stop 1.0x ATR; lock A; exit none | Studies in tape reading (1910), 68% read | -1989.4R in 6396 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: prior level mode follow period day; stop 1.5x ATR; lock C; exit time bars 24 | Studies in tape reading (1910), 68% read | -75.6R in 2027 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: breakout n 20; only if trend n 50 tf D1; stop 0.75x ATR; lock D; exit channel n 10 | Studies in tape reading (1910), 68% read | +5.6R in 514 trades | dropped: wins too small for its losses; too many losing years; could be luck |
| H1 both: breakout n 20; only if vol rank level 0.5 side above; stop 2.0x ATR; lock D; exit time bars 24 | Studies in tape reading (1910), 74% read | -29.8R in 809 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 sell: breakout n 30; only if against trend n 50 tf H4; stop 1.5x ATR; lock A; exit channel n 10 | Studies in tape reading (1910), 74% read | +0.0R in 0 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H4 buy: breakout n 30; only if trend n 50 tf H4; stop 1.0x ATR; lock C; exit none | Studies in tape reading (1910), 74% read | +9.0R in 286 trades | dropped: wins too small for its losses; too many losing years; could be luck |
| D1 both: ma cross fast 20 slow 50; stop 2.0x ATR; lock A; exit none | ArturSepp/TrendFollowingSystems  36 stars | +2.2R in 17 trades | dropped: too few trades; too many losing years; could be luck |
| M15 both: breakout n 20; only if trend n 50 tf H1; stop 1.0x ATR; lock D; exit time bars 12 | Studies in tape reading (1910), 80% read | -2230.9R in 7383 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: prior level mode follow period day; only if trend n 100 tf H4; stop 0.75x ATR; lock A; exit channel n 10 | Studies in tape reading (1910), 80% read | -340.2R in 1637 trades | dropped: loses after costs; too many losing years; could be luck |
| M30 both: big bar k 2.0 mode follow; only if momentum n 20 tf H1; stop 1.5x ATR; lock C; exit none | Studies in tape reading (1910), 80% read | -58.1R in 1014 trades | dropped: loses after costs; too many losing years; could be luck |
| M30 buy: breakout n 20; only if vol rank level 0.5 side above; stop 1.0x ATR; lock C; exit time bars 12 | Studies in tape reading (1910), 86% read | -207.1R in 1084 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 sell: big bar k 2.0 mode follow; only if trend n 50 tf H1; stop 0.75x ATR; lock A; exit channel n 10 | Studies in tape reading (1910), 86% read | -456.1R in 1243 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: streak mode follow n 3; only if momentum n 20 tf H1; stop 1.5x ATR; lock D; exit none | Studies in tape reading (1910), 86% read | -117.3R in 1623 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: breakout n 55; only if trend n 50 tf H4; stop 1.0x ATR; lock A; exit time bars 24 | Studies in tape reading (1910), 93% read | -1177.0R in 3951 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: big bar k 2.0 mode fade; only if momentum n 20 tf H1; stop 0.75x ATR; lock C; exit channel n 10 | Studies in tape reading (1910), 93% read | -459.8R in 1398 trades | dropped: loses after costs; too many losing years; could be luck |
| M30 both: inside break; only if momentum n 20 tf H1; stop 2.0x ATR; lock D; exit none | Studies in tape reading (1910), 93% read | +110.8R in 1320 trades | dropped: could be luck |
| H1 both: ma cross fast 8 slow 20; stop 1.0x ATR; lock A; exit none | keptaduona/wickline  536 stars | -160.3R in 2062 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: rsi level 30 n 14; stop 2.0x ATR; lock A; exit time bars 12 | Kernel-Hunter/kandle  86 stars | -692.5R in 4527 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: band k 2.0 mode fade n 20; only if adx level 25 side below tf H1; stop 1.5x ATR; lock C; exit none | jasgin/backtrader-backtests  31 stars | -127.7R in 953 trades | dropped: loses after costs; too many losing years; could be luck |
| M30 both: breakout n 20; stop 2.0x ATR; lock A; exit time bars 12 | jasgin/backtrader-backtests  31 stars | -536.8R in 4761 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 47
- too many losing years: 45
- loses after costs: 37
- too few trades: 7
- wins too small for its losses: 2

## Demo trades (real demo record)

17 closed trades since 2026-12-22: 3 winners, 14 losers, net -8.99R. Few trades: a hint, not a proof.

- Lost most: calm market, -8.99R in 17 trades, 14 losers
- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
