# Gold brain, what it learned on 2027-01-02

Read 6 books, 5 Hugging Face pages, 3 GitHub projects; 10 new rules from them, 4508 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 34676 rules, 1 looks at the unseen years.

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

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 187
- too many losing years: 161
- loses after costs: 119
- too few trades: 58
- wins too small for its losses: 13
- worst losing stretch too deep: 1

## The bot's own trades

This page is public, so they are kept locked.
