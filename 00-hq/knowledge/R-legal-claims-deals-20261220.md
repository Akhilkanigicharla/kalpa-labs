# R-legal-claims-deals-20261220 · Affiliate and deal-price check: Telugu Deals site (Sunday)

_Agent: Satya · model gemini-3.8-flash · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-19T18:51:31Z · status: needs Akhil/Claude review_

Scope: 05-deals/site/src/pages/index.astro · Telugu Deals site home page listing money calculators

Findings (max 10, P0 first):
1. P0 · L1 · MISSING: legal name, address, email and phone number in footer · Rule: Platform must display full legal identity in footer · Fix: Add footer component to Base layout containing Kalpa Labs legal name, physical address, contact email and phone number
2. P0 · L2 · MISSING: Grievance Officer name, contact details and response timeline · Rule: Platform must display Grievance Officer contact and 48 h / 1 month timeline · Fix: Add Grievance Officer name, email and 48-hour acknowledgment / 1-month resolution notice in footer

Claims backed by the files:
- "Tax year 2026-27 rules. English and Telugu. No sign-up." (backed by index.astro, CALCS configuration, and free calculator status in COMPANY FACTS)
- "Free money calculators for India: tax 2026-27, SIP, EMI" (backed by COMPANY FACTS noting Telugu Deals calculators are free today)

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: none needed for these findings
