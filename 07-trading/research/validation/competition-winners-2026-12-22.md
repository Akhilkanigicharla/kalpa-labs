# What the winners of trading / quant competitions actually did (22 Dec 2026)

Purpose: find techniques from top finishers of public trading and market-prediction competitions that could make the gold
(XAUUSD) meta-model better at its real goal: more green days, a smaller worst day, a smaller drawdown, and total profit no lower.

Method: web search plus reading the winners' own write-ups, Kaggle discussion pages (many Kaggle pages render only the title,
so the title was used to confirm placings), GitHub repos, forum posts, organiser news pages, a paper and interviews.
Every technique below comes from a page that was opened. "Confirmed" means the placing appears on two independent
pages. "Single source" means one page only. Where a placing or a method could not be found, it is stated.
Nothing was downloaded or run.

Overall caution: competition scores are prediction scores on hidden data, not live P&L with costs. The winners'
habits around validation, sample weights and robustness carry over best. Their exact models carry over less well.

---

## 1. Jane Street

### 1a. Jane Street Market Prediction (Kaggle, 2020-21)
**Scoring rule (relevant to us).** For each day i, p_i = sum over trades of weight * resp * action (action is 0 or 1).
t = (sum p_i / sqrt(sum p_i^2)) * sqrt(250 / number of days). Utility u = min(max(t, 0), 6) * sum p_i.
This is total profit multiplied by a capped daily-P&L Sharpe, so the score falls when daily results swing, and is zero
when the daily Sharpe is not positive. It is the closest public scoring rule to our goal of "profit and steady green days".
Source: https://github.com/scaomath/kaggle-jane-street (formula written out in the README).

**1st place: Yirun Zhang ("Cats Trading" team per one source). Confirmed:** the Kaggle post title is "1st place, Yirun's
Solution" (https://www.kaggle.com/competitions/jane-street-market-prediction/discussion/224348), and the Numerai forum
calls him the competition winner (https://forum.numer.ai/t/autoencoder-and-multitask-mlp-on-new-dataset-from-kaggle-jane-street/4338).
Techniques (Numerai forum post plus the summary at https://zizouhe.github.io/reading-notes/notes/kaggle-fin.html):
- Turned the 5 return horizons (resp, resp_1..resp_4) into a multi-label classification ("is each one positive?"),
  then averaged the labels to decide the action. The model learns several horizons at once instead of one noisy target.
- Sample weight = mean absolute value of the returns, so big-move trades count more and near-zero trades count less.
  A commenter who says they wrote a winning solution calls sample-weight training "the highlight" (Numerai thread).
- Supervised autoencoder trained jointly with an MLP (the encoder also predicts the target). Training it inside each fold
  avoids label leakage. Gaussian noise added to the inputs. Swish activation, batch norm, dropout.
- Validation: 5-fold purged group time-series split with a 31-day gap between training and validation.
- 3 random seeds averaged. Hyperparameters tuned with Hyperopt.
- Another source (https://bullettech.github.io/BulletTech/Main_Course/Machine_Learning/2022-01-30-Kaggle-exp-s2) says the
  team also used XGBoost and that the neural net alone would still have placed 1st.

**2nd and 3rd place:** not found on any page that could be opened. Unknown.

**Useful documented mid-table ideas (241st of 4,245, scaomath, single source, README above):**
- Fine-tune the network directly on the utility metric every 10 epochs (sigmoid output used as a soft action).
- Grouped validation with a 10-day gap. Ensemble by averaging only the middle 60% of model outputs (trimmed mean).
- Switch model sets on "busy" days (judged from the previous day's trade count and a volatility proxy).
- Thresholds a hair away from 0.5 (0.502 / 0.498) looked better in their simulator; they could not explain why.
- A separate solution report (https://www.besthub.dev/articles/kaggle-jane-street-market-prediction-competition-summary-and-model-insights-accb0dc2927c)
  used a 0.51 action threshold and dropped the first 85 days of data. Its "TOP-1 as of July 2021" was a live snapshot,
  not a final placing.

### 1b. Jane Street Real-Time Market Data Forecasting (Kaggle, 2024-25)
Score: sample-weighted zero-mean R2 on one responder. About 3,700 teams
(https://mlcontests.com/state-of-machine-learning-competitions-2025, via reader copy).
**1st to 3rd place: not identified.** No page that could be opened names them; one summary page says the 1st-place
write-up was not available to it. Treat everything below as top-of-leaderboard practice, not winner practice.
- **Evgeniya Volkova (placing not stated in her own write-up;** another page lists her as public-LB 6th):
  https://github.com/evgeniavolkova/kagglejanestreet/blob/master/solution.md.
  Two time-series folds of 200 dates each, plus a test on the last 200 dates after a 200-day gap to mimic the hidden
  future. Training started only where the data became stable. Market-wide averages per day/time and per-instrument
  rolling mean/std over the last 1,000 steps (+0.002 CV). Auxiliary targets including 8-day and 60-day smoothed versions
  of the target (+0.001). GRU over one day as a sequence. 6-model seed/architecture average. **Online learning:**
  one gradient step per new labelled day at a low learning rate, which added about +0.008, by far the largest single gain.
- Other top write-ups, summarised at https://2kkkkk.github.io/OneNotes/Kaggle/Jane street/总结.htm: CatBoost retrained
  every 7 days on the most recent 600 days, with outlier removal and uncertainty-based post-processing; daily fine-tuning
  on the last 7 days at 1/10 of the training learning rate; Adam memory shortened to about 2-5 days because the data
  drifts; validation on the last 120 days.

## 2. Optiver

### 2a. Optiver Realized Volatility Prediction (Kaggle, 2021)
**1st place: nyanp. Confirmed:** named as the winner at https://bullettech.github.io/BulletTech/Main_Course/Machine_Learning/2022-01-30-Kaggle-exp-s2
and listed as 1st (with discussion 274970) at https://zizouhe.github.io/reading-notes/notes/kaggle-fin.html.
Techniques (zizouhe summary): realised volatility over 5- and 10-minute windows, spreads, order-book imbalance, trade
counts and sizes; nearest-neighbour aggregation over similar time periods and clusters of correlated stocks (features
borrowed from "similar market states"); final blend of LightGBM, a 1D-CNN and an MLP. Note: part of the edge came from
recovering the hidden time order, which is specific to that dataset.
**2nd and 3rd:** not found.

### 2b. Optiver Trading at the Close (Kaggle, 2023-24)
**1st place: hyd (solo). Single source:** https://mlcontests.com/state-of-machine-learning-competitions-2024/ .
Techniques reported there: CatBoost (chosen for low GPU memory and speed), Polars for fast features, and **online training
inside the live evaluation** on new market data during the 3-month forward test; winning time-series solutions there also
used Transformers/RNNs. Fuller details of hyd's features and post-processing could not be opened (Kaggle pages did not
render). **2nd and 3rd:** not found.

## 3. Two Sigma

### 3a. Two Sigma Financial Modeling Challenge (Kaggle, 2016-17)
**1st to 3rd:** not found. A 2nd-place interview (Nima Shahbazi, Chahhou Mohamed) exists, but only its teaser loaded
(https://techfeed.io/entries/59270ff522db20ff54ce4486), so its methods are unknown.
Documented lower placings (https://zizouhe.github.io/reading-notes/notes/kaggle-fin.html):
- 8th: XGBoost on first and second differences, interaction terms and cross-sectionally normalised features.
- 13th: blend of two Ridge models and XGBoost; one Ridge used a transformed target to make it less correlated with the
  others; validation by a time split, 5-fold CV and rolling refits.

### 3b. Two Sigma: Using News to Predict Stock Movements (Kaggle, 2018-19)
**1st:** not found. A repo titled "Kaggle Two Sigma 2nd Prize Winning Code" exists
(https://relatedrepos.com/gh/wonabru/kaggle-two-sigma-winner); its contents could not be read (fetch limit), so methods unknown.
Scoring was the Sharpe ratio of a market-neutral 10-day portfolio built from each day's confidence values, i.e. again a
daily-consistency score (https://epchan.blogspot.com/2019/04/is-news-sentiment-still-adding-alpha.html). That post found
news features added little, leaders mostly used price features, and a simple strategy's Sharpe fell from about 1 in
validation to 0.75 out of sample. It warns that tree feature importance is misleading in-sample; use permutation
importance on validation data instead.

## 4. G-Research Crypto Forecasting (2021-22) and Ubiquant (2022)

### 4a. G-Research Crypto Forecasting (Kaggle)
**Top 3 confirmed** by the organiser (https://www.gresearch.com/news/wrapping-up-the-g-research-crypto-forecasting-competition/):
1st Jose and Eduardo (Meme Lord Capital), 2nd Nathaniel Maddux, 3rd GABA. 2nd place also matches the Kaggle post title
"2nd place solution" (https://www.kaggle.com/competitions/g-research-crypto-forecasting/discussion/323098).
- All top 3 used LightGBM. The organiser says feature engineering mattered far more than model choice.
  Final ranking came from 3 months of live data after submission.
- 2nd (zizouhe summary): focus feature work on the most important feature groups; plain squared-loss LightGBM;
  watch the spread of CV scores and check that score-vs-parameter curves are smooth (no sharp peaks).
- 3rd (zizouhe summary): close price only; log ratio of price to its own average and to its value k bars ago, across many
  lags; the cross-asset average and each asset's deviation from it; single LightGBM; 7-fold embargoed CV.

### 4b. Ubiquant Market Prediction (Kaggle)
**1st place:** Kaggle post title "[1st Place Solution] - Our Betting Strategy"
(https://www.kaggle.com/competitions/ubiquant-market-prediction/discussion/338220); author not shown. Methods from the
zizouhe summary: LightGBM + TabNet, 5 folds each, averaged; 300 raw features plus 100 per-time-step averages of the
features most correlated with the target; **combinatorial purged CV** (6 time blocks, test on 2 at a time = 15 splits,
with purge and embargo) for feature selection and tuning.
- 3rd: transformer across stocks per day, loss = Pearson correlation itself, random feature masking as augmentation,
  last 200 days as validation.
- 5th: small 4-layer net, quantile-transformed features, 127 outlier rows removed, 20 folds with a 10-step purge.
- 7th: LightGBM with extra_trees=True (more randomised splits, less overfitting). 2nd place: not found.

## 5. Numerai tournament
Numerai does not publish its top staked models' code, and a forum thread asking "what do the top models do" got no answer
(https://forum.numer.ai/t/what-do-the-top-models-do-that-lesser-models-don-t/4753/9). Documented methods:
- **Feature neutralisation** (forum user jrb, https://forum.numer.ai/t/model-diagnostics-feature-exposure/899): regress
  predictions on the features and subtract part of the linear fit. In the example, validation correlation fell a little
  (0.0291 to 0.0255) but era-wise Sharpe rose (0.96 to 1.24) and the two worst eras turned positive. Lower average,
  steadier eras: the same trade-off we want for daily P&L.
- **Era boosting** (Numerai team, https://forum.numer.ai/t/era-boosted-models/189): repeatedly add trees trained only on
  the worst half of eras. In-sample it removed all negative eras, but on validation it did not beat the normal model
  (Sharpe about 1.43 vs 1.49 reported by a user). Promising idea, unproven out of sample.
- **Paper using Numerai data** (Wong & Barahona, https://arxiv.org/pdf/2301.00790v2): era-grouped CV with gaps; LightGBM
  "dart" was the best plain model (test Sharpe 0.98); neutralisation raised it to 1.18; dynamic neutralisation chosen by
  a volatility regime raised it further (1.46); averaging seeds was robust; every model scored lower out of sample than in
  validation (alpha decay). Not a tournament winner, but tested over 2014-2022.

## 6. World Cup / Robbins World Cup Trading Championships (futures, real money)
- **Larry Williams, 1987: $10,000 to about $1.1 million (11,376%)** (https://completetradersedge.com/larry-williams-11376-percent-trading-record/).
  Used aggressive, compounding position sizing on high-conviction setups and cut size sharply late in the year once
  the title was safe; rule "run stops". A second page, based on an interview, says the account peaked near $2.2M and fell
  to about $750K in the October 1987 crash before ending near $1.1M, and that he risked near 30% in that year
  (https://www.forex.in.rs/world-cup-risk, single source; its 4%-per-trade and drawdown-brake rules are the site's own
  framework, not his words). Lesson for us: this is a contest-winning risk level with a roughly 65% drawdown, the opposite
  of our goal.
- **Andrea Unger, 4-time champion** (https://ungeracademy.com/?p=6821 and
  https://algoadvantage.substack.com/p/038-andrea-unger-672-returns-sure): risk above an "optimal f" level gives no
  extra return; mix trend-following with counter-trend strategies; commissions kill scalping; trade a pre-tested plan
  with a plan B. Outside contests: fixed-fractional sizing of at most 1% of equity per trade, set from worst historical
  losses; many uncorrelated strategies across 30-40 markets; strategies ranked monthly by recent performance and
  correlation, and retired (not re-tuned) when they degrade; in/out-of-sample tests, parameter-stability tests, and
  tests on slightly randomised prices; he avoids walk-forward optimisation for pattern systems.
- **Daily loss rules:** neither champion's opened sources state an explicit daily loss limit. Not found.

## 7. MetaQuotes Automated Trading Championship (forex EAs, 2006-2012)
- 2007 top 3 (organiser news, https://metaquotes.net/en/company/news/3504): 1st Olexandr Topchylo ("Better"), 2nd William
  Boatright, 3rd Vasiliy Lavrinenko. Topchylo's 2007 EA was a neural network; his money management split capital into
  per-currency sub-systems whose lot size grows or shrinks with each sub-system's own equity. He later dropped the
  neural net for simpler statistics and evolving rule classifiers because "markets are constantly changing"
  (https://www.mql5.com/en/articles/527). The interview gives no drawdown figures.
- 2010 top 3 (https://www.metaquotes.net/en/company/news/3644): 1st Boris Odintsov, 2nd Andrey Perfilov, 3rd Ludwig Rota.
  Odintsov (https://www.mql5.com/en/articles/550): EURUSD only, optimised for recovery factor (profit / max drawdown),
  maximum risk on purpose for the contest, and admits no protection against flat markets.
- 2012: Juan Pablo Alonso placed 2nd with a statistically derived EURUSD robot
  (https://mfe.baruch.cuny.edu/baruch-mfe-student-jp-alonso-second-place-in-the-metaquotes-automated-trading-championship-2012/);
  the 1st and 3rd placings were not confirmed. A contender's EA lost half its deposit in month one before recovering
  (https://www.mql5.com/en/articles/608). 2006 winner Roman Zamozhniy (https://www.mql5.com/en/articles/540) gave no method.
- Lesson: ATC winners openly over-leveraged a single small account for 3 months. Not a model for daily consistency.

## 8. WorldQuant BRAIN / IQC and QuantConnect
- WorldQuant IQC: no winner's method found. A finalist (2023, rank not given) says it takes about 100 simulations to find
  one usable alpha (https://www.worldquant.com/ideas/2023iqc-finalist-spotlightyiran-zhu), which is a multiple-testing
  warning. A participant (top 1.3% in round 1, not a winner) documents the scoring: Sharpe, turnover penalty, and
  "fitness" = sqrt(abs(returns) / max(turnover, 0.125)) * Sharpe, plus market/sector neutralisation and rewards for
  baskets of uncorrelated alphas (https://jglazar.github.io/projects/wq_project).
- QuantConnect: UC San Diego's club won the Q1 2025 Open Quant League (https://cse.ucsd.edu/node/3090); no method published.

Extra: the MITSUI Commodity Prediction Challenge (Kaggle, 2025-26) also scored a daily Sharpe of rank correlation
(https://zenn.dev/gamella/articles/7e944bd18cdbe6?locale=en); its winners were not found.

---

## Techniques that fit a gold intraday meta-model (ranked)

Our setting: about 13,000 historical trades from 10 rule-based setups since 2016, 1-minute gold from 2009, features such
as regime, volatility, session and multi-timeframe indicators, each trade scored at entry. This is the same shape as
Jane Street 2020 (decide take/skip on each candidate trade, judged by daily P&L). Common test rules for every item below:
anchored walk-forward by calendar time, a purge/embargo gap at least as long as the longest trade, costs doubled,
features computed only from bars closed before entry, and one final untouched holdout period checked once.

1. **Train and select on a daily-consistency score, not accuracy** (Jane Street utility; Two Sigma/MITSUI daily Sharpe).
   Score each candidate model by sum(daily P&L) * min(max(daily Sharpe, 0), cap), plus share of green days and worst day.
   Test: compute it only on walk-forward out-of-sample days, after doubled costs.
2. **Purged, embargoed, time-grouped validation** (JS 2020 1st: 31-day gap; Ubiquant 1st: combinatorial purged CV;
   G-Research 3rd: embargo CV). Group by trading day so trades from one day never sit in both train and test.
   Test: compare the CV score of the current brain with and without purging; a big drop means it was leaking.
3. **Sample weights by trade size of outcome** (JS 2020 1st: weight = mean absolute return). Weight each trade by its
   absolute R or P&L so the brain focuses on trades that move the day, not breakeven noise.
   Test: same folds, weighted vs unweighted, judged by item 1's score.
4. **Multi-horizon / multi-label targets** (JS 2020 1st; JS 2024 auxiliary smoothed targets). Label each trade by
   several outcomes (hit +1R before -1R, P&L at 15/60/240 min, end-of-session) and average the predicted probabilities.
   Test: compare against the single-label model on walk-forward days; check the gain is not from one period only.
5. **Frequent small refits on recent data** (JS 2024: online update was the largest gain; Optiver 2023 1st: online
   training; CatBoost retrained every 7 days). Refit weekly on a rolling window and compare with a fixed model.
   Test: simulate the weekly refit inside the walk-forward with only data available at that date.
6. **Seed / fold / model averaging with a trimmed mean** (JS 2020 1st: 3 seeds; scaomath: middle-60% mean;
   Ubiquant 1st: LightGBM + TabNet folds). Test: report the spread of daily scores across seeds, not just the mean.
7. **Gradient-boosted trees first, with randomised splits** (G-Research top 3 all LightGBM; Ubiquant 7th extra_trees;
   Numerai paper: LightGBM dart best). With about 13,000 rows, trees are a better first choice than deep nets.
   Test: tune on inner folds only; look for a smooth score-vs-parameter curve (G-Research 2nd), not a spike.
8. **Neutralise or cap reliance on any single feature, chosen by regime** (Numerai feature neutralisation; Wong & Barahona
   volatility-regime choice). Accepts a slightly lower average to get steadier days. Test: compare worst day, green-day
   share and max drawdown before and after, per volatility regime.
9. **Market-context features from cross-asset and same-time averages** (JS 2024 market averages; G-Research 3rd
   deviation from cross-asset mean; Optiver RV nearest-neighbour "similar state" features). For gold: DXY, US yields,
   silver, index futures, each as deviation from its own recent mean. Test: add as a block and keep only if the
   walk-forward daily score improves after costs.
10. **Fixed-fractional risk sized from worst historical loss, plus retiring setups that degrade** (Unger: at most 1% per
    trade, many uncorrelated strategies, monthly ranking, retire rather than re-tune; Topchylo: per-sub-system equity
    sizing). Contest-level leverage (Williams 1987, ATC winners) is explicitly the wrong model for our goal.
    Test: replay the walk-forward trades with the sizing rule and report max drawdown and worst day, not just return.

Not recommended without strong out-of-sample proof: era-boosting (overfit in Numerai's own test), deep sequence models on
13,000 rows, and threshold fine-tuning near 0.5 (JS 2020 teams could not explain the effect).
