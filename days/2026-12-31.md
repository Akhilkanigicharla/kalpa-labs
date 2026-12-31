# Gold brain, what it learned on 2026-12-31

Read 10 papers, 6 books, 4 Hugging Face pages; 17 new rules from them, 3017 rules tested in all, 1 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 25657 rules, 1 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [Improving Portfolio Performance Using a Novel Method for Predicting Financial Regimes](https://arxiv.org/abs/2310.04536) (paper, arXiv, read only, full text): 2 rules, 2 new
- [Trading via Selective Classification](https://arxiv.org/abs/2110.14914) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Effects of Covid-19 Pandemic on Chinese Commodity Futures Markets](https://arxiv.org/abs/2106.09250) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Large Scale Probabilistic Simulation of Renewables Production](https://arxiv.org/abs/2205.04736) (paper, arXiv, read only, full text): 1 rules, 1 new
- [On the Convergence of Credit Risk in Current Consumer Automobile Loans](https://arxiv.org/abs/2211.09176) (paper, arXiv, read only, full text): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 58% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 61% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 63% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 2 rules, 2 new
- [MOHDMUBASHIR/qwen2.5-1.5b-trading-agent-lora](https://huggingface.co/MOHDMUBASHIR/qwen2.5-1.5b-trading-agent-lora) (Hugging Face page, apache-2.0, its page): 3 rules, 3 new
- [BrutalzJo/Gemma-4-e2b-trading](https://huggingface.co/BrutalzJo/Gemma-4-e2b-trading) (Hugging Face page, mit, its page): 0 rules, 0 new
- [Enhanced Momentum with Momentum Transformers](https://arxiv.org/abs/2412.12516) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [DeepUnifiedMom: Unified Time-series Momentum Portfolio Construction via Multi-Task Learning with Multi-Gate Mixture of Experts](https://arxiv.org/abs/2406.08742) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Is Dogecoin a Viable Investment? Insights from Network and Bubble Effects](https://arxiv.org/abs/2210.09884) (paper, arXiv, read only, summary only): 0 rules, 0 new
- [Determining Optimal Stop-Loss Thresholds via Bayesian Analysis of Drawdown Distributions](https://arxiv.org/abs/1609.00869) (paper, arXiv, read only, full text): 0 rules, 0 new
- [How brokers can optimally plot against traders](https://arxiv.org/abs/1605.04949) (paper, arXiv, read only, full text): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 65% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 68% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 70% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [THULab/xauusd 1m](https://huggingface.co/datasets/THULab/xauusd_1m) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [tekkick/xauusd-session-breakout](https://huggingface.co/datasets/tekkick/xauusd-session-breakout) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| D1 both: ma cross fast 10 slow 50; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | Improving Portfolio Performance Using a Novel Method for Pre | -2.5R in 23 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| D1 both: rsi level 30 n 14; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | Improving Portfolio Performance Using a Novel Method for Pre | +0.0R in 0 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: session break length 6 mode fade start 0 window 4; stop 2.0x ATR; lock D; exit none | Large Scale Probabilistic Simulation of Renewables Productio | +6.4R in 922 trades | dropped: wins too small for its losses; could be luck |
| H4 both: momentum n 120; only if trend n 200 tf H4; stop 2.0x ATR; lock D; exit time bars 24 | On the Convergence of Credit Risk in Current Consumer Automo | +29.0R in 184 trades | dropped: could be luck |
| D1 both: breakout n 150; only if against trend n 200 tf D1; stop 1.5x ATR; lock C; exit channel n 10 | On the Convergence of Credit Risk in Current Consumer Automo | +0.0R in 0 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| D1 both: ma cross fast 20 slow 50; only if trend n 50 tf D1; stop 1.0x ATR; lock A; exit none | On the Convergence of Credit Risk in Current Consumer Automo | -1.8R in 24 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| D1 buy: prior level mode follow period day; stop 2.0x ATR; lock C; exit none | reminiscences of a stock operator (1923), 58% read | +6.1R in 79 trades | dropped: too few trades; too many losing years; could be luck |
| D1 sell: prior level mode fade period day; stop 2.0x ATR; lock C; exit none | reminiscences of a stock operator (1923), 58% read | -1.4R in 100 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H4 both: momentum n 20; only if trend n 50 tf H4; stop 1.5x ATR; lock C; exit time bars 12 | reminiscences of a stock operator (1923), 58% read | +71.9R in 502 trades | fail: loses after costs; too many losing years; worst losing stretch too deep |
| H4 both: breakout n 55; only if trend n 100 tf D1; stop 2.0x ATR; lock D; exit none | reminiscences of a stock operator (1923), 61% read | +23.9R in 206 trades | dropped: could be luck |
| H1 sell: prior level mode fade period week; only if trend n 50 tf H4; stop 1.5x ATR; lock C; exit time bars 12 | reminiscences of a stock operator (1923), 61% read | +3.0R in 24 trades | dropped: too few trades; could be luck |
| M15 both: big bar k 2.0 mode fade; only if momentum n 20 tf H1; stop 1.0x ATR; lock A; exit time bars 6 | reminiscences of a stock operator (1923), 61% read | -359.2R in 1401 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 buy: breakout n 55; only if trend n 200 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | reminiscences of a stock operator (1923), 63% read | -7.1R in 139 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| H1 both: big bar k 2.0 mode follow; only if momentum n 20 tf H1; stop 1.5x ATR; lock C; exit channel n 10 | reminiscences of a stock operator (1923), 63% read | -12.0R in 935 trades | dropped: loses after costs; too many losing years; could be luck |
| H4 both: ma cross fast 10 slow 50; only if momentum n 20 tf H4; stop 2.0x ATR; lock D; exit channel n 10 | MOHDMUBASHIR/qwen2.5-1.5b-trading-agent-lora | -7.3R in 219 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: breakout n 55; only if trend n 100 tf D1; stop 2.5x ATR; lock C; exit time bars 24 | MOHDMUBASHIR/qwen2.5-1.5b-trading-agent-lora | +24.1R in 625 trades | dropped: could be luck |
| M30 both: momentum n 40; only if adx level 20 side above tf H1; stop 1.5x ATR; lock A; exit none | MOHDMUBASHIR/qwen2.5-1.5b-trading-agent-lora | -351.6R in 2248 trades | dropped: loses after costs; too many losing years; could be luck |

## Looks at the unseen years 2018-2024 (one each)

| Rule | Trades | Net | Chance it is luck | Mark to beat | Result |
|---|---|---|---|---|---|
| H4 both: momentum n 20; only if trend n 50 tf H4; stop 1.5x ATR; lock C; exit time bars 12 | 424 | -15.4R | 75.95% | 10.00% | fail: loses after costs; too many losing years; worst losing stretch too deep |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 165
- too many losing years: 141
- loses after costs: 106
- too few trades: 50
- wins too small for its losses: 11
- worst losing stretch too deep: 1

## Demo trades (real demo record)

19 closed trades since 2026-12-22: 5 winners, 14 losers, net -8.20R. Few trades: a hint, not a proof.

- Lost most: sell, -8.85R in 15 trades, 13 losers
- Lost most: with the 4-hour trend, -8.85R in 15 trades, 13 losers
- Lost most: calm market, -8.20R in 19 trades, 14 losers
- Lost most: setup Pullback M5, -6.81R in 9 trades, 8 losers
