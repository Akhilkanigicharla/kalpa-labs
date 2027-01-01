# R-legal-claims-lifeboat-20270101 · Claims and subscription-trap check: Tab Lifeboat store listing (Friday)

_Agent: Satya · model qwen/qwen3.8-27b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-01T00:25:17Z · status: waits for the free editor (closer.py)_

Scope: 04-extensions/store/listing.md · Chrome Web Store listing for Tab Lifeboat (free extension with future Pro plan)

Findings (max 10, P0 first):
1. P0 · L8 · "every install starts with a 14-day Pro trial" · Rule: Auto-renewal must be shown at the price with easy cancel. · Fix: Remove the trial claim or add exact renewal price, billing interval, and cancel steps before launch.
2. P0 · L9 · "Once Pro goes on sale, you get a free month of Pro for each friend who pays (up to 12 a year)" · Rule: No later charges or hidden drip fees. · Fix: Remove referral reward promise until Pro pricing and terms are live and verified.
3. P1 · L3 · "Pro adds the focus timer, up to 20 schedules and up to 100 tabs per link" · Rule: One final price with clear billing interval. · Fix: State "Pro pricing opens soon" or list exact price and interval if live.
4. P2 · L13 · "Nothing is for sale yet; if a paid plan ever opens, its price will be shown first" · Rule: Deal price needs timestamp and "may change" note. · Fix: Add "Prices may change" and date of last update.
5. P2 · L26 · "Policy: https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html" · Rule: Privacy policy must state data, purpose, retention, delete route, contact. · Fix: Verify linked policy includes all required elements; if missing, update policy page.

Claims backed by the files:
- "No account" (verified in listing text)
- "Tabs stay on your computer" (verified in privacy section)
- "13 languages" (verified in listing text)
- "Free, with no daily limit" (verified in listing text)
- "14-day Pro trial" (UNVERIFIED: Pro not on sale per COMPANY FACTS)

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: NEEDS LAWYER - Subscription trial and referral reward terms require legal review before launch to ensure compliance with CCPA dark pattern guidelines and consumer protection laws.
