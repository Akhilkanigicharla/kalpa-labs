# Kalpa standard (trading world b7): 20 trading mistakes quants never make (from Akhil's reel, 19 Dec 2026; re-sent 22 Dec)

Source: "QuantFinance AI" Facebook reel card. Full 20-row check of the gold bot and its lab, with evidence and replay numbers:
repo `07-trading/research/reel-quant-mistakes-2026-12-19.md` (section 3 on v1.7, section 5 on v1.8).

1 Overfitting · 2 Revenge trading · 3 Look-ahead bias · 4 FOMO entries · 5 Averaging down · 6 Over-leverage · 7 Gambler's fallacy
8 Ignoring costs · 9 Survivorship bias · 10 No stop-loss · 11 Small samples · 12 Confirmation bias · 13 Recency bias · 14 Anchoring
15 Sunk cost · 16 Correlation is not causation · 17 Regime blindness · 18 Data snooping · 19 All-in on one · 20 Ignoring tail risk

Gates for every new strategy or bot version: pre-registered rules and a row in `07-trading/research/trials.csv` before results; the A401 pass rule
(enough trades, positive before and after 2018, last two years, doubled spread) then the money test on the firm rules;
`tests/test_quant_mistakes_rails.py` on every deployable preset; no-look-ahead tests for every live setup
(`tests/test_quant_mistakes_v17.py`). Never change the running bot without Akhil's yes.
