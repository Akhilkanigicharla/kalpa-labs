# How Kalpa uses marketing-psychology (MIT, unmodified copy)

Use it for offers, landing pages, pricing pages, pilot pitches and ad copy (Kavi, Echo, Deals agents; Claude reviews).
Kalpa rules win where they differ:
- **Opt-in only.** Ignore any advice to pre-select subscriptions or use opt-out defaults: WhatsApp Business policy and DPDP require clear, active opt-in (CLAUDE.md rule 4). No pre-ticked consent boxes.
- **No dark patterns:** no fake scarcity or countdowns, no fake "only 2 left", no confirm-shaming, no hidden costs, no invented reviews or numbers (UX-PATTERNS #14: no dark patterns; ASCI).
- Real scarcity is fine when true (e.g. "first 50 founding buyers" if we actually cap it) and must be enforced in code.
- Every persuasive line must still be true: never claim more than is built (rule 18 Oct: the site must not claim more than is built).

## Added 24 Dec 2026 (A622, reel "10 Claude skills"): copywriting, copy-editing, cro, launch, pricing, social, offers
Markdown only, unmodified, commit `52e78c7`. Each skill's `evals` JSON, scripts and the repo's `tools/` (paid partner tools) are left out.
Who reads them: Claude sessions writing or reviewing any product page, store listing, price, launch plan or social post, in every world (b1 to b8 and the HQ site). The free marketing agents keep their short skills in `00-hq/marketing/skills/`; these long ones are the reference those are checked against.
Kalpa rules win where they differ:
- **Free only.** Ignore every paid tool, partner or service a skill names.
- **No scraping and no listening scripts.** `social/references/listening.md` shows `curl` calls to Reddit and Hacker News: do not run them. Our research runs in `whatpeoplesay.yml` on sources we are allowed to read (rule 4).
- **Nothing is posted or sent** by a skill. Posts go through the approve-or-skip queue; outreach is never sent without Akhil (rule 9).
- **Prices and offers** are Akhil's to decide. A skill may propose; the number on a page changes only on his word.
- Every claim needs a checked source; no invented reviews, numbers or urgency (the rules above still apply).
- Brand voice stays `00-hq/marketing/skills/brand-voice.md`; world-wide audience, not India only.
