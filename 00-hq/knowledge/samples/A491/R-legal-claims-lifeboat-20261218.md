# R-legal-claims-lifeboat-20261218 · Claims and subscription-trap check: Tab Lifeboat store listing (Friday)

_Agent: Satya · model nvidia/nemotron-3-ultra-550b-a55b:free · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-13T10:56:41Z · status: needs Akhil/Claude review_

Scope: 04-extensions/store/listing.md · Chrome Web Store listing for Tab Lifeboat tab saver extension

Findings (max 10, P0 first):
1. P0 · L17 · "Never lose your tabs again" · Rule: Absolute claim needs dated proof; tabs can be lost if device fails and no external backup · Fix: "Tab Lifeboat keeps a local copy of your tabs so you can restore them after a crash or update."
2. P0 · L4 · "Terms: https://akhilkanigicharla.github.io/kalpa-labs/terms.html" · Rule: Refund conditions and timeline must be live and clear; COMPANY FACTS says Terms/Refund pages not live · Fix: Remove link until terms page is live; add "Refund policy will be shown before any purchase."
3. P0 · L26 · "Policy: https://akhilkanigicharla.github.io/kalpa-labs/privacy.html" · Rule: Privacy policy must be live with data, purpose, retention, delete route, contact; page not live per COMPANY FACTS · Fix: Remove link until privacy page is live; keep in-description privacy summary.
4. P0 · L1 · MISSING: Legal name, address, email, phone in accessible policy · Rule: Identity required on platform · Fix: Add company identity to privacy policy when live.
5. P0 · L2 · MISSING: Grievance officer name and contact · Rule: Grievance officer with 48 h / 1 month timeline · Fix: Add to privacy policy when live.
6. P1 · L15 · MISSING: Yearly dark-pattern self-audit and certificate · Rule: Required from 1 Jan 2027 · Fix: Add audit note to privacy policy before 2027.
7. P1 · L3 · MISSING: Pro pricing and billing interval in listing · Rule: Total price and interval clear when sold · Fix: When Pro opens, show weekly/monthly/lifetime prices with intervals in listing.
8. P1 · L8 · MISSING: Auto-renew shown at price; easy cancel · Rule: Subscription trap rules · Fix: When Pro opens, add "Auto-renews weekly/monthly. Cancel anytime in Chrome Web Store."
9. P1 · L9 · MISSING: Renewal reminder · Rule: Drip/SaaS renewal reminder · Fix: When Pro opens, add "We email 7 days before renewal."
10. P1 · L14 · MISSING: Prior price 30-day low · Rule: Struck price = 30-day low from 1 Jan 2027 · Fix: When Pro opens, no struck price without 30-day proof.

Claims backed by the files: "Anonymous usage counts are off until you say yes" (privacy practices form); "Nothing is for sale yet" (COMPANY FACTS); functional claims (save, restore, snapshots, import, backup file, gentle restore, reminder) described as features in the listing.

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: none needed for these findings
