# Gold brain, what it learned on 2027-01-01

Read 10 papers, 6 books, 4 Hugging Face pages; 9 new rules from them, 3009 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 30168 rules, 1 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [On statistical arbitrage under a conditional factor model of equity returns](https://arxiv.org/abs/2309.02205) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Dynamic modeling of mean-reverting spreads for statistical arbitrage](https://arxiv.org/abs/0808.1710) (paper, arXiv, read only, full text): 0 rules, 0 new
- [A General Framework for Pairs Trading with a Control-Theoretic Point of View](https://arxiv.org/abs/1608.03636) (paper, arXiv, read only, full text): 3 rules, 3 new
- [Modeling the stylized facts of wholesale system marginal price  SMP  and the impacts of regulatory reforms on the Greek Electricity Market](https://arxiv.org/abs/1401.5452) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [A Sinusoidal Hull-White Model for Interest Rate Dynamics: Capturing Long-Term Periodicity in U.S. Treasury Yields](https://arxiv.org/abs/2506.06317) (paper, arXiv, read only, full text): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 79% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 82% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 84% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [precisionalgorithms/qwen3.5-9b precision agentic trading](https://huggingface.co/precisionalgorithms/qwen3.5-9b_precision_agentic_trading) (Hugging Face page, apache-2.0, its page): 0 rules, 0 new
- [mrzlab630/lora-alpaca-trading-candles](https://huggingface.co/mrzlab630/lora-alpaca-trading-candles) (Hugging Face page, apache-2.0, its page): 0 rules, 0 new
- [A Comparative Study on Forecasting of Retail Sales](https://arxiv.org/abs/2203.06848) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Benchmarking Pre-Trained Time Series Models for Electricity Price Forecasting](https://arxiv.org/abs/2506.08113) (paper, arXiv, read only, full text): 0 rules, 0 new
- [News-Driven Stock Price Forecasting in Indian Markets: A Comparative Study of Advanced Deep Learning Models](https://arxiv.org/abs/2411.05788) (paper, arXiv, read only, full text): 0 rules, 0 new
- [RNN p  for Power Consumption Forecasting](https://arxiv.org/abs/2209.01378) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Emergence of stylized facts during the opening of stock markets](https://arxiv.org/abs/1812.07369) (paper, arXiv, read only, full text): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 86% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 89% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 91% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [tekkick/xauusd-losing-streaks](https://huggingface.co/datasets/tekkick/xauusd-losing-streaks) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [na97zzz/xauusd](https://huggingface.co/datasets/na97zzz/xauusd) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| H1 both: band k 2.0 mode fade n 20; only if adx level 20 side below tf H4; stop 2.0x ATR; lock D; exit channel n 10 | A General Framework for Pairs Trading with a Control-Theoret | -84.2R in 597 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: band k 2.0 mode fade n 30; only if adx level 20 side below tf D1; stop 2.5x ATR; lock D; exit channel n 20 | A General Framework for Pairs Trading with a Control-Theoret | -22.6R in 172 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 both: prior level mode fade period day; only if adx level 20 side below tf D1; stop 3.0x ATR; lock D; exit channel n 20 | A General Framework for Pairs Trading with a Control-Theoret | -5.7R in 36 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| D1 both: momentum n 120; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit channel n 20 | reminiscences of a stock operator (1923), 79% read | +5.4R in 21 trades | dropped: too few trades; too many losing years; could be luck |
| H1 both: band k 2.0 mode fade n 20; only if rsi side level 50 n 14; stop 1.5x ATR; lock C; exit channel n 10 | reminiscences of a stock operator (1923), 79% read | -1.4R in 16 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H4 both: ma cross fast 20 slow 50; only if adx level 20 side above tf H4; stop 2.0x ATR; lock D; exit channel n 20 | reminiscences of a stock operator (1923), 79% read | +13.9R in 136 trades | dropped: too few trades; too many losing years; could be luck |
| D1 both: prior level mode fade period week; stop 2.5x ATR; lock D; exit channel n 20 | reminiscences of a stock operator (1923), 82% read | +4.8R in 60 trades | dropped: too few trades; too many losing years; could be luck |
| H4 both: breakout n 55; stop 2.5x ATR; lock D; exit channel n 20 | reminiscences of a stock operator (1923), 82% read | +21.5R in 258 trades | dropped: too many losing years; could be luck |
| H1 both: big bar k 2.0 mode fade; stop 3.0x ATR; lock D; exit channel n 20 | reminiscences of a stock operator (1923), 82% read | -74.0R in 919 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 177
- too many losing years: 153
- loses after costs: 114
- too few trades: 55
- wins too small for its losses: 11
- worst losing stretch too deep: 1

## Demo trades (real demo record)

21 closed trades since 2026-12-22: 7 winners, 14 losers, net -7.10R. Few trades: a hint, not a proof.

- Lost most: with the 4-hour trend, -7.80R in 16 trades, 13 losers
- Lost most: sell, -7.80R in 16 trades, 13 losers
- Lost most: calm market, -7.10R in 21 trades, 14 losers
- Lost most: Wed, -6.13R in 8 trades, 7 losers
