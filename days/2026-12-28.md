# Gold brain, what it learned on 2026-12-28

Read 10 papers, 6 books, 6 GitHub projects, 4 Hugging Face pages; 17 new rules from them, 3016 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 13576 rules, 0 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [Can AI Reduce Risk in Anticipatory Medium-Term Quantitative Trading?](https://arxiv.org/abs/2612.08107) (paper, arXiv, read only, full text): 0 rules, 0 new
- [A Push Down the Mountain: Framing Effects and Internal State Interventions on Collusive Behavior in a Long-Horizon LLM Agent](https://arxiv.org/abs/2611.17515) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Statistical arbitrage in multi-pair trading strategy based on graph clustering algorithms in US equities market](https://arxiv.org/abs/2406.10695) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Profit and loss manipulations by online trading brokers](https://arxiv.org/abs/2107.14055) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Pyramid scheme in stock market: a kind of financial market simulation](https://arxiv.org/abs/2102.02179) (paper, arXiv, read only, full text): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 12% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 14% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 2 rules, 2 new
- [reminiscences of a stock operator (1923), 16% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 1 rules, 1 new
- [EarnForex/Spike-Trader  29 stars](https://github.com/EarnForex/Spike-Trader) (GitHub project, apache-2.0, readme and 0 strategy files): 0 rules, 0 new
- [chrisnov-it/quantumbotx  28 stars](https://github.com/chrisnov-it/quantumbotx) (GitHub project, mit, readme and 3 strategy files): 1 rules, 1 new
- [ezozu/NeuralEdge  26 stars](https://github.com/ezozu/NeuralEdge) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [renkotrading26/xauusd-ticks](https://huggingface.co/datasets/renkotrading26/xauusd-ticks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [addyAIMLprojects/xauusd-ticks](https://huggingface.co/datasets/addyAIMLprojects/xauusd-ticks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [Synchronization Reveals Market Structure That Classical Randomness Tests Cannot Detect](https://arxiv.org/abs/2610.11028) (paper, arXiv, read only, full text): 0 rules, 0 new
- [GA-MSSR: Genetic Algorithm Maximizing Sharpe and Sterling Ratio Method for RoboTrading](https://arxiv.org/abs/2008.09471) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [A note on the theory of fast money flow dynamics](https://arxiv.org/abs/1006.2862) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Finding informed traders in futures and their inderlying assets in intraday trading](https://arxiv.org/abs/1402.6583) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Limit Order Book and its modelling in terms of Gibbs Grand-Canonical Ensemble](https://arxiv.org/abs/1602.06968) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 19% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 21% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 23% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 2 rules, 2 new
- [Don-Gio/QuantumTius  21 stars](https://github.com/Don-Gio/QuantumTius) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [jefrnc/start-your-quant  24 stars](https://github.com/jefrnc/start-your-quant) (GitHub project, mit, readme and 3 strategy files): 0 rules, 0 new
- [FranklineMisango/Algorithmic Trading and HFT Research  23 stars](https://github.com/FranklineMisango/Algorithmic_Trading_and_HFT_Research) (GitHub project, mit, readme and 3 strategy files): 2 rules, 2 new
- [farsadf/xauusd-risk-explainer-qwen3-4b-lora](https://huggingface.co/farsadf/xauusd-risk-explainer-qwen3-4b-lora) (Hugging Face page, mit, its page): 0 rules, 0 new
- [JonusNattapong/xauusd-trading-v4-quantum-daily](https://huggingface.co/JonusNattapong/xauusd-trading-v4-quantum-daily) (Hugging Face page, mit, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| H4 both: breakout n 55; only if trend n 100 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | Pyramid scheme in stock market: a kind of financial market s | +16.0R in 241 trades | dropped: too many losing years; could be luck |
| H1 both: breakout n 20; only if against trend n 50 tf H1; stop 1.5x ATR; lock C; exit none | Pyramid scheme in stock market: a kind of financial market s | +104.6R in 135 trades | dropped: too few trades; too many losing years; could be luck |
| D1 both: momentum n 20; only if momentum n 20 tf D1; stop 2.5x ATR; lock A; exit channel n 10 | Pyramid scheme in stock market: a kind of financial market s | +0.9R in 49 trades | dropped: too few trades; wins too small for its losses; too many losing years; could be luck |
| H4 buy: big bar k 2.0 mode fade; only if against trend n 50 tf D1; stop 1.5x ATR; lock C; exit time bars 24 | reminiscences of a stock operator (1923), 14% read | -16.6R in 78 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 buy: prior level mode follow period day; only if trend n 20 tf H4; stop 2.0x ATR; lock A; exit channel n 10 | reminiscences of a stock operator (1923), 14% read | -34.7R in 742 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: breakout n 55; only if against trend n 20 tf H4; stop 1.5x ATR; lock A; exit none | reminiscences of a stock operator (1923), 16% read | +0.0R in 0 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: band k 2.0 mode follow n 20; only if trend n 200 tf H1; stop 2.0x ATR; lock A; exit none | chrisnov-it/quantumbotx  28 stars | +42.5R in 1410 trades | dropped: wins too small for its losses; could be luck |
| M15 buy: breakout n 20; only if trend n 50 tf D1; stop 1.5x ATR; lock C; exit time bars 12 | reminiscences of a stock operator (1923), 19% read | -629.9R in 2650 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: breakout n 55; only if hours length 8 start 9, trend n 100 tf D1; stop 2.0x ATR; lock A; exit channel n 10 | reminiscences of a stock operator (1923), 19% read | +7.4R in 162 trades | dropped: too many losing years; could be luck |
| H1 both: ma cross fast 10 slow 30; only if momentum n 20 tf H1; stop 1.0x ATR; lock D; exit none | reminiscences of a stock operator (1923), 19% read | -44.1R in 1059 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: breakout n 55; only if trend n 50 tf D1; stop 2.0x ATR; lock A; exit none | reminiscences of a stock operator (1923), 21% read | +4.0R in 35 trades | dropped: too few trades; too many losing years; could be luck |
| H4 both: ma cross fast 20 slow 50; only if trend n 20 tf H4; stop 1.5x ATR; lock C; exit time bars 24 | reminiscences of a stock operator (1923), 21% read | -16.0R in 188 trades | dropped: loses after costs; too many losing years; could be luck |
| M30 both: breakout n 20; only if hours length 4 start 10; stop 1.0x ATR; lock D; exit channel n 10 | reminiscences of a stock operator (1923), 21% read | -220.4R in 1232 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: breakout n 55; only if trend n 200 tf D1; stop 2.0x ATR; lock D; exit none | reminiscences of a stock operator (1923), 23% read | +7.1R in 31 trades | dropped: too few trades; too many losing years; could be luck |
| H4 both: breakout n 100; only if trend n 50 tf H4; stop 1.5x ATR; lock C; exit time bars 48 | reminiscences of a stock operator (1923), 23% read | +19.3R in 257 trades | dropped: too many losing years; could be luck |
| H4 both: band k 2.0 mode follow n 20; only if trend n 50 tf H1; stop 2.0x ATR; lock D; exit time bars 24 | FranklineMisango/Algorithmic Trading and HFT Research  23 st | +52.2R in 516 trades | dropped: could be luck |
| D1 both: momentum n 20; only if trend n 100 tf H4; stop 1.5x ATR; lock A; exit none | FranklineMisango/Algorithmic Trading and HFT Research  23 st | -2.1R in 73 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 81
- too many losing years: 76
- loses after costs: 58
- too few trades: 19
- wins too small for its losses: 6

## Demo trades (real demo record)

18 closed trades since 2026-12-22: 4 winners, 14 losers, net -8.70R. Few trades: a hint, not a proof.

- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: calm market, -8.70R in 18 trades, 14 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
