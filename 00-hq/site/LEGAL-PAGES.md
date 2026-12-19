# Terms, refund and shipping pages: decisions and sources

The pages are built by `00-hq/tools/legal_pages.py` (`python3 00-hq/tools/legal_pages.py`) and checked by
`tests/test_legal_pages.py`. They are drafts: `LAWYER_REVIEWED = False` keeps a draft banner and noindex on them and
keeps them out of the sitemap. A lawyer reads them before launch; then Akhil sets the flag to True and adds the three
pages to sitemap.xml (the test says so).

## Decided by Akhil
| Rule | Decision | When |
|-|-|-|
| Photo Studio, naming kit, Bhasha Kids pack | Full refund within 7 days of paying if it doesn't work as described | 12 Dec 2026 |
| Agent template refund | Same 7 days | 12 Dec 2026 |
| BotBhai | Refund only within 7 days of paying; none after, yearly plans included | 13 Dec 2026 |
| GST | Not registered, no GST added | 13 Dec 2026 |

## Decided for Akhil on 13 Dec ("do it by yourself based on the place")
| Rule | Pick | Sources (read 13 Dec 2026) |
|-|-|-|
| Liability | Capped at the price paid, as far as law allows; does not limit Consumer Protection Act 2019 rights or liability for fraud or wilful misconduct | Legal 500, "Limitation of liability clauses in India": caps generally enforceable, consumer fora can void unfair terms under s.2(46) CPA 2019, fraud/wilful misconduct not excludable; CPA 2019 text (consumeraffairs.gov.in) s.2(46); artificer.legal drafting guide: cap "usually at the contract price" |
| QR stand cancellation | Free full refund until printing starts; none after (made to order) | Consumer Protection (E-Commerce) Rules 2020, rule 4 (general duties): no cancellation charge unless the seller bears the same; rules 6 and 7 must show return/refund terms; Razorpay terms cl.34: keep a fair cancellation policy and show it at purchase |
| QR stand damaged, unscannable, wrong or late | Photo within 7 days of delivery: free replacement or full refund, buyer's choice; late delivery can be refunded | E-Commerce Rules 2020, rules 6 and 7 (seller and inventory-seller duties): no refusing refunds for defective, not-as-agreed or late goods; mentoassociates and consumerprotection.in summaries of the same rules |
| Agent template contents and delivery | Runner, checker agent, beginner setup guide (free keys), two Claude skills; download link by email within 24 hours | The agent template build (sold on Razorpay in India, Gumroad abroad); kits use the same 24-hour email delivery |
| QR stand area | Hyderabad only for now | Kalpa QR offer plan, 08-microapps/research/earning-paths-qr-bhasha-2026-12-11.md: "delivered in Hyderabad", local print after payment |
| QR stand dispatch | Within 3 working days of the approved design proof | Same plan (print only after payment and proof). Business choice, not law; local print time is unverified |
| QR stand delivery time | Usually within 2 working days after dispatch | India Post 24/48 Speed Post covers all pin codes of six metros incl. Hyderabad (indiapost.gov.in FAQ, search excerpt; page blocked our reader); Tribune report via search excerpt; metro next-day norm in public answers |
| QR stand shipping charge | Included in ₹399 | Plan above ("₹399 each, delivered in Hyderabad"); E-Commerce Rules rules 6 and 7 require all charges incl. delivery to be shown |
| QR stand courier and tracking | India Post Speed Post or a local courier; tracking number by email at dispatch | E-Commerce Rules rules 6 and 7: delivery and shipment details; India Post track and trace (indiapost.gov.in premium services page excerpt) |

## Still open
- Emails (Akhil, 13 Dec): support hustlerlobo29@gmail.com for help, refunds and delivery; business
  aakhiil51458@gmail.com for business, legal and grievance matters. Flagged, not changed: the Telugu Deals kit pages
  (05-deals/site/src/lib/delivery.ts "Help" line and src/pages/kits/thanks.astro "Problem?" lines) still send buyers
  to the business email. That site also has its own /legal/refunds and /legal/delivery pages, which should match these.
- Signed off 19 Dec 2026 (Akhil: "Merge all 5") after an AI legal read, with Hyderabad + email only: no street address
  (his rule) and no phone. The E-Commerce Rules r.4 and Razorpay's contact checklist ask for both; add a non-home business
  address or a business phone here if he gets one. No registered advocate has read the pages.
- Print shop deal for the QR stand (roadmap C136) must match the 3 + 2 working-day promise before the stand goes on sale.
