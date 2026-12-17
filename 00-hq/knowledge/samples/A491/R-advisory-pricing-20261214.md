# R-advisory-pricing-20261214 · Weekly pricing review against recorded rival prices (Monday)

_Agent: Mudra · model nvidia/nemotron-3-ultra-550b-a55b:free · Vigil: PASS (gemini-3.5-flash-lite, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-13T11:16:18Z · status: needs Akhil/Claude review_

Table:
| Product | Our price | Rival prices (source) | Our price / rival median |
|---|---|---|---|
| BotBhai Lite (monthly) | ₹999/mo | MioSalon ₹2,500/mo (00-hq/research/competitors-2026-11-11.md addendum), AiSensy ₹1,500/mo (same), Wati ₹2,699/mo (same) | 0.40 |
| BotBhai Standard (monthly) | ₹1,499/mo | MioSalon ₹2,500/mo, AiSensy ₹1,500/mo, Wati ₹2,699/mo | 0.60 |
| BotBhai Pro (monthly) | ₹4,999/mo | MioSalon ₹2,500/mo, AiSensy ₹1,500/mo, Wati ₹2,699/mo | 2.00 |
| Exam kit bundle (6 kits, lifetime) | ₹499 once | Testbook Pass ₹749/yr (00-hq/research/competitors-2026-11-11.md addendum) | 0.67 (1 rival only) |
| Tab Lifeboat Pro (monthly) | $2.99/mo | Toby $6/mo (04-extensions/research/v2-pricing-2026-12-12.md), Workona $7/mo yearly (same, 1-source), Partizion Pro $10/mo (same) | 0.43 |
| Tab Lifeboat Pro (lifetime) | $12 once | TabWars £5 (~$6.3), Tabs Outliner $15, TabGroup Vault $39, Side Space $39, One Tab Group $49.90 (all 04-extensions/research/v2-pricing-2026-12-12.md) | 0.31 |
| Tab Lifeboat Pro (weekly) | $1.99/wk (~$8.60/mo) | No rival weekly plan found in files | n/a |

Flags (max 5):
1. BotBhai Pro monthly ₹4,999 is 2.0× the median of verified rival monthly prices (₹2,500) — over 1.5× threshold.
2. Tab Lifeboat weekly plan $1.99/wk has no rival weekly price in any file; the v2-pricing research explicitly recommends dropping it.
3. Tab Lifeboat lifetime $12 is 0.31× the median rival lifetime price ($39) — near the 0.3× floor; research suggests $9 (₹499) or $7 launch.
4. Exam kit bundle ₹499 has only one verified rival price (Testbook ₹749/yr); median cannot be computed.
5. Agent template (₹299/$9), Photo Studio (₹99), Telugu naming kit (₹199), Bhasha Kids pack ($9.99), QR shop stand (₹399), BotBhai add-ons — zero rival prices in the provided files.

Maths:
- BotBhai Pro ratio: 4999 / 2500 = 2.00
- BotBhai Lite ratio: 999 / 2500 = 0.40
- BotBhai Standard ratio: 1499 / 2500 = 0.60
- Exam bundle ratio: 499 / 749 = 0.67
- Tab monthly ratio: 2.99 / 7 = 0.43
- Tab lifetime ratio: 12 / 39 = 0.31

Verdict: RECOMMEND (1) pause BotBhai Pro tier or reprice under ₹3,750/mo; (2) drop Tab Lifeboat weekly plan; (3) lower Tab Lifeboat lifetime to $9 (₹499) per research; (4) gather at least two more verified rival prices for exam kits before deciding; (5) do not set prices for products with no rival data until research exists.

Missing data:
- Rival prices for Agent template, Kalpa Photo Studio, Telugu naming kit, Bhasha Kids family pack, Kalpa QR shop stand, BotBhai win-back campaign, BotBhai website glow-up.
- Verified rival monthly prices for SalonBoost, Salonist, Dingg, Interakt (all marked UNVERIFIED in addendum).
- Verified Workona pricing (own page unreadable).
- Amazon Associates commission rates for Telugu Deals (Akhil's dashboard login needed).

Sources:
- `00-hq/research/competitors-2026-11-11.md` (including addenda)
- `04-extensions/research/v2-pricing-2026-12-12.md`
- `01-botbhai/docs/sales/prices.json` (confirms BotBhai ladder matches COMPANY FACTS)
