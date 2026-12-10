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

## 2. Results (11 Dec 2026, 00:10 IST)

Data: 3,573 days of tone, 1 Jan 2017 to 10 Dec 2026 (`gold-news-tone-gdelt-2017-2026.csv`, credit: The GDELT Project,
https://www.gdeltproject.org/). 4,603 lower-timeframe trades scored out of sample.

| | 23 inputs (v1.2) | 26 inputs (with news) |
|---|---|---|
| M1 skill (AUC) | 0.5629 | 0.5732 (+0.010; needed +0.020; controls 0.552 to 0.564) |
| M2 trades kept by the gate | 2,251 | 1,911 |
| M2 total R of kept trades | +473.3 | +187.7 |
| M2 average R of kept trades | +0.210 | +0.098 |

All 4,603 trades with no gate: +292.7 R (+0.064 each).

**M1 fail, M2 fail.** The news inputs lift the win/loss score a little, above every shuffled control, but the gate then
keeps trades worth 60% less R. With news the gate is worse than no gate at all (+187.7 vs +292.7 R).
**Verdict: no proven gain; in the demo bot by CEO decision.** v1.2 stays the recommended demo. Trial count 619.

Built as registered: `inp_MixMLNews` (off by default), 26-input model `CMlNews_model.mqh` (export max difference
1.1e-7), server timer `kalpa-news.timer`, presets `Demo_v14_10K/100K` (= v1.2 + the switch).

**Things to know.**
- The fetch from GitHub was rate-limited by GDELT (HTTP 429); the history took 4 runs, merged by day.
- GDELT finds fewer matching articles lately: about 350 a day in 2017, about 100 in 2022, 16 a day in Nov 2026 and
  1 to 6 on the last days. Live tone therefore rests on very few articles and is noisier than in most of the test.
- A day's tone is complete only after midnight UTC plus GDELT's delay; the server timer refreshes every 30 minutes.
- Assumptions: training rows before 2017 have empty news inputs; scoring uses only trades with news inputs; the
  M2 base rate is the member's win rate in the training years.
