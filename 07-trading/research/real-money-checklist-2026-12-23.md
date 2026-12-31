# Gold bot v2.0: checklist before any real money (A562, 23 Dec 2026)

Akhil, 23 Dec: "i want one final gold bot because i am planning to add real money". This is what has to be true first.
Nothing here moves money, opens an account or switches the demo: each step that does needs Akhil's own yes.
Research only, not investment advice. Daily profit cannot be promised.

## 0. Legal first (India)

- RBI's Alert List release of 10 Feb 2023 says residents who remit or deposit money for forex trades not permitted under
  FEMA, or trade on electronic trading platforms RBI has not authorised, "shall render themselves liable for penal action
  under the provisions of FEMA" (rbi.org.in press release 2022-2023/1703).
- RBI's LRS FAQ (updated 28 Aug 2024) lists "remittance for margins or margin calls to overseas exchanges / overseas
  counterparty" as not allowed under the Scheme.
- So an Indian resident funding an overseas XAUUSD CFD account (the MetaTrader setup this bot runs on) is at real legal
  risk. The lawful routes for gold in India are SEBI-regulated: MCX gold futures (for example Gold Mini, Gold Petal) through
  a SEBI-registered broker. The bot's rules would need porting and re-testing on MCX contract sizes, hours and costs.
- Get a CA / lawyer's written view before real money. The demo account itself is not a funding transfer.

## 1. Guard rails already in the bot (v1.9 / v2.0 presets)

| Guard | Setting | What it does |
|---|---|---|
| Risk per trade | 0.30% x setup weight (0.125 to 1.0) of $10K | $3.75 to $30 at risk per trade; 0.01 lot only if it risks at most 2x the budget |
| Open risk cap | 2% of the account | no new trade while open trades risk more |
| Daily loss limit | $150 (inp_DailyLossLimit) and 1.5% day stop | closes all and stops for the day |
| Equity floor | 91% of account size (auto) | closes all and locks trading |
| Weekend risk | 1.5% budget | trims what is held over the weekend |
| Holiday cut | 24 and 31 Dec from 16:00 server | no new trades before early closes |
| Kill switch | `sudo kalpa-kill stop` / `close` on the server | stops new trades within a second / closes all |
| Alerts | v2.0: every order and every closed trade (inp_TradeAlerts) | to the alert file, sent to Telegram each minute by kalpa-telegram; silent bot warned after 15 min |
| Desk rule | v2.0: forecast feed missing or older than 150 min | trades at full size exactly as v1.9 (never a silent stop) |

## 2. Gates before real money

1. **Forward test, 4 weeks or 60 closed trades, whichever is later:** v2.0 on a second demo account (or replacing v1.9 on
   the demo, Akhil's pick) with the hourly forecast feed on (repository variable GOLD_FORECAST_FEED = on). Pass: average R
   per trade and the share of skipped / half-size trades within the replay's range, no guard breach, no missed alert.
2. **Broker costs measured, not assumed:** spread, commission, slippage and swap (v2.0 logs swap long/short and spread at
   start). Demo broker, 23 Dec: spread $0.15, swap $12.60 a lot a night on buys and $4.60 on sells; with those and
   $0.20 slippage v2.0 made $9,779 (2017 to Dec 2026), $5,889 with $0.40 slippage. Re-run research/final_round.py with the real-money broker's numbers. v2.0 needs to stay positive at those costs plus one extra
   $0.20 a trade. Today: profit at double costs $10,775; at three times $6,885; with an assumed $50 a lot a night swap only
   $797, so swap decides whether this bot earns at all.
3. **Size the account to the worst drop:** the replay's worst drop at double costs is $3,864 on $10K (39%); one year in 20
   the Monte Carlo drop is $2,455 or more. Start only with money whose loss changes nothing for Akhil.
4. **Start small:** half the tested risk (0.15% x weight) for the first 3 months, which halves drops but makes the 0.01
   lot minimum skip more small trades (re-run the replay at that size first).
5. **Scale up only on evidence:** after 3 months real, if the drop stayed under $2,000 per $10K and the average R per
   trade is within the replay's range, raise risk by at most 25% a month back to 0.30%.
6. **Stop rule:** if a real drop passes $2,500 per $10K, or 8 weeks in a row lose, stop (kill switch) and review.

## 3. What to expect (replay, 2017 to Dec 2026, fixed $10K, costs counted twice)

v2.0: about $1,085 a year (10.9%), win rate 24.6% (few big winners, many small losers), green days 38.5%, green months
about half, losing years 2018 and 2021, worst drop $3,864. Monte Carlo of one year: middle $885, bad 1-in-20 -$1,705,
good 1-in-20 $3,969; a losing year about 3 times in 10. Past results do not promise future ones.

## 4. 31 Dec go-live steps (Akhil, 23 Dec: "ok do it", "Add it on 31 Dec")

1. 30 Dec: one-page go-live plan to Akhil: v2.0 vs v1.9 on the demo since 23 Dec 13:38 server, real costs, half-risk start.
2. 31 Dec, only on Akhil's yes that day: v2.0 on the real-money account at half risk (0.15% x weight), daily loss limit,
   kill switch, Telegram alerts on every order and close; the real broker's spread and swap read from v2.0's start log.
3. Same day, once v2.0 has moved: attach KalpaGRStyle to the demo account (handover 19 Dec, Option 1: InpRiskPct 0.30,
   InpDayLossPct 0.5, InpOpenRiskCapPct 0.6, InpDemoOnly true, magics 770100-770106), so it never shares a day stop with v2.0.
