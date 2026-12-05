# A422: $100K account and the road to a withdrawal (rules written before any result)

Akhil, 6 Dec 2026: "100k and enhance brain to next level so that it will make more profit and made withdrawal on funded account". Research only, not investment advice; nothing here is a reason to buy a challenge.

## 0. Rules (pushed before the code is run)

**Reading of the request (assumption, logged):** (1) replay the brains on a $100K E8 Pro account, where the lower-timeframe trades are big enough to place; (2) stop measuring only "challenge passed" and measure what he asked for: money withdrawn from the funded account. Until now no test went past the pass.

**E8 Pro rules used (E8 help centre; audited 26-27 Nov, pages read again 6 Dec from copies fetched 4-5 Dec):** challenge target 8% closed profit; static loss limit 8% of the initial balance; daily loss 2.5%; daily profit cap 2% of the initial balance in both stages, the excess is removed from the balance at rollover; one closed trade every 60 days; payouts can be requested any day once profit is at least 1% of the initial balance; 50% of that profit is paid out (the trader gets his share of it, 80% on the base plan), 50% stays as buffer; after the first payout the loss limit moves to the initial balance for good.

**New in the simulator (both make results worse, not better):**
- Daily profit cap: closed profit above 2% of the initial balance in a server day does not count towards the target and is removed at rollover. Earlier replays (A399-A421) did not remove it.
- Funded stage: starts one day after the pass with a fresh balance; trades the same list with the same EA limits; ends at a breach (loss limit, daily loss, 60 idle days) or after 3 years from the challenge start.

**Assumptions where E8's pages are silent (stated, conservative):** trader share 80%; a later payout needs 1% new profit since the last one and pays 50% of that new profit only; the funded account is issued one day after the pass; a payout can be requested with trades open; challenge fee and any refund are not counted.

**Grid (72 settings, trials 438 to 509):** account $10K and $100K (every dollar limit and the lot cap scaled by 10); brain = session brain / earned-size brain (A421) / all-timeframes brain (A420); cushion sizing off / on (in the funded stage the cushion is measured from the loss limit in force, so from the initial balance after the first payout); risk 0.30% / 0.50%; payout requested at the first day-end with new profit of at least 1% / 4% / 8% of the initial balance.

**Starts:** first trading day of every month, January 2010 to November 2023 (each start has 3 full years of data).

**Measures per setting:** share of starts with at least one payout inside 3 years ("paid"); share where the account was closed with nothing withdrawn ("lost"); the rest ("waiting"); median days from start to first payout; mean and median total paid to the trader per start, in dollars and as % of the account.

**Pick rule:** for each account size, the setting with the highest mean paid per start among settings with "lost" at or below 10% of starts. No setting under 10%: no pick, and the report says so.

**What ships:**
- $100K pick: a log-only preset `E8_Pro_100K_brain.set` (`inp_DryRun=true`); any EA change it needs is off by default and must compile.
- $10K: reported only. The risk line of `E8_Pro_10K_brain.set` is Akhil's decision (C120, C121) and is not changed here. If cushion sizing is in a pick, the EA's cushion is made to follow the loss limit in force after a payout.
- Every number is reported, including where the earlier replays turn out to have been too kind.

**Known limits, stated now:** the brains were found on this data; 72 settings on the same lists is a lot of looking, so the pick is a ceiling; no floating loss; margin at 1:15 on metals is not modelled; real payouts are requested by hand, so the timing rule is a guide for Akhil, not something the EA does.
