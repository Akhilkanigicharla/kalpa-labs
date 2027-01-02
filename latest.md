# Gold brain, what it learned on 2027-01-02

Read 3 GitHub projects, 2 Hugging Face pages; 5 new rules from them, 1504 rules tested in all, 0 reached the unseen years, 0 passed.

In the shadow run 0, ready for the demo 0, on the demo 0, dropped 0. Tested since the start: 31672 rules, 1 looks at the unseen years.

Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.

## Read

- [kay-ou/ptradeAPI  213 stars](https://github.com/kay-ou/ptradeAPI) (GitHub project, mit, readme and 2 strategy files): 0 rules, 0 new
- [residual-lab/alpha-harness  159 stars](https://github.com/residual-lab/alpha-harness) (GitHub project, mit, readme and 0 strategy files): 0 rules, 0 new
- [Manudecara/Algo-Trading  153 stars](https://github.com/Manudecara/Algo-Trading) (GitHub project, mit, readme and 1 strategy files): 0 rules, 0 new
- [JonusNattapong/AI-XAUUSD-Trading](https://huggingface.co/JonusNattapong/AI-XAUUSD-Trading) (Hugging Face page, mit, its page): 2 rules, 2 new
- [bdrfht/AI-XAUUSD-Trading](https://huggingface.co/bdrfht/AI-XAUUSD-Trading) (Hugging Face page, mit, its page): 3 rules, 3 new

## Tested from what was read

| Rule | From | 2010-2017, after double costs | Result |
|---|---|---|---|
| H1 buy: momentum n 20; only if adx level 25 side above tf H1, trend n 50 tf D1; stop 2.0x ATR; lock D; exit time bars 24 | JonusNattapong/AI-XAUUSD-Trading | +9.0R in 301 trades | dropped: wins too small for its losses; too many losing years; could be luck |
| M15 both: breakout n 30; only if adx level 20 side below tf H1; stop 1.0x ATR; lock C; exit time bars 6 | JonusNattapong/AI-XAUUSD-Trading | -895.5R in 2890 trades | dropped: loses after costs; too many losing years; could be luck |
| D1 buy: momentum n 20; only if adx level 25 side above tf D1, trend n 200 tf D1; stop 2.0x ATR; lock D; exit none | bdrfht/AI-XAUUSD-Trading | +1.6R in 4 trades | dropped: too few trades; too many losing years; could be luck |
| H4 both: breakout n 55; only if adx level 20 side below tf D1; stop 1.5x ATR; lock C; exit time bars 12 | bdrfht/AI-XAUUSD-Trading | +25.4R in 151 trades | dropped: too many losing years; could be luck |
| M30 both: big bar k 2.0 mode fade; only if adx level 25 side above tf D1; stop 1.0x ATR; lock A; exit none | bdrfht/AI-XAUUSD-Trading | -163.4R in 882 trades | dropped: loses after costs; too many losing years; could be luck |

## Rules being followed

- none yet

## Dropped after the shadow run or the demo

- none

## Why rules fail most

- could be luck: 182
- too many losing years: 158
- loses after costs: 116
- too few trades: 56
- wins too small for its losses: 12
- worst losing stretch too deep: 1

## Demo trades (real demo record)

21 closed trades since 2026-12-22: 7 winners, 14 losers, net -7.10R. Few trades: a hint, not a proof.

- Lost most: with the 4-hour trend, -7.80R in 16 trades, 13 losers
- Lost most: sell, -7.80R in 16 trades, 13 losers
- Lost most: calm market, -7.10R in 21 trades, 14 losers
- Lost most: Wed, -6.13R in 8 trades, 7 losers
