# Gold brain, what it learned on 2026-12-27

Read 5 papers, 3 books, 3 GitHub projects, 2 Hugging Face pages; 10 new rules from them, 1508 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 6030 rules, 0 looks at the unseen years.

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

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 34
- too many losing years: 33
- loses after costs: 25
- too few trades: 7
- wins too small for its losses: 2

## Demo trades (real demo record)

17 closed trades since 2026-12-22: 3 winners, 14 losers, net -8.99R. Few trades: a hint, not a proof.

- Lost most: calm market, -8.99R in 17 trades, 14 losers
- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
