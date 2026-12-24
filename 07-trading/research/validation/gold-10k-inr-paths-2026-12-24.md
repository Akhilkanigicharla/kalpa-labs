# Gold bot with a ₹10,000 budget: three paths (A565, 24 Dec 2026)

Akhil, 23 Dec: thinking of ₹10,000; asked whether a funded (prop) account running our bot is better. Research only, not
investment or legal advice; an AI read, not an advocate's or CA's opinion.

| Path | Fits ₹10,000? | Our bot's edge after costs | Legal (India) | Worst case |
|---|---|---|---|---|
| Own overseas MT5 account | No: 0.01 lot risks $4-56 a trade = 4-56% of ~$100 | n/a, cannot size | RBI: residents trading forex on unauthorised platforms liable to FEMA penal action (10 Feb 2023 release); LRS bars margin remittances | the whole ₹10,000, plus FEMA risk |
| MCX Gold Petal (1 g) via SEBI broker | Yes: ₹12,371 a gram (Dhan, 23 Dec), margin min 6% + 1% ELM | No: ~₹10.9 cost a round trip vs ~₹1.9 average edge a gram a trade | Legal; needs broker API + static IP under SEBI retail algo rules (all brokers from 1 Apr 2026) and a full port off MT5 | slow loss to costs |
| Prop challenge (FTMO 2-step $10K) | Yes: €89 (~₹9,400 at 106/€, Wise, 27 Oct), refunded with first reward | Replay: 44% pass both steps at 0.30% risk | Grey area: fee is not margin, but no RBI ruling; FundedNext reported on the alert list (completetradersedge); payouts = business income (CA Niyati Shah, Business Today 2 Aug 2025) | the fee |

## MCX cost per Gold Petal round trip (Zerodha charges page, read 23 Dec)
Brokerage 2 x min(₹20, 0.03% x 12,371 = ₹3.71) = ₹7.42; CTT 0.01% sell = ₹1.24; MCX 0.0021% x 2 = ₹0.52; stamp 0.002% = ₹0.25;
GST 18% on brokerage + exchange = ₹1.43. Total about ₹10.9. Bot edge: $0.548 an ounce a trade (v1.8 list 2016-2026) = $0.0176 a gram
= about ₹1.9 at the MCX-implied ₹105.7 per dollar (12,371 / (3,640 / 31.1035)).

## Prop challenge replay (research/v21_prop_challenge.py, v1.8 trades, 257 starts 2016-2025, single costs)
| Risk | Pass step 1 | Pass both | Median days, step 1 | Funded 6 months: lost | Avg profit kept (80% share) |
|---|---|---|---|---|---|
| 0.30% | 62% | 44% | 129 | 26% | $834 |
| 0.60% | 47% | 27% | 48 | 58% | $2,059 |
| 0.90% | 38% | 19% | 28 | 72% | $3,602 |
Industry: about 14% of challenges pass and about 7% of participants get a payout (FPFX Tech study of 300,000+ accounts,
Finance Magnates 18 Sep 2024, via the5ers.com); ATFunded June 2025: 6% reached funded (Finance Magnates 8 Jul 2025).
FTMO rules: +10% / +5%, 5% daily, 10% max loss, no time limit, min 4 days, 80% split, EAs allowed (tradingfinder, Feb 2026;
fxempire 20 Dec 2026; propfirmmatch). India not seen on fxempire's truncated restricted list: check at sign-up.

## Live demo is worse than the replay
Since 10 Dec: 22 closed, 6 wins. Since v2.1 (23 Dec 17:48 server): 5 closed, all losses, -$34.39, as gold rose to ~3,650
while pullback setups sold; pullback M5 switched itself off after 2 losses as designed. Balance $9,752.22 at 24 Dec 11:01 server.
