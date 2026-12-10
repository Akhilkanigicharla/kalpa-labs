# A470 News-reading AI in the ML gate (Akhil 10 Dec 19:39, after a Telegram ad for an "AI-driven market analysis" bot: "I want that level of brain enhancement")

Research only, not investment advice.

## 0. What this is

The ad ("Autorithm AI" + "Muse", 30% off through a Telegram bot) publishes no rules, no track record and no code; a web search found no independent review. Nothing in it can be copied or tested, and buying it is not advised (unverified).
What "AI market analysis" can honestly add that the brain does not have yet: **reading the news text**. Our brain knows *when* scheduled news is, not what the headlines say. Price-pattern AI was already tested (LightGBM/XGBoost/ExtraTrees ensemble, Chronos-2, order flow, the selector brain).

## 1. Rules (pushed before any result; trial 618; count was 617)

- Data: Hugging Face `SaguaroCapital/sentiment-analysis-in-commodity-market-gold` (Sinha & Khandait; 10,570 dated gold headlines 2000-2019 with human price-sentiment labels). Licence CC-BY-NC-ND 4.0: used for this private measurement only, not copied into the repo or the bot. A live bot would need its own live headline feed and a sentiment model; that is only worth building if this passes.
- Sentiment per headline: positive +1, negative -1, otherwise 0. Per trade, from headlines dated strictly before the trade's server day: mean sentiment of the previous 1 day and of the previous 5 days, each multiplied by the trade side; number of headlines in the previous 5 days.
- Trades: the four lower-timeframe members (where the ML gate works), entered 2009 - 2019.
- Model and test as A444: the 23 inputs without and with the 3 news inputs, A429 ensemble walk-forward by year, MIN_TRAIN 250, five shuffled-label controls. **Pass: within-strategy AUC with news - without >= 0.020 and with > every control.**
- A pass earns the money test and a design for a live headline feed. A fail means headlines stay out.

## 2. Result (run 10 Dec 2026; rules pushed first in `a9065a7`)

**Fails: headlines add almost nothing. Within-strategy AUC 0.5732 without, 0.5766 with (+0.003; needed +0.020).** 4,610 lower-timeframe trades 2009-2019, 10,570 headlines, 92% of trades had headlines in the previous 5 days; first test year 2010; controls 0.478-0.529 (so the ML itself still shows skill).

Read: gold headlines mostly describe a move that already happened ("gold falls on strong dollar"), and the model already sees that move in its price inputs. Headlines stay out of the bot. Trials now 618.
