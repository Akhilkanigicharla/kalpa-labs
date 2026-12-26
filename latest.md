# Gold brain, what it learned on 2026-12-26

Read 5 papers, 3 books, 2 GitHub projects, 2 Hugging Face pages; 16 new rules from them, 1516 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 4522 rules, 0 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [Is Trend Still Your Friend?: A Microstructural Account of the Demise of Short-Term Trend-Following](https://arxiv.org/abs/2607.01550) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Basis Immunity: Isotropy as a Regularizer for Uncertainty](https://arxiv.org/abs/2511.13334) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Revisiting the Structure of Trend Premia: When Diversification Hides Redundancy](https://arxiv.org/abs/2510.23150) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Revisiting the Excess Volatility Puzzle Through the Lens of the Chiarella Model](https://arxiv.org/abs/2505.07820) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Breaking the Trend: How to Avoid Cherry-Picked Signals](https://arxiv.org/abs/2504.10914) (paper, arXiv, read only, full text): 2 rules, 2 new
- [Studies in tape reading (1910), 43% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 2 rules, 2 new
- [Studies in tape reading (1910), 49% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 3 rules, 3 new
- [Studies in tape reading (1910), 56% read](https://archive.org/details/studiesintaperea00wyckrich) (book, public domain, full text, in parts): 3 rules, 3 new
- [rolling-panda-san/notebooks  793 stars](https://github.com/rolling-panda-san/notebooks) (GitHub project, mit, readme and 0 strategy files): 3 rules, 3 new
- [quantrocket-codeload/trend-day  29 stars](https://github.com/quantrocket-codeload/trend-day) (GitHub project, apache-2.0, readme and 0 strategy files): 3 rules, 3 new
- [theonegareth/GoldPricePredictor](https://huggingface.co/theonegareth/GoldPricePredictor) (Hugging Face page, mit, its page): 0 rules, 0 new
- [nixnub/llama-3-8b-Instruct-bnb-4bit-xauusd](https://huggingface.co/nixnub/llama-3-8b-Instruct-bnb-4bit-xauusd) (Hugging Face page, apache-2.0, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| D1 both: ma cross fast 20 slow 100; stop 2.0x ATR; lock A; exit time bars 24 | Breaking the Trend: How to Avoid Cherry-Picked Signals | +5.2R in 12 trades | dropped: too few trades; too many losing years; could be luck |
| D1 both: momentum n 120; stop 1.5x ATR; lock A; exit time bars 48 | Breaking the Trend: How to Avoid Cherry-Picked Signals | +2.8R in 26 trades | dropped: too few trades; too many losing years; could be luck |
| M15 sell: big bar k 2.0 mode fade; only if trend n 50 tf H4; stop 1.5x ATR; lock C; exit time bars 12 | Studies in tape reading (1910), 43% read | -210.9R in 845 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 buy: breakout n 55; only if trend n 20 tf H4; stop 2.0x ATR; lock A; exit channel n 10 | Studies in tape reading (1910), 43% read | -16.1R in 198 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 buy: breakout n 55; only if vol rank level 0.5 side above; stop 1.5x ATR; lock A; exit time bars 24 | Studies in tape reading (1910), 49% read | -187.0R in 1037 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 buy: prior level mode follow period day; only if trend n 50 tf D1; stop 2.0x ATR; lock C; exit channel n 10 | Studies in tape reading (1910), 49% read | -7.3R in 243 trades | dropped: loses after costs; too many losing years; could be luck |
| M30 sell: breakout n 55; only if vol rank level 0.5 side above; stop 1.0x ATR; lock D; exit none | Studies in tape reading (1910), 49% read | -84.9R in 478 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: breakout n 20; only if trend n 50 tf H4; stop 1.0x ATR; lock D; exit none | Studies in tape reading (1910), 56% read | -1528.6R in 4522 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: big bar k 2.0 mode follow; stop 0.75x ATR; lock A; exit time bars 12 | Studies in tape reading (1910), 56% read | -1359.4R in 3859 trades | dropped: loses after costs; too many losing years; could be luck |
| M15 both: prior level mode follow period day; only if momentum n 20 tf H1; stop 1.5x ATR; lock C; exit time bars 24 | Studies in tape reading (1910), 56% read | -687.4R in 3337 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: breakout n 55; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | rolling-panda-san/notebooks  793 stars | +6.1R in 35 trades | dropped: too few trades; too many losing years; could be luck |
| H4 both: ma cross fast 10 slow 50; stop 1.5x ATR; lock C; exit none | rolling-panda-san/notebooks  793 stars | +53.6R in 244 trades | dropped: could be luck |
| M30 sell: band k 2.0 mode fade n 20; only if against trend n 20 tf H1; stop 1.0x ATR; lock A; exit channel n 10 | rolling-panda-san/notebooks  793 stars | -565.3R in 2491 trades | dropped: loses after costs; too many losing years; could be luck |
| M30 both: breakout n 20; only if hours length 4 start 20; stop 1.0x ATR; lock A; exit none | quantrocket-codeload/trend-day  29 stars | -192.7R in 799 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: momentum n 20; only if hours length 4 start 20; stop 1.5x ATR; lock A; exit none | quantrocket-codeload/trend-day  29 stars | +65.4R in 412 trades | dropped: too many losing years; could be luck |
| M15 both: breakout n 55; only if hours length 6 start 18; stop 2.0x ATR; lock A; exit none | quantrocket-codeload/trend-day  29 stars | -151.2R in 771 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 24
- too many losing years: 23
- loses after costs: 18
- too few trades: 4

## Demo trades (real demo record)

17 closed trades since 2026-12-22: 3 winners, 14 losers, net -8.99R. Few trades: a hint, not a proof.

- Lost most: calm market, -8.99R in 17 trades, 14 losers
- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
