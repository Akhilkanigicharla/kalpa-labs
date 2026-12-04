# A383: latest-week trade list and a 2026 forward check on MetaQuotes-Demo data (5 Dec 2026)

Akhil (5 Dec 2026): "give me back results for the last one week, how many trades it takes and everything, entry and
exit, so that I compare with the live bot."

## 0. What is run, fixed before any result
New data: Hugging Face `bnq-ii/MT5_MetaQuotes-Demo_XAUUSD` (bars exported from the MetaQuotes-Demo server, the
same server as Akhil's demo; no licence stated, used for analysis only, not redistributed). Checked first against
our own file on the 8 days they share (2–9 Jan 2026): same clock (UTC), 1-minute changes correlate 0.997, mean
price gap $0.29. Its 1-minute bars stop on 4 Nov and start again on 1 Dec; the gap is filled with the same
server's 5-minute bars (fine for every timeframe of 15 minutes and up). Data ends Fri 4 Dec 2026 15:49 UTC.
Everything our tests used ended on 9 Jan 2026, so 10 Jan–4 Dec 2026 is data no rule or model here has seen.
Frozen settings, nothing tuned on the new data:
- Old live mix (what the demo server runs unless the rebuilt zip was installed): the seven limit-order streams of
  `rebuild.LIVE_W` (fresh_v long 1h/2h/4h, fresh_v short 2h, qm long 1h/4h, qm short 1h), 2R target, with the
  live clock rules (`ea_order.run_live`). The eighth, the scored EA+MSNR 1h engine, is listed only if its
  simulator returns prices; its simulator failed the no-edge check in A376 (too harsh).
- Rebuilt bot: fresh_v long 12h, 2R target, same clock rules.
- Brain v2 (A382, 1R target, best 10%): the 2026 model is trained on trades that ended before 1 Jan 2026.
  Its silver/currency inputs end in March 2025 and are empty in 2026, so it runs on 50 of its 56 inputs.
Output: (a) every trade of the week Mon 30 Nov–Fri 4 Dec 2026 with entry, stop, target, exit, result;
(b) totals for 10 Jan–4 Dec 2026 per stream. No pass rule: this is a look at unseen data, reported whatever it shows.
Why a list will not match the live account trade for trade: the live EA also applies spread, news, session and
risk guards, sizes by account risk, and its limit orders fill on ticks; the list shows where the rules alone trade.
Research only, not investment advice.
