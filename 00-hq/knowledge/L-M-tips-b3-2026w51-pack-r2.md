# L-M-tips-b3-2026w51-pack-r2 · Legal check of M-tips-b3-2026w51-pack-r2 (marketing): Marketing pack for legal review: posts, page and outreach (M-tips-b3-2

_Agent: Vidhi · model nvidia/nemotron-3-ultra-550b-a55b:free · Vigil: PASS (openai/gpt-oss-120b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-19T08:57:19Z · status: needs Akhil/Claude review_

Scope: M-tips-b3-2026w51-r2.md · Marketing posts (3 English, 3 Telugu) for Kalpa Labs brand accounts targeting working exam aspirants; CTA drives to Telegram channel

Findings (max 10, P0 first):
1. P0 · L1 · MISSING: legal name, address, email, phone in footer/profile · Rule: E-Commerce Rules require identity on every commercial communication · Fix: Add profile bio spec with "Kalpa Labs, Hyderabad, contact@kalpalabs.in, +91-XXXXXXXXXX" [UNVERIFIED]
2. P0 · L2 · MISSING: grievance officer name and contact (48 h / 1 month) · Rule: E-Commerce Rules + DPDP require named grievance channel · Fix: Add "Grievance Officer, grievance@kalpalabs.in" [UNVERIFIED] to profile bio spec
3. P0 · L29 · "Join the Kalpa Labs Telegram channel" · Rule: TRAI TCCCPR requires opt-in log, STOP honoured, no bulk SMS · Fix: Ensure Telegram join flow logs opt-in and honours STOP; add "Reply STOP to opt out" [UNVERIFIED] to CTA
4. P0 · L26 · MISSING: data, purpose, retention, delete route, contact for Telegram join · Rule: DPDP/SPDI require privacy notice at collection point · Fix: Link privacy policy in Telegram channel description; add "We keep data only to send updates; delete on request" [UNVERIFIED]
5. P1 · L18 · MISSING: outcome disclaimer for study advice · Rule: Edtech ads need "no guaranteed selection" disclaimer · Fix: Add "Results vary. Not a guarantee of exam selection." [UNVERIFIED] to each post
6. P1 · L27 · MISSING: separate marketing and WhatsApp opt-in for Telegram channel · Rule: DPDP + WhatsApp policy require distinct consent · Fix: Ensure Telegram join is marketing-only opt-in; no WhatsApp pre-tick [UNVERIFIED]

Facts check: No prices, refunds, or plans mentioned in posts; match (nothing on sale per COMPANY FACTS)

Not legal advice: checked against Kalpa checks L1-L30 only.

Lawyer read: none needed for these findings
