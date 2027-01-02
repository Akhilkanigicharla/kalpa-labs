# Gold brain, what it learned on 2027-01-02

Read 9 books, 7 Hugging Face pages, 6 GitHub projects, 2 papers; 16 new rules from them, 6014 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 36182 rules, 1 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [kay-ou/ptradeAPI  213 stars](https://github.com/kay-ou/ptradeAPI) (GitHub project, mit, readme and 2 strategy files): 0 rules, 0 new
- [residual-lab/alpha-harness  159 stars](https://github.com/residual-lab/alpha-harness) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [Manudecara/Algo-Trading  153 stars](https://github.com/Manudecara/Algo-Trading) (GitHub project, mit, readme and 1 strategy files): 0 rules, 0 new
- [JonusNattapong/AI-XAUUSD-Trading](https://huggingface.co/JonusNattapong/AI-XAUUSD-Trading) (Hugging Face page, mit, its page): 2 rules, 2 new
- [bdrfht/AI-XAUUSD-Trading](https://huggingface.co/bdrfht/AI-XAUUSD-Trading) (Hugging Face page, mit, its page): 3 rules, 3 new
- [reminiscences of a stock operator (1923), 96% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 98% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [reminiscences of a stock operator (1923), 100% read](https://archive.org/details/reminiscencesofs0000edwi) (book, public domain, full text, in parts): 0 rules, 0 new
- [solanaclawd/solana-nvidia-trading-factory-8b](https://huggingface.co/solanaclawd/solana-nvidia-trading-factory-8b) (Hugging Face page, apache-2.0, its page): 0 rules, 0 new
- [dustin2050/finrag-trading-expert-qwen3-32b](https://huggingface.co/dustin2050/finrag-trading-expert-qwen3-32b) (Hugging Face page, apache-2.0, its page): 3 rules, 3 new
- [The stock market barometer; a study of its forecast value based on Charles H. Dow's theory of the price movement. With an analysis of the ma (1922), 3% read](https://archive.org/details/stockmarketbarom00hamirich) (book, public domain, full text, in parts): 2 rules, 2 new
- [The stock market barometer; a study of its forecast value based on Charles H. Dow's theory of the price movement. With an analysis of the ma (1922), 6% read](https://archive.org/details/stockmarketbarom00hamirich) (book, public domain, full text, in parts): 0 rules, 0 new
- [The stock market barometer; a study of its forecast value based on Charles H. Dow's theory of the price movement. With an analysis of the ma (1922), 9% read](https://archive.org/details/stockmarketbarom00hamirich) (book, public domain, full text, in parts): 0 rules, 0 new
- [Manush09876543/xauusd](https://huggingface.co/datasets/Manush09876543/xauusd) (Hugging Face page, cc-by-4.0, its page): 0 rules, 0 new
- [Statistical Arbitrage in Polish Equities Market Using Deep Learning Techniques](https://arxiv.org/abs/2512.02037) (paper, arXiv, read only, full text): 0 rules, 0 new
- [Compiling and forecasting implied volatility surfaces via survey sampling, tempered inverse-probability sequence learning, and causal activi](https://arxiv.org/abs/2610.33438) (paper, arXiv, read only, full text): 0 rules, 0 new
- [The stock market barometer; a study of its forecast value based on Charles H. Dow's theory of the price movement. With an analysis of the ma (1922), 12% read](https://archive.org/details/stockmarketbarom00hamirich) (book, public domain, full text, in parts): 0 rules, 0 new
- [The stock market barometer; a study of its forecast value based on Charles H. Dow's theory of the price movement. With an analysis of the ma (1922), 15% read](https://archive.org/details/stockmarketbarom00hamirich) (book, public domain, full text, in parts): 3 rules, 3 new
- [The stock market barometer; a study of its forecast value based on Charles H. Dow's theory of the price movement. With an analysis of the ma (1922), 17% read](https://archive.org/details/stockmarketbarom00hamirich) (book, public domain, full text, in parts): 0 rules, 0 new
- [xmootoo/OpTrade  30 stars](https://github.com/xmootoo/OpTrade) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [sbauwow/schwagent  30 stars](https://github.com/sbauwow/schwagent) (GitHub project, mit, readme and 3 strategy files): 3 rules, 3 new
- [babbage9010/quant rv  27 stars](https://github.com/babbage9010/quant_rv) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [AmeedShaik/AI-XAUUSD-Trading](https://huggingface.co/AmeedShaik/AI-XAUUSD-Trading) (Hugging Face page, mit, its page): 0 rules, 0 new
- [anggakayy/xauusd-regime-switching-ensemble](https://huggingface.co/anggakayy/xauusd-regime-switching-ensemble) (Hugging Face page, mit, its page): 0 rules, 0 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| H1 buy: momentum n 20; only if adx level 25 side above tf H1, trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | JonusNattapong/AI-XAUUSD-Trading | +9.0R in 301 trades | dropped: wins too small for its losses; too many losing years; could be luck |
| M15 both: breakout n 30; only if adx level 20 side below tf H1; stop 1.0x ATR; lock C; exit time bars 6 | JonusNattapong/AI-XAUUSD-Trading | -895.5R in 2890 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 buy: momentum n 20; only if adx level 25 side above tf D1, trend n 200 tf D1; stop 2.0x ATR; lock D; exit none | bdrfht/AI-XAUUSD-Trading | +1.6R in 4 trades | dropped: too few trades; too many losing years; could be luck |
| H4 both: breakout n 55; only if adx level 20 side below tf D1; stop 1.5x ATR; lock C; exit time bars 12 | bdrfht/AI-XAUUSD-Trading | +25.4R in 151 trades | dropped: too many losing years; could be luck |
| M30 both: big bar k 2.0 mode fade; only if adx level 25 side above tf D1; stop 1.0x ATR; lock A; exit none | bdrfht/AI-XAUUSD-Trading | -163.4R in 882 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: ma cross fast 20 slow 50; only if trend n 50 tf D1; stop 2.0x ATR; lock D; exit channel n 20 | dustin2050/finrag-trading-expert-qwen3-32b | +8.7R in 363 trades | dropped: wins too small for its losses; could be luck |
| H1 both: momentum n 20; only if trend n 50 tf D1; stop 1.5x ATR; lock C; exit time bars 12 | dustin2050/finrag-trading-expert-qwen3-32b | -64.6R in 1795 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: prior level mode follow period day; only if trend n 50 tf D1; stop 2.0x ATR; lock A; exit none | dustin2050/finrag-trading-expert-qwen3-32b | -22.8R in 946 trades | dropped: loses after costs; could be luck |
| D1 buy: prior level mode follow period week; stop 1.0x ATR; lock C; exit none | The stock market barometer; a study of its forecast value ba | +6.9R in 82 trades | dropped: too few trades; too many losing years; could be luck |
| D1 sell: prior level mode follow period week; stop 1.0x ATR; lock C; exit none | The stock market barometer; a study of its forecast value ba | -10.4R in 69 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| D1 sell: breakout n 55; only if trend n 200 tf D1; stop 2.0x ATR; lock A; exit none | The stock market barometer; a study of its forecast value ba | -0.6R in 11 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| D1 sell: big bar k 2.0 mode fade; stop 1.5x ATR; lock A; exit none | The stock market barometer; a study of its forecast value ba | -4.4R in 14 trades | dropped: too few trades; loses after costs; too many losing years; could be luck |
| D1 both: prior level mode fade period week; stop 1.0x ATR; lock A; exit none | The stock market barometer; a study of its forecast value ba | -1.8R in 166 trades | dropped: loses after costs; too many losing years; could be luck |
| H1 both: breakout n 10; only if trend n 50 tf H4; stop 2.0x ATR; lock D; exit none | sbauwow/schwagent  30 stars | +52.6R in 1084 trades | dropped: could be luck |
| H4 buy: ma cross fast 20 slow 50; only if rsi side level 50 n 14; stop 1.5x ATR; lock A; exit none | sbauwow/schwagent  30 stars | +0.3R in 100 trades | dropped: too few trades; wins too small for its losses; too many losing years; could be luck |
| H1 buy: band k 2.0 mode fade n 20; stop 2.0x ATR; lock C; exit none | sbauwow/schwagent  30 stars | -69.7R in 813 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 193
- too many losing years: 166
- loses after costs: 123
- too few trades: 61
- wins too small for its losses: 14
- worst losing stretch too deep: 1

## The bot's own trades

This page is public, so they are kept locked.
