# Critical Trading playlist (A249): titles

Playlist PLFdGt__jX7eNj9f1xmYRmWuVBJTcMwLX8, 19 videos. Titles fetched 28 Nov 2026 with yt-dlp `--flat-playlist` from the cloud.
Descriptions could NOT be fetched: YouTube answered "Sign in to confirm you're not a bot" for every video page from the cloud IP. Next: free-model row K203, or the YouTube Data API in Actions (needs a key Akhil sets as a secret; not asked yet).

| # | Video id | Title |
|---|---|---|
| 01 | _9Bmxylp63Y | This Algo Strategy Has Only 3 rules and 62% Win Rate |
| 02 | rKGXIopVeQ0 | COMPLETE Algo Trading Strategy / Pt. 1 - Rules |
| 03 | QKCDt2QnmeM | COMPLETE Algo Trading Strategy / Pt. 2 [FREE CODE] |
| 04 | tIr8wdw2X_c | Algo Trading Strategies: 19% Profit in 10 Months & 30 Minutes Per Month |
| 05 | 1-jTLe6e2JU | This Algo Strategy Has 70% Win-Rate & Trades AGAINST Retail Traders |
| 06 | W9UzwQL8Mu4 | Algo Trading Strategies: Momentum Trading (Complete Guide & Strategy) |
| 07 | T62NrcrgeWc | Don't Trade Moving Average Crossovers - Trade This Instead |
| 08 | FdU3q1wspbk | Algo Trading Strategies: Trend Following (2 Strategies w/Backtest Results) |
| 09 | tbronjDYeUs | Does This 1986 Trading Strategy Still Work? (Surprising Backtest Results) |
| 10 | Q3JaarfshV0 | Engulfing Candlestick Pattern - Surprising Backtest Results |
| 11 | 4zQ9ArQXlS8 | RSI and ADX indicator - Best Indicator Combination? |
| 12 | PEVbcfejet4 | Harami Candlestick Pattern - 50% Profit In 2020 |
| 13 | OtTQWlGFMhU | Williams R indicator & MACD - Best Indicators for 2021? |
| 14 | 6BjHuc_F8Lk | These 6 Lines Of Code Made 31% Profit in 2020 & Beat The Index |
| 15 | BQMJ9jqu7fc | Here's the Best Moving Average Period (tested on 353,236 trades) |
| 16 | 5v8f-QbjGV0 | What's the best mean reversion trading setup? 10 setups tested on 20 years of data |
| 17 | LyeJ-CM980I | Algorithmic Trading Strategies: Moving Average Stretch |
| 18 | Oa0HduMW8ww | You Need To Trade These 3 Algo Strategies NOW |
| 19 | tMxMQ1fBC6s | I Tested 200,000 Trades To Find BEST RSI Settings |

## Rules (added 6 Dec 2026, A249)

Read 6 Dec 2026 from each video's own description and transcript through Firecrawl (scrape for 01, the Firecrawl research agent limited to the 18 video URLs for the rest). The free-model rows K203/K225 came back empty ("UNVERIFIED"), so they were not used. Rules below are as the videos state them; "grid" settings in `research/a249_playlist.py` stay around the stated value.

| # | Daily-bar rule? | Rule as stated (short) | A249 |
|---|---|---|---|
| 01 | yes | buy close < prior 7-day low and > 200-day MA; exit close > prior 7-day high; 2×ATR(20) stop | kept: `connors-7day-low` |
| 02–03 | yes | after a 3-month high, buy pullback to breakout-bar low − 2×ATR(20) within 10 bars; exit close > prior 2 closes; 2×ATR stop (03: VIX filter for stocks, intraday version) | kept: `breakout-pullback` (no India VIX filter) |
| 04 | monthly | inverse-volatility ETF portfolio, monthly rebalance | dropped: portfolio, not a single-ETF rule |
| 05 | timeframe not stated | buy low < lowest low of prior 5; exit high > highest high of prior 5 | kept: `five-bar-low` (daily) |
| 06 | monthly | top 15 S&P 100 stocks by 12-month return above 200-day MA | dropped: stock universe (A297 covers momentum ETFs) |
| 07 | yes | in after 5 bars fully above the 10-day high/low MA channel; out after 5 below; index > 200-day MA | kept: `ma-channel` |
| 08 | yes | (a) close > 100-bar upper band (3 sd), exit < lower band (1 sd); (b) close 20% above 50-day low, exit 20% below 50-day high; ATR stop; index > 200-day MA | kept: `bollinger-trend`, `twenty-pct` |
| 09 | weekly + daily | weekly MACD hist > 0, bear power < 0 and rising, buy above prior high; 30% target, 20% trailing stop | kept: `elder-screen` |
| 10 | yes | buy the bearish engulfing (inverted); exit close > prior high | kept: `engulfing` |
| 11 | yes | RSI(2) < 15, ADX filter (level not stated); exit close > prior high | kept: `rsi2-adx` (ADX 0/20/30 grid) |
| 12 | yes | bullish harami or piercing line; exit close > prior high; 2×ATR(20) stop | kept: `harami-piercing` |
| 13 | yes | Williams %R(5) < −90 above 200-day MA, exit %R > −20; or MACD hist lowest of 5, exit first rise; 2×ATR stop | kept: `williams-r` |
| 14 | yes | month's last day above 200-day MA, or Thursday close < 5-day MA; exit close > prior high | kept: `calendar` |
| 15 | yes | SMA 70/210 cross in, 110/230 cross out, 10% trailing stop, index > 126 days ago | kept: `ma-cross` (plus 50/200 baseline) |
| 16 | setups only | 10 entry setups compared, exits not stated | dropped: no complete rule |
| 17 | partial | EMA stretch entry, exit not stated | dropped: no complete rule |
| 18 | no | strategy types discussed, no rules | dropped |
| 19 | study | RSI(2) with low trigger (e.g. < 5) best | folded into `rsi2-adx` (trigger 5/10/15) |

Result (6 Dec 2026): all 13 kept ideas FAIL the A168 gates on NIFTYBEES/BANKBEES/JUNIORBEES/GOLDBEES. See `reports/a249-summary-2026-12-06.md`. Paper research only, no tips.
