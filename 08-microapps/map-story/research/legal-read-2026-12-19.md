# Map Story: legal read, 19 Dec 2026

Read against the Kalpa legal checklist L1-L30 (`00-hq/agents/legal/CHECKLIST.md`, sources in
`00-hq/research/legal-india-2026-12-13.md`). Covers the sales page, the order and download pages, the skill licence
(`skill/map-story/LICENSE.md`), the done-for-you promises and the privacy notice paragraph. An AI review, not a registered
advocate's opinion: no issue found against the checks below except the open items; not legal advice.

## Fixed in this change
| Check | What was wrong | Fix |
|---|---|---|
| L1 Identity | Map Story pages had no business line | Footer: "Kalpa Labs, Hyderabad · Udyam UDYAM-TS-02-0382711", same as the kit pages. No street address (Akhil's rule). |
| L4 Refunds | No refund timeline; licence asked for an "order email" we never collect | FAQ "How do refunds work?": reply in 48 h, back to the way you paid, banks 5-7 working days. Licence s.4 now asks for the payment ID. |
| L26 Privacy | Privacy notice did not mention Map Story briefs or videos | `/privacy#map-story`: what we keep, why, who reads it (Groq, Cloudflare; no training per their terms), no name/phone/email, deleted 30 days after delivery, unpaid briefs after 2 days. The worker deletes on that schedule (`service/worker.py` cleanup, tested). |
| Promise match | Sales page says 20-45 s; the worker allowed 10-45 s | Worker now refuses stories under 20 s (tested). |
| Map wording | "India shown with its official outline" claimed more than the data is | Now "India drawn with its full borders as India shows them" (Natural Earth India point-of-view file; not a Survey of India map, as SKILL.md says). |

## Checked, no issue found
- **L3 Total price**: one price each, ₹299 / $9 one payment, ₹499 / $15 per video; no GST wording (L23: no GSTIN recorded).
- **L5 Delivery**: skill = download right after payment on `/map-story/download/`; video = private order page, at most 24 h, or a full refund.
- **L6 Pre-ticks**: the brief's agreement box starts unticked; no add-ons.
- **L7 Urgency**: no countdowns or "limited". The checkout's "opens for sale soon" shows only while sales are off and goes away at launch.
- **L8/L9**: no subscription, no later charges.
- **L16/L17**: no testimonials, no "best/No.1/100%".
- **L18/L19-L22/L25**: not an edtech outcome promise, no finance content, no earn-money claims.
- **L28 Kids**: licence asks a parent or guardian to buy for under-18s; briefs collect no personal details.
- **L30 AI content**: maps and text only, no realistic people.
- **Licence**: one-time, perpetual, for one person or one business; resale of the skill barred; videos belong to the buyer;
  liability capped at the price paid but consumer rights and fraud carved out; Indian law; Hyderabad courts plus the
  buyer's own consumer commission (Consumer Protection Act 2019). Third-party notices: Natural Earth (public domain),
  Noto fonts (OFL 1.1, licence file shipped). Trademark line for Claude/Anthropic.

## Open before go-live (need Akhil or are site-wide)
1. **L2 Grievance officer (P0, site-wide)**: no officer name and contact on any Kalpa page yet. The site-wide legal pages in
   PR 52 should carry it; Map Story's footer then links to it.
2. **L24 Razorpay pages (P0, site-wide)**: Terms, Refund and Shipping pages are in PR 52 and not live. Map Story should go
   on sale after them.
3. **Privacy notice translations (P1)**: the new `#map-story` paragraph is English only; the Telugu, Hindi, Tenglish and
   Hinglish sections need the same paragraph.
4. **Model terms (checked 19 Dec 2026)**: Cloudflare's Workers AI data-usage page says "Cloudflare does not use Customer
   Content processed by Workers AI to train AI models" (developers.cloudflare.com/workers-ai/platform/data-usage), and
   Groq's Trust Center FAQ says "Groq does not use customer data to train any models for Groq's own purposes"
   (trust.groq.com/faq). Same as the 19 Nov read in `00-hq/research/free-model-pii.md`. Re-read both on launch day.
