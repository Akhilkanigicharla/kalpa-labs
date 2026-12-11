# A485: "trend reset" stock rule from the Jordi Visser reel (Akhil, 12 Dec 2026 02:48 IST). Trial T0039

Reel (Titans Of Tomorrow, 1 min 45 s, speech transcribed here): build AI agents for fundamentals, news/sentiment and
technicals, paper trade 5 names. The one testable rule he states: only stocks **above a rising 200-day average**, buy
when the **rate of change has reset close to zero after being higher**, ride the trend for about **three months**.

## 1. Rules, written before any result

**Data.** Nifty 100 stocks with the lists that were really in force each month (`research/index_membership/`, A290),
Yahoo adjusted daily closes, 2011 to today. Known limit (as A290): companies that later delisted have no prices.

**Signal on day d (close):** close > 200-day average; the average is higher than 21 trading days ago; 63-day rate of
change is within ±3%; its highest value over the 63 days before was at least +15%; the stock is in the Nifty 100 that month.
**Trade:** buy at the next day's close, sell at the close 63 trading days later (last price if prices stop). One open
trade per stock. Cost 0.30% per round trip (taxes and charges on delivery, about; exact engine is a273), stress 0.60%.
The reel gives no numbers for "close to zero" or "higher": ±3% and +15% are my reading, fixed here. Five other
readings (±3% or ±5% with +10%, +15%, +20%) are reported as a check, never used for the verdict. 6 settings logged.

**Compared with:** (a) NIFTYBEES over the same days (excess return); (b) "trend only": every member stock above a
rising 200-day average, bought at each month-end and held 63 days. The reset must beat plain trend.

**Pass = all four:** 1) at least 200 trades; 2) average excess over NIFTYBEES after cost > 0 in 2011-2018, in 2019 to
today, and in the last two years; 3) still > 0 at the stress cost; 4) average return above "trend only" in both halves.

**What a pass changes:** nothing in the gold bot. It becomes a paper candidate for the stock side, with a full
money test (a273 engine) before anything else, and Akhil's yes. Research only, no tips.

## 2. Results

(filled after the run)
