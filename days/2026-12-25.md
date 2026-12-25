# Gold brain, what it learned on 2026-12-25

Read 5 papers, 3 books, 3 GitHub projects, 2 Hugging Face pages; 5 new rules from them, 1504 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 1504 rules, 0 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [Engineered Price Integration and Locally Formed Trading: Evidence from Onchain Perpetuals](https://arxiv.org/abs/2612.34649) (paper, arXiv, read only, full text): 3 rules, 3 new
- [Forecast-to-Fill: Benchmark-Neutral Alpha and Billion-Dollar Capacity in Gold Futures  2015-2025](https://arxiv.org/abs/2511.08571) (paper, arXiv, read only, full text): 1 rules, 1 new
- [Bootstrapping Liquidity in BTC-Denominated Prediction Markets](https://arxiv.org/abs/2509.11990) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Bitcoin Gold, Litecoin Silver:An Introduction to Cryptocurrency's Valuation and Trading Strategy](https://arxiv.org/abs/2308.00013) (paper, arXiv, read only, full text): 0 rules, 0 new
- [The Efficient Market Hypothesis for Bitcoin in the context of neural networks](https://arxiv.org/abs/2208.07254) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Studies in tape reading (1910), 6% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 0 rules, 0 new
- [Studies in tape reading (1910), 12% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 0 rules, 0 new
- [Studies in tape reading (1910), 19% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 0 rules, 0 new
- [zero-was-here/tradingbot  247 stars](https://github.com/zero-was-here/tradingbot) (GitHub project, mit, readme and 3 strategy files): 1 rules, 1 new
- [foeed/FvgGold-EA  77 stars](https://github.com/foeed/FvgGold-EA) (GitHub project, mit, readme and 1 strategy files): 0 rules, 0 new
- [ashikscreativemath-commits/Paldo-ALM  25 stars](https://github.com/ashikscreativemath-commits/Paldo-ALM) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [CarlosSilva1/xauusd-ticks](https://huggingface.co/datasets/CarlosSilva1/xauusd-ticks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [Junsoo1/xauusd-ticks](https://huggingface.co/datasets/Junsoo1/xauusd-ticks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| M15 both: breakout n 55; only if hours length 4 start 0, trend n 50 tf H4; stop 1.5x ATR; lock A; exit time bars 24 | Engineered Price Integration and Locally Formed Trading: Evi | -184.6R in 669 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 buy: streak mode follow n 4; only if trend n 50 tf H4; stop 2.0x ATR; lock C; exit channel n 10 | Engineered Price Integration and Locally Formed Trading: Evi | -47.3R in 577 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 sell: momentum n 20; only if adx level 20 side above tf H4; stop 2.5x ATR; lock D; exit none | Engineered Price Integration and Locally Formed Trading: Evi | +17.8R in 182 trades | dropped: too many losing years; could be luck |
| D1 buy: ma cross fast 20 slow 50; only if momentum n 20 tf D1, trend n 20 tf D1; stop 1.5x ATR; lock C; exit time bars 48 | Forecast-to-Fill: Benchmark-Neutral Alpha and Billion-Dollar | -1.1R in 10 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| M30 both: breakout n 20; only if trend n 50 tf D1; stop 1.5x ATR; lock D; exit none | zero-was-here/tradingbot  247 stars | -362.2R in 1955 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- too many losing years: 5
- could be luck: 5
- loses after costs: 4
- too few trades: 1

## Demo trades (real demo record)

17 closed trades since 2026-12-22: 3 winners, 14 losers, net -8.99R. Few trades: a hint, not a proof.

- Lost most: calm market, -8.99R in 17 trades, 14 losers
- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
