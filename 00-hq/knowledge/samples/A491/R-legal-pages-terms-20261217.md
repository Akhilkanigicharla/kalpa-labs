# R-legal-pages-terms-20261217 · Terms, refund and delivery pages vs company facts (Thursday)

_Agent: Niti · model gemini-3.8-flash · Vigil: PASS (nvidia/nemotron-3-ultra-550b-a55b:free, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-13T10:53:00Z · status: needs Akhil/Claude review_

Scope: `00-hq/site/terms.html`, `00-hq/site/refunds.html`, `00-hq/site/shipping.html` · Missing pages: none

Findings (max 10, P0 first):
1. P0 · L1 · "Hyderabad, Telangana, India" · Rule: Complete physical business address must be listed in footer/contact · Fix: Add the complete registered operational street address in Hyderabad alongside city and state.
2. P0 · L1 · MISSING: Phone number in contact sections · Rule: Phone number must be provided for merchant identity · Fix: Add a working operational customer contact phone number to the contact paragraphs across all three pages.
3. P0 · L4 · "Works or refund within 7 days: if the copy link fails or a formula is wrong, we fix it within 48 hours or refund in full." · Rule: Refund policy must match decided COMPANY FACTS rules without invented terms · Fix: Remove the 48-hour conditional fix period unless added to COMPANY FACTS; align with decided refund terms.
4. P1 · L3 · "₹99 (India), $4.99 (outside India)" · Rule: Stated prices must match approved COMPANY FACTS · Fix: "₹99, unlock lasts 30 days" (remove $4.99 international price until decided in COMPANY FACTS).
5. P1 · L4 · "As written in your signed agreement. You can ask for a refund within 7 days of paying. After 7 days there is no refund, including if you stop a yearly plan early." · Rule: Refund rules must not contradict COMPANY FACTS · Fix: "As agreed in your written agreement. BotBhai fees are charged only after a pilot and only if the owner says yes."
6. P1 · L4 · "As on the Tab Lifeboat terms page: ask within 14 days of buying for a full refund." · Rule: Stated refund terms must be authorized in COMPANY FACTS · Fix: Mark refund window as governed by Tab Lifeboat facts or record Akhil's explicit approval for 14-day refunds in COMPANY FACTS.

Facts check:
- Exam kits: terms says ₹199 a kit, ₹499 bundle; facts say ₹199 a kit, ₹499 bundle (all 6 kits). Match.
- Kalpa Photo Studio: terms says ₹99 (India), $4.99 (outside India); facts say ₹99, unlock lasts 30 days ($4.99 is unverified/invented).
- Telugu naming kit: terms says ₹199; facts say ₹199 (held). Match on price.
- Bhasha Kids family pack: terms says $9.99; facts say $9.99 (held). Match on price.
- Kalpa QR shop stand: terms says ₹399; facts say ₹399. Match on price.
- Agent template: terms says ₹299 / $9, setup-call tier ₹499 / $15; facts say ₹299 / $9, setup-call ₹499 / $15. Match.
- Tab Lifeboat Pro: terms says "As shown in the extension"; facts say $1.99/week (₹99), $2.99/month (₹149), $12 lifetime (₹599). Match.
- BotBhai prices: terms says "As quoted in your written agreement"; facts list exact setup and monthly fees. Acceptable for custom B2B, but terms omit listed standard tiers.
- Refunds for Photo Studio, Telugu naming kit, Bhasha Kids, Agent template: pages say 7-day refund if it does not work as described; facts say full refund if asked within 7 days and it doesn't work as described. Match.
- Delivery promises: Exam kits (email within 24h), browser unlocks (instant), agent template (download link within 24h), QR stand (leaves within 3 working days, delivery within 2 working days in Hyderabad). Facts do not fix delivery SLA; UNVERIFIED in facts but matches draft scope.

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: NEEDS LAWYER - Physical address formatting and customer phone contact requirements under E-Commerce Rules 2020 must be finalized before making payment pages live.
