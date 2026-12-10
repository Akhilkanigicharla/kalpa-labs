# A471: live news tone (GDELT) as inputs of the ML gate. Trial 619

Asked by Akhil, 10 Dec 2026 20:27 IST, after A470 failed: "Then add that too ... market analysis as ml model ... do it".

## 1. Rules, written before any result

**CEO decision.** The news-reading input is built into the bot whatever this test says, as a switch
`inp_MixMLNews` (off by default, ON only in the new `Demo_v14_*` presets). The test below is reported plainly so the
demo is judged against it. v1.2 and v1.3 presets do not change.

**Why not the A470 headlines.** That dataset ends in 2019, has no live feed, and its licence (CC-BY-NC-ND) does not
allow use in a trading product. GDELT is free for any use with credit, has no key, and the same request works for
history and live.

**Source.** GDELT DOC 2.0 API, query `("gold price" OR "gold prices" OR bullion) sourcelang:english`, modes
`timelinetone` and `timelinevolraw`, fetched by `07-trading/ea/cloud/news_tone.py` (the same file runs on the server).
Daily tone = article-weighted mean per UTC day. Credit: The GDELT Project, https://www.gdeltproject.org/.

**Inputs (3), all from UTC days strictly before the trade's UTC day (no look-ahead):**
1. `news_tone_1d` = side x tone of the latest day with articles in the 3 days before.
2. `news_tone_5d` = side x mean tone of the days with articles in the 5 days before.
3. `news_vol_rel` = articles in the 5 days before / (articles in the 30 days before / 6).
If 1 or 3 cannot be computed (no data, stale file) the bot uses the unchanged 23-input v1.2 model for that trade.

**Trades.** Lower-timeframe members (same list as A442), entries from the first day with 30 days of tone history to the
end of the data. Walk-forward by year, same ensemble and settings as A429/A470.

**M1, skill.** Within-member AUC with 26 inputs vs 23 inputs on the same trades. Pass: gain >= +0.020 and above all 5
shuffled-news controls (same bar as A470).

**M2, money in R.** Gate I1 (skip when p < member base rate) with each model on the same out-of-sample trades.
Pass: the 26-input gate keeps trades with a higher total R and a higher average R than the 23-input gate.

**Verdict words.** Both pass = "helps". Otherwise = "no proven gain; in the demo bot by CEO decision".
Trial count goes 618 -> 619. If GDELT history cannot be fetched, the item stops as blocked and nothing is built.

## 2. Results

(filled after the run)
