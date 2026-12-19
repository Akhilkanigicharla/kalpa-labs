# Reel check 19 Dec 2026: "Rebuild any EA" (Instagram) and "20 trading mistakes quants never make" (Facebook) (A506, T0070)

Asked by Akhil 19 Dec 2026 08:30 IST (Instagram link) and 08:31 IST (Facebook reel screenshot). Research only; the running bot, its presets and its account are unchanged.

## 1. Rules (pushed before any result)

The running bot is v1.7 (`ea/phase5/presets/Demo_v17_stack_10K.set`, deployed 18 Dec). Its replay is `research/min_lot_v17.py` at the 2x min-lot budget (A499). `research/quant_mistakes_v17.py` describes that replay; it searches no parameter, so it adds one trial (T0070) and changes nothing.

- D1 averaging down (mistake 5): a stacked trade (same setup, same side, while another is open) is "add to loser" when its entry is at a worse price than the open one, else "add to winner". Flag: "add to loser" has at least 30 trades and a mean R below zero.
- D2 revenge trading / gambler's fallacy (2, 7): each trade labelled by the last trade that closed before it: first, after win, after loss, after 2+ losses in a row. Flag: "after 2+ losses" has at least 30 trades and a mean R below zero.
- D3 small samples (11): trades per setup; under 30 = too few to judge, under 100 = thin.
- D4 recency and regime blindness (13, 17): R per setup in calm / normal / wild gold (20-day volatility ranked against the past 500 days) and up / down trend (close against its 200-day average), both known the day before; and the last 12 months. Flag: any cell with at least 30 trades and a mean R below zero.
- D5 tail risk (20): worst day, worst 5 days, CVaR 95% and 99% of days with a closed trade, longest losing run, and 10,000 bootstrapped years (5-day blocks, seed 7): chance of an $800 fall from a peak (E8 8% static loss) and of a -$250 day (E8 day line). Realised P&L only; open-trade dips are deeper.
- D6 ignoring costs (8): one more spread of $0.20 per oz on every trade, plus a swap of $0.13 per oz a night (the top of what the live demo paid, `research/validation/live-match-2026-12-05.md`), Wednesday night x3, same lots.
- D7 all-in on one (19): share of profit by setup, and the share of multi-trade days whose trades all point the same way.
- D8: the v1.7 trade list from 1 Sep 2026, for the daily demo check, which still compares the demo with the v1.4 replay.
- Preset rails (`tests/test_quant_mistakes_rails.py`, no data): every deployable and prop-firm preset keeps a day loss stop and trade cap (2), no streak sizing (5, 7), at most 0.5% risk a trade and 0.10 lot per $10K (6), a minimum stop (10), an open-risk cap that fits the firm's day line with the EA's 1.25x stop-slip allowance (19, 20), a weekend gap budget (20) and the kill switch.

A flag is a question for Akhil, not a change: any rule that would come from it is a new pre-registered trial, and nothing reaches the bot without his yes.
