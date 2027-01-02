# Crypto bot: server room, research and test results (24 December 2026)

Every money figure below is SIMULATED on past prices. Nothing has traded, on practice or real money. Past results do not promise future results.

## 1. Can the gold bot server hold a second bot?

Yes for a light bot. No for a heavy always-on one.

Measured on 24 Dec 2026 at 9:20 PM IST, with the gold bot running, plus the server's own 7-day history:

| | Gold bot server | Second server (n8n and the company brain) |
|---|---|---|
| Memory | 952 MB total, 445 MB free to use | 952 MB total, about 500 MB free to use |
| Gold bot's own memory | 366 MB now, 576 MB at its peak | not on this server |
| Highest memory use in 7 days | 66% | 50% |
| Overflow memory on disk (swap) | 4 GB, 297 MB in use | 2 GB, 458 MB in use |
| Processor | 2 small shared threads; 78% to 97% idle on average; busiest 10 minutes 39% idle | 98% idle on average |
| Oracle slowing the processor (steal) | 8% to 13% on trading days | under 1% |
| Disk | 35 GB free of 48 GB | 87 GB free of 96 GB |
| Out-of-memory crashes, last 30 days | none | none |

- A light bot that wakes on a timer, reads daily prices, decides and exits needs about 80 to 100 MB for under a minute. That fits on either server.
- Freqtrade, the top-ranked open-source bot, states a minimum of 2 GB memory and 2 processors. Running it all day beside the gold bot would push the server into swap when the gold bot peaks. That is the risk to the gold bot: slow order handling on a processor Oracle already slows.
- Safe way to share: a separate user and a timer with a hard cap (150 MB memory, a quarter of one processor, low priority), so the crypto bot is stopped first and the gold bot is never starved. That stays inside half of the spare room, with the other half left for the company brain.
- First reading at 8:22 PM IST caught the gold bot in the middle of an update with its program stopped, so that reading was discarded for memory.

## 2. Which framework

Full notes: research/frameworks-2026-12-24.md.

- Freqtrade ranks first (58,292 GitHub stars, GPL-3.0, release 2026.11). Its practice mode needs no exchange account and no keys. It needs 2 GB memory, so it suits the bigger free Oracle server once that exists, or GitHub for tests.
- For the two small servers today, a small custom timer bot on the free CCXT library (MIT licence) is the fit. The rules that tested best need one decision a day, so a heavy framework is not needed.
- Ruled out: Hummingbot (4 GB), Jesse (practice mode is paid), Superalgos (too heavy), Zenbot and Gekko (abandoned).
- GPL-3.0 allows private use with no duties. It would matter only if the bot were sold or given to others.

## 3. What the research says works

Full notes: research/strategies-2026-12-24.md.

- Only long-only trend following has support from several independent papers after costs: buy when the price is rising, sit in cash when it is falling.
- Earning the futures funding rate (carry) paid well until 2023 and has shrunk since.
- Grid bots, averaging-down bots, machine-learning price prediction, weekend and time-of-day rules have weak or negative evidence.

## 4. Test results (SIMULATED)

How the test was run:
- Free public Binance daily prices, 17 Aug 2017 to 23 Dec 2026, including coins that were later delisted (158 coins that were ever in the monthly top 25 by volume). No account or key was used.
- Rules and settings were fixed from the papers before the test and were not tuned. 25 rule versions, plus the carry and time-of-day tests.
- Each decision uses prices up to the day's close and is filled at the next day's opening price.
- Costs on every trade: 0.11% per side for Bitcoin and Ether, 0.15% for other coins. A second run doubles them.
- Start 17 Aug 2018 with $1,000. April 2025 to December 2026 is later than the papers' own data, so it is the unseen period.
- The engine was checked against a separate calculation (two rules, matched within 0.5%) and for use of future prices (none).

### All 25 versions, normal costs

| Rule | $1,000 became (Aug 2018 to Dec 2026) | Per year | Worst fall | Worst year | Losing years of 9 | Apr 2025 to Dec 2026 (unseen period) | Trades a year |
|---|---|---|---|---|---|---|---|
| Just hold Bitcoin | $7,148 | +26.5% | -77% | -65% | 4 | -44.7% | 0 |
| Just hold Ether | $4,807 | +20.7% | -79% | -68% | 5 | -19.9% | 0 |
| Just hold half Bitcoin, half Ether | $7,164 | +26.6% | -77% | -67% | 4 | -30.9% | 2 |
| Breakout trend, small steady size, Bitcoin | $3,312 | +15.4% | -20% | -10% | 4 | -4.4% | 110 |
| Breakout trend, full size, Bitcoin | $8,924 | +29.9% | -47% | -24% | 4 | -4.4% | 109 |
| Breakout trend, small steady size, Ether | $2,632 | +12.3% | -15% | -3% | 3 | +4.8% | 109 |
| Breakout trend, full size, Ether | $11,614 | +34.1% | -40% | -10% | 3 | +10.2% | 107 |
| Breakout trend, small steady size, Bitcoin + Ether | $2,974 | +13.9% | -15% | -7% | 4 | +0.3% | 219 |
| Breakout trend, full size, Bitcoin + Ether | $11,340 | +33.7% | -38% | -17% | 4 | +3.6% | 216 |
| Breakout trend, small steady size, top 10 coins | $1,905 | +8.0% | -15% | -7% | 4 | +0.1% | 1015 |
| Breakout trend, full size, top 10 coins | $5,286 | +22.0% | -52% | -29% | 4 | -7.0% | 1029 |
| Breakout trend, small steady size, top 20 coins | $1,539 | +5.3% | -13% | -6% | 3 | +0.2% | 1713 |
| Breakout trend, full size, top 20 coins | $2,774 | +13.0% | -52% | -28% | 4 | -6.4% | 1940 |
| 28-day momentum, Bitcoin | $19,610 | +42.8% | -52% | -42% | 3 | +12.1% | 68 |
| 28-day momentum, Ether | $31,528 | +51.1% | -58% | -21% | 3 | +94.5% | 64 |
| 28-day momentum, Bitcoin + Ether | $31,744 | +51.3% | -54% | -30% | 2 | +53.5% | 133 |
| 28-day momentum, top 10 coins | $15,850 | +39.2% | -58% | -41% | 4 | +5.8% | 649 |
| Above 20-day average, Bitcoin | $6,402 | +24.9% | -67% | -45% | 3 | +10.3% | 42 |
| Above 20-day average, Bitcoin + Ether | $13,848 | +37.0% | -51% | -33% | 3 | +31.5% | 80 |
| Above 50-day average, Bitcoin | $34,523 | +52.8% | -58% | -50% | 2 | +28.0% | 20 |
| Above 50-day average, Bitcoin + Ether | $39,958 | +55.5% | -56% | -41% | 2 | +83.6% | 40 |
| Above 100-day average, Bitcoin | $26,097 | +47.7% | -38% | -21% | 2 | +9.1% | 12 |
| Above 100-day average, Bitcoin + Ether | $20,171 | +43.3% | -54% | -34% | 3 | +30.8% | 28 |
| Buy last fortnight's strongest 6 of the top 20 coins, weekly | $985 | -0.2% | -93% | -81% | 4 | -43.0% | 299 |
| Same, only coins in an uptrend | $6,644 | +25.4% | -79% | -51% | 4 | +11.1% | 211 |

2018 and 2026 are part years.

### Year by year, the main ones

| Rule | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| Just hold half Bitcoin, half Ether | -50% | +35% | +387% | +195% | -67% | +121% | +77% | -4% | -48% |
| Breakout trend, small steady size, Bitcoin + Ether | -2% | +20% | +52% | +25% | -7% | +19% | +23% | -2% | -3% |
| Breakout trend, full size, Bitcoin + Ether | -4% | +48% | +166% | +105% | -17% | +32% | +41% | -2% | -8% |
| 28-day momentum, Bitcoin + Ether | -23% | +15% | +354% | +219% | -30% | +70% | +34% | +38% | +5% |
| Above 50-day average, Bitcoin + Ether | -17% | +38% | +315% | +174% | -41% | +94% | +44% | +44% | +20% |
| Buy last fortnight's strongest 6 of the top 20 coins, weekly | -43% | +36% | +322% | +99% | -81% | +66% | +11% | -39% | -44% |

### Costs and Indian tax

| Rule | Per year, normal costs | Per year, doubled costs | Per year after Indian tax (illustration) |
|---|---|---|---|
| Breakout trend, small steady size, Bitcoin + Ether | +13.9% | +13.2% | +7.0% |
| Breakout trend, full size, Bitcoin + Ether | +33.7% | +31.5% | +16.6% |
| 28-day momentum, Bitcoin + Ether | +51.3% | +49.5% | +27.6% |
| Above 50-day average, Bitcoin + Ether | +55.5% | +53.0% | +29.1% |

The tax column is an illustration: 31.2% taken from every winning sale with no credit for losing sales, which is how the research note reads the Indian rule for spot crypto. It ignores the 1% withheld on each sale (a credit against the same tax).

### What lost or failed

- Holding only: $1,000 in Bitcoin and Ether became $7,164, but fell 77% on the way and lost 31% in the unseen period.
- Buying the strongest coins each week: lost money overall ($1,000 became $985) with a 93% fall.
- Spreading trend rules over the top 10 or top 20 coins did worse than Bitcoin and Ether alone, with about 5 to 9 times the trades.
- Buying Bitcoin from 9 PM to 11 PM UTC each day: +757% before costs, but minus 77% after futures fees and minus 99% after spot fees. The average move (0.075%) is smaller than the fee.
- Carry (hold the coin, short the future, collect funding): about 6% to 7% a year from January 2020 to November 2026, but only about 2% a year in the unseen period. It also needs a real futures margin account.
- Every trend rule still had losing years. 28-day momentum lost 30% in 2022 and fell 54% at worst. The 50-day average rule lost 41% in 2022.
- The low-risk breakout version made nothing in the unseen period (+0.3%), though holding lost 31% in the same months.

### How far to trust it

- Eight years is about three crypto cycles. That is a short history.
- The gain over simply holding comes mostly from sitting in cash during crashes. In sideways markets these rules lose small amounts often.
- 25 versions were tried. The best of 25 always looks better than it is. The 50-day average rule is the best of three averages tested (20, 50, 100), so read it with the other two.
- A random-timing check of the 50-day average rule on Bitcoin (same time in the market, shuffled dates, 500 tries) beat the real rule 0.2% of the time.
- A backtest cannot show an exchange freezing withdrawals, an outage or a rule change.

## 5. Indian rules (information, not an advocate's advice)

Full notes with official sources: research/india-rules-2026-12-24.md.

- Tax on spot crypto gains is 30% plus 4% cess. Only the purchase cost is deductible. A loss on one sale cannot reduce the gain on another, and losses do not carry forward.
- 1% is withheld on the value of every sale. It is a credit against the final tax.
- Crypto futures are not named in the law. Indian exchanges say futures are taxed as business income with no 1% withholding. The tax department has not confirmed this.
- 18% GST applies to exchange fees.
- Every sale is reported in the tax return. Exchanges report to the tax department from 1 April 2026.
- Exchanges must be registered with the Financial Intelligence Unit. The list as on 9 March 2026 included CoinDCX, CoinSwitch, ZebPay, WazirX, Mudrex, Giottus, Delta Exchange, Pi42, Binance, KuCoin, Bybit and Coinbase India. OKX, Kraken, Bitget, MEXC and Gate were not on it. Changes after 9 March were not verified.
- Sending money abroad to fund a futures margin account is not permitted under the remittance scheme.
- Crypto is not banned and not regulated in India. There is no investor protection.
- A practice account with no real money creates no tax and nothing to report.

What this means for the bot: the tax rule punishes frequent trading, so the slow rules (40 to 130 trades a year) suit it and fast rules do not.

## 6. Proposed practice run (waits for a yes)

- Two rules side by side on Bitcoin and Ether, one decision a day: the breakout trend rule (low risk) and the 28-day momentum rule (higher return, deeper falls).
- Practice only: live public prices, pretend money, no exchange account, no keys, no orders.
- A daily line with what each rule holds and its pretend balance.
- Opening an exchange account, accepting its terms and any real-money switch stay with Akhil.

## Files

- backtest-2026-12-24/: the test code, results.csv (every version, three cost cases, three periods), equity curves, carry and time-of-day results, and the downloader.
- research/: the three research notes with their sources and what could not be verified.
- server-measure-*.log: the raw server readings.
