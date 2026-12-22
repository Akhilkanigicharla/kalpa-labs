# Launch-exposure 20 (Kalpa standard, Akhil 19 Dec 2026)
Source: Sir's reel (Numa by Animiste), shared 19 Dec 2026 as a link + screenshot. Applies to every Kalpa Labs product and page from now on, beside the earlier checklists (20 SaaS UX patterns, 20 SEO items, ~100 engineering items, 19 SaaS security holes, 17 design polish tips, 15 project docs, how normal users break apps).

1. Privacy policy
2. Terms of service
3. Refund policy
4. Cookie policy
5. Cookie consent banner (only if non-essential cookies/analytics are used; otherwise state "essential cookies only")
6. Check form consents (no pre-ticked boxes; consent text next to every form that collects data)
7. Collect only needed data (DPDP Act 2023 data minimisation)
8. Audit third-party SDKs/scripts (list each, what data it gets, remove unused)
9. Remove dark patterns (CCPA India Guidelines for Prevention and Regulation of Dark Patterns, 2023: no fake urgency, basket sneaking, confirm-shaming, forced action, subscription traps, drip pricing, disguised ads, nagging)
10. No hidden fees (final price incl. GST/fees shown before pay)
11. No fake reviews (only real reviews; CCPA/BIS online review standard IS 19000:2022)
12. No unsupported claims (every claim/number has a source or is removed)
13. Alt text on every meaningful image
14. Colour contrast WCAG 2.2 AA (4.5:1 text, 3:1 large text/UI)
15. Keyboard navigation (tab order, visible focus, no traps, skip link)
16. Business details (name, contact email, grievance officer contact per Consumer Protection (E-Commerce) Rules 2020; NO street address of Sir's anywhere)
17. Age consent for kids (DPDP: verifiable parental consent for under-18 data; no tracking/targeted ads at children)
18. Unsubscribe link in every marketing email/message
19. License stock images/fonts/icons (record source + licence for each asset)
20. Data deletion option (user can request deletion; documented process + response time)

## How it is checked
`python3 00-hq/tools/launch20.py` (Kalpa quality runs it on every push; any FAIL stops the merge). It reads every customer page
of the company site and the apps staged under it. Row 14 (contrast) is measured in a browser by `00-hq/design/ui_audit.py`
and the tap sweep. Rows a script can't judge (a claim that is true, a review that is real) are WARN for a person to read.

## Third-party scripts (row 8)
| Host | Why | Data it gets |
|---|---|---|
| checkout.razorpay.com, api.razorpay.com | Razorpay checkout, India payments | What the buyer types into Razorpay's own window; we receive email, phone, payment ID, amount |
| www.paypal.com | PayPal for buyers abroad (buttons hidden until keys are set) | What the buyer types into PayPal's window |
No analytics, ads, tag managers, session recorders or social pixels on any page. A new host needs a row here and in
`SDK_ALLOW` in `launch20.py` first.
