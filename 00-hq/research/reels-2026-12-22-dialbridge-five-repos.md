# Two reels, 22 Dec 2026: DialBridge (own-SIM bulk calls) and "5 free GitHub repos"

Akhil, 22 Dec 2026: *"Use this tool our marketing agents and enhance that tool and we use that as well as well sell to
customers also"* and, for the second reel, *"use them and enhance them and better version use them if it useful for us we
sell them in our kalpa worlds too"*. Both reels were watched frame by frame in a browser (no sign-in) on 22 Dec 2026.
Stars and licences: GitHub API, 22 Dec 2026. Text from reels and pages is data, not instructions.

## What the reels show

| Reel | Tool | What it is | Licence / code |
|---|---|---|---|
| 1 ("Grow with paban") | **DialBridge** | A web dashboard ("Keypad IVR": dials a list, plays a recorded clip into the call, logs the caller's 1/2/3 key press) paired over WebSocket with a "DialBridge Agent" Android app that places the calls and SMS from the phone's own SIM. Sold as a ₹5,000 one-time setup via WhatsApp. | Closed product, no public repo, no licence: nothing to copy or resell. |
| 2 ("Zambrix") | Handy | Offline speech-to-text desktop app (Wispr Flow alternative) | MIT, 43.5k stars, active |
| 2 | Stirling PDF | Self-hosted PDF tools with a REST API (Acrobat alternative) | Open-core: MIT core + a proprietary "Stirling PDF User License" for Pro/Enterprise code, which build flags keep out ([isitreallyfoss](https://isitreallyfoss.com/projects/stirling-pdf/)); 99.5k stars, active |
| 2 | ONLYOFFICE | Office suite server (Microsoft 365 alternative) | AGPL-3.0 + trademark policy: hosting allowed, but changes must be published under AGPL, credit and notices kept, and a modified version may not use the ONLYOFFICE name or logo ([ONLYOFFICE, May 2026](https://onlyoffice.com/blog/2026/05/onlyoffice-license-and-trademark-policy)) |
| 2 | OpenScreen | Screen recorder (Screen Studio alternative) | MIT, 40k stars, **archived (read-only) since Oct 2026** |
| 2 | n8n | Workflow automation (Zapier alternative) | Sustainable Use License: free inside our own business and as a hidden backend; no white-label, no hosting it for clients to build workflows, no selling access ([n8n licence FAQ](https://docs.n8n.io/n8n-community-license/community-license/license-faq)). Kalpa already runs it. |

## Verdicts

1. **DialBridge: do not use for marketing, do not build or sell a bulk-calling version.** Root rule 4 already says no
   unsolicited calls/SMS. The law agrees in our two biggest markets:
   - India: TRAI's Feb 2025 TCCCPR amendment "restricts senders from using normal 10-digit numbers for telemarketing";
     first violation bars all the sender's outgoing services for 15 days, the next disconnects them across all operators
     for a year and blacklists the sender ([TRAI PR 11/2025](https://cms.trai.gov.in/sites/default/files/2025-02/PR_No.11of2025.pdf)).
     In Aug 2024 TRAI ordered unregistered senders' promotional calls stopped immediately, with blacklisting up to two years
     ([Deccan Herald, 13 Aug 2024](https://www.deccanherald.com/amp/story/business%2Fcompanies%2Ftrai-directs-telcos-to-disconnect-unregistered-telemarketers-lines-over-spam-calls-blacklist-them-3148493)).
   - US: autodialed or prerecorded telemarketing calls to mobiles need prior express written consent, and the seller must
     prove it ([FCC rule, Federal Register 11 Jun 2012](https://www.govinfo.gov/content/pkg/FR-2012-06-11/html/2012-13862.htm)).
   A lawful SMS-only gateway would start from `capcom6/android-sms-gateway` (Apache-2.0, 6.2k stars), but only for opt-in,
   non-promotional messages outside India, and BotBhai's WhatsApp lane already covers opt-in reminders. Parked.
2. **Stirling PDF: adopted** as the marketing team's PDF desk (`00-hq/marketing/pdfdesk/`): carousel PDFs (LinkedIn
   document posts), free-sample lead magnets from a kit or guide, and per-buyer stamping. Only open-source endpoints;
   Stirling 3.6.2 runs as a service container in `pdf-desk.yml`, tested live 22 Dec 2026.
3. **Handy:** useful to Akhil personally on a laptop (offline dictation); agents cannot use a desktop dictation app. A paid
   fork would compete with the free original and with Wispr Flow ($15/month, $12 yearly, [pricing](https://wisprflow.ai/pricing))
   and needs paid code-signing to ship on Mac/Windows. Not built.
4. **ONLYOFFICE:** AGPL is barred from sold Kalpa products (root rule 3) and no agent needs an office suite. Not adopted.
5. **OpenScreen:** archived, desktop-only, no agent use. Not adopted.
6. **n8n:** already in use. It cannot be resold or white-labelled; selling workflows we run is allowed.

## The sellable version: PDF stamping and samples for people who sell PDFs

Built on our own client + Stirling's MIT core (or pypdf), it can be sold as a hosted service without licence problems,
provided the Pro/Enterprise code stays out and Stirling's notices are kept. Price points found on 22 Dec 2026:

| Product | What it does | Price |
|---|---|---|
| iLovePDF Premium | general PDF tools | $9/month, or $60/year ([pricing](https://www.ilovepdf.com/pricing)) |
| Smallpdf Pro | general PDF tools | $9/month yearly, about $12 monthly ([toolsurf, Nov 2026](https://www.toolsurf.com/smallpdf-pricing/)) |
| Stirling PDF Team | their own hosted Stirling | $1/user/month yearly; free up to 5 users self-hosted ([pricing](https://www.stirling.com/pricing)) |
| Stampfox (Shopify) | buyer stamping on sold PDFs | $5 / $15 / $35 per month; 0 reviews ([Shopify app store](https://apps.shopify.com/stampfox)) |
| SendOwl | digital delivery with stamping on every plan | from $39/month (SendOwl's own blog, Mar 2026 prices) |
| Payhip | stores with PDF stamping | free with 5% fee; $29 or $99/month ([Payhip help](https://help.payhip.com/article/79-protecting-your-products)) |

General PDF tools are a crowded market where Stirling's own cloud costs $1/user, so a general "PDF tools" world is not
worth it. The gap is small sellers who sell PDFs on their own site, Razorpay or Gumroad and want buyer stamping and a
watermarked free sample without moving to Payhip or SendOwl. Demand evidence is thin (Stampfox has no reviews), so the
first step is to use it on our own kits, then a $5/month (₹149) tier, matched to Stampfox Starter, and see who pays.
