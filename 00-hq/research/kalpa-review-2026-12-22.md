# Whole-company review, 22 Dec 2026: every resource Akhil shared + the 20 app-psychology principles

Asked by Akhil, 22 Dec 2026 18:03 IST: "use all the resources and everything you have so far and check where Kalpa Labs and our products can be enhanced", then 18:05 IST: "not only this 20, all the resources I provided, check them and enhance it".

Companion file: `resources-inventory-2026-12-22.md` (every reel, screenshot, checklist, repo and tool he shared, marked Full / Part / None / Rejected, with the gap).

## How this was checked
- Inventory: all `00-hq/research/reel*`, `reels*`, `videos*` notes, the `00-hq/design` standards, `/mnt/project-files/standards`, task notes and ROADMAP ids (161 rows: 80 Full, 50 Part, 11 None, 20 Rejected on purpose).
- Live checkers on main, 22 Dec: `launch20.py` 38 pages, 559 pass, 20 warn, 0 fail (after this PR: 565 pass, 14 warn); `eng_check.py hq` 80 pass, 5 warn, 0 fail; `polishcheck.mjs` clean.
- Evidence and law: each claim below was read on its source page on 22 Dec 2026. Anything not read is marked "unverified". This is an AI legal read, not a registered advocate's opinion.

## The 20 principles: honest form, legal limit, where Kalpa stands

Legal limits used: India CCPA Dark Patterns Guidelines 2023 (13 patterns: false urgency, basket sneaking, confirm shaming, forced action, subscription trap, interface interference, bait and switch, drip pricing, disguised ads, nagging, trick question, SaaS billing, rogue malware; [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=1983994), list via [Bar & Bench](https://www.barandbench.com/law-firms/view-point/ccpa-steps-in-to-curb-dark-patterns)); EU UCPD Annex I ([EUR-Lex](https://eur-lex.europa.eu/eli/dir/2005/29/eng)) and DSA Art. 25; EU Omnibus 30-day prior-price rule (secondary source: [Shopify help](https://help.shopify.com/en/manual/compliance/legal/pricing-indication-directive)); US FTC fake-review rule, Aug 2024 ([FTC](https://www.ftc.gov/news-events/news/press-releases/2024/08/federal-trade-commission-announces-final-rule-banning-fake-reviews-testimonials)); FTC click-to-cancel rule vacated 8 Jul 2025, but ROSCA and state auto-renewal laws still apply ([Greenberg Traurig](https://www.gtlaw.com/en/insights/2025/7/eighth-circuit-vacates-ftcs-click-to-cancel-rule)); UK DMCC Act 2024, fake reviews and drip pricing banned from 6 Apr 2025 ([CMS](https://cms.law/en/gbr/legal-updates/the-dmcc-act-consumer-elements-come-into-force-from-6-april-2025)).

| # | Principle | Evidence (read 22 Dec) | Honest use for Kalpa | Never (law) | Kalpa today |
|---|---|---|---|---|---|
|1|Variable reward|unverified|A surprise bonus note or map style, never a paid loot box|Nagging (CCPA)|None|
|2|Loss aversion|Meta-analysis of 607 estimates, mean ≈1.96 ([AEA](https://www.aeaweb.org/doi/10.1257/jel.20221698))|True lines: "a crash costs you nothing" (Tab Lifeboat)|Confirm shaming|Part (TL copy)|
|3|Price anchoring|unverified (Tversky & Kahneman 1974)|Bundle vs today's real single prices: **added in this PR**|Fake "was" price; EU needs the 30-day lowest|Part → Full for kits|
|4|Reciprocity|Strohmetz et al. ([Cornell](https://ecommons.cornell.edu/items/49ee9efd-b182-49af-8346-a3c63391a552)), figures unverified|Free notes, free QR, free TL tier, 14-day BotBhai pilot|"Free" that costs anything (UCPD #20)|Full|
|5|FOMO|unverified|A real launch price with an end date that holds|False urgency (CCPA; UCPD #7)|None (correct)|
|6|IKEA effect|Norton, Mochon, Ariely 2012: builders paid $0.78 vs $0.48 ([Harvard DASH](https://dash.harvard.edu/bitstream/handle/1/12136084/norton%20mochon%20ariely%20third%20round[1].pdf))|Let buyers build their own study plan / tab packs / map route|none|Part (kit tracker)|
|7|Decoy effect|Economist test 84% vs 32%, weak and condition-dependent ([Wikipedia](https://en.wikipedia.org/wiki/Decoy_effect))|Only real tiers with their own value (TL week / month / lifetime)|Bait and switch|Part|
|8|Commitment & consistency|unverified|Free first step: mini-kit, pilot, notes|Subscription trap, SaaS billing|Full|
|9|Sunk cost|Arkes & Blumer 1985 ([Coglode](https://www.coglode.com/gem/sunk-cost-effect))|Show progress kept; export always open|Cancel harder than signing up (DSA 25(3), ROSCA)|Full (backup file, no lock-in)|
|10|Endowed progress|Nunes & Drèze 2006: 19% vs 34% completion ([RePEc](https://ideas.repec.org/a/oup/jconrs/v32y2006i4p504-512.html), [Coglode](https://www.coglode.com/nuggets/endowed-progress-effect))|Credit real steps already done ("syllabus loaded, 1 of 3 set-up steps done")|Fake progress|Part (tracker % only)|
|11|Curiosity gap|unverified|Preview questions the kit truly answers|Disguised ads, clickbait|Part (free notes)|
|12|Framing|unverified|"₹199 once" with the total always shown|Drip pricing (CCPA, UK)|Full ("full price" lines)|
|13|Loading the trigger|unverified (Fogg)|Opt-in reminder at a time the user picks (kit calendar)|Nagging; UCPD #26|Full (kits)|
|14|Fresh start|Dai, Milkman, Riis 2014: goal searches peak at new week/month/year ([Wharton](https://knowledge.wharton.upenn.edu/article/need-fresh-start-heres-begin/))|Plans that start on a Monday or the 1st; campaigns on 1 Jan|none|None|
|15|Tamagotchi effect|unverified|A study streak that grows, never guilt|Confirm shaming|None|
|16|Scarcity|Worchel et al. 1975 ([Coglode](https://coglode.com/nuggets/scarcity))|Real limits only, e.g. "Akhil takes 5 BotBhai set-ups a month" if true|False urgency (CCPA; UCPD #7)|None (correct)|
|17|Status|unverified|Earned badge or certificate of a finished syllabus|Fake follower counts (FTC)|None|
|18|Social proof|Goldstein, Cialdini, Griskevicius 2008: 35.1% → 44.1% ([ScienceDaily](https://www.sciencedaily.com/releases/2008/08/080822160338.htm)); 5 reviews → 270% purchase likelihood ([Spiegel](https://spiegel.medill.northwestern.edu/How-Online-Reviews-Influence-Sales), single source)|Real, verified buyer reviews only, collected after delivery|Fake or AI reviews (FTC, UCPD #23b/c, DMCC, IS 19000:2022)|None — **biggest gap**|
|19|Social currency|Berger & Milkman 2012, 6,956 NYT articles ([Wharton](https://faculty.wharton.upenn.edu/wp-content/uploads/2011/11/Virality.pdf))|Shareable result cards (Map Story watermark-free share, TL share in PR 147), referral clearly disclosed|Undisclosed paid endorsements|Part (PR 147)|
|20|Identity-based habits|Bryan et al. 2011: 89.9% vs 79.0% ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3150938)); a large replication found ≈0 ([LSE](https://researchonline.lse.ac.uk/id/eprint/85000))|"Become a TET-qualified teacher" copy, treated as low-confidence|none|None|

Other conversion data read today: checkout abandonment averages 70.22% over 50 studies; top reasons extra costs 40%, not trusting the site with a card 19%, forced account 18%, total not visible 12% ([Baymard](https://baymard.com/blog/cart-abandonment-rate)). Lenient money-back terms raise purchases (and returns) across 22 studies ([AMA](https://www.ama.org/2017/09/20/lenient-return-policies-can-increase-sales/)). Choice overload: meta-analysis of 50 experiments found a mean effect of about zero ([RePEc](https://ideas.repec.org/a/oup/jconrs/v37y2010i3p409-425.html)).

## Done in this PR (small, safe, no price or policy change)
1. Kits: bundle shows today's real single-kit total ("6 kits that cost ₹1,194 one by one") — an honest anchor, not a discount claim, so the EU 30-day rule does not apply. Computed from `shop.json`, so it moves with prices.
2. Kits: the existing works-or-refund promise (same words as `/refunds` and the footer) now sits next to every buy button (Baymard trust reason; AMA review).
3. Launch-20 warnings closed: Cookies link on the home page, Map Story order page and Tab Lifeboat thanks page; Privacy/Terms/Refunds links on the Tab Lifeboat thanks page; "full price" line on BotBhai add-ons (via `addon_pages.py`).

## Ranked next moves per product (for Akhil's pick)
Ranking = expected sales effect from the data above first, then legal safety, then effort.

**Whole company / site**
1. Collect real reviews after delivery (one email or Telegram ask, stored with the order id, shown only with buyer consent). Social proof is the largest gap and the best-evidenced lever (Spiegel; FTC/UCPD set the rules). M.
2. Home page speaks to the world, not India only: the title says "AI helpers for Indian small businesses" while Tab Lifeboat, AI Chat Vault, Map Story and Photo Studio sell worldwide (Akhil, 22 Dec: "for whole world"). M.
3. PayPal for buyers abroad is still off on Map Story and kits (keys not set). S once keys exist.
4. Search Console verification and the 22 directory listings (inventory gaps 4–5). S/M.

**Exam kits + notes**
1. Switch on automatic kit delivery (built in `deliver.mjs`, waits on env links). S.
2. Fresh-start plan: "start on Monday / the 1st" option in the planner. S.
3. Endowed progress: the tracker starts with the set-up steps already ticked. S.
4. Earned completion badge per subject (status, identity). M.

**BotBhai**
1. Real case result after the first pilot (with the owner's written OK). M.
2. A true capacity line only if Akhil sets a monthly set-up cap. S.

**Tab Lifeboat / AI Chat Vault**
1. Show the real Chrome Web Store rating and user count once it exists (never typed by hand). S.
2. Payments: Akhil chose Razorpay in India and PayPal abroad (18 Dec), Dodo parked. But the whole Pro checkout on main is still Dodo (`_tlb/core.mjs`, `tlb-buy`, webhook, key fetch, thanks page), so only rewording the thanks page would be false. Rebuild the Pro checkout on Razorpay + PayPal (same TLB1 key signing), after PR 147 merges because it changes `core.mjs` and `tlb-buy.mjs`. M.
3. Lifetime vs monthly: show 12 months of the monthly plan beside the lifetime price, both read from the live checkout prices (not typed by hand), as an honest anchor. S.

**Map Story / Chart Story**
1. "Costs less than one made-for-you video" next to the ₹299 skill (true: ₹299 < ₹499). S, after PR 165 merges (same files).
2. Cookies link on `/map-story/` and `/map-story/download/` (left out here to avoid clashing with PR 165). S.

**Micro-apps (Photo Studio, Bhasha Kids, Jyotish, QR, PinVeil)**
1. Jyotish and PinVeil phone page: add Privacy/Terms/Cookies links (PinVeil is in PR 155). S.
2. Photo Studio: already shows a free watermarked preview (reciprocity + IKEA). Keep.

## Never do (whatever a reel says)
Countdown timers that reset, "only 2 left" without a real stock count, crossed-out "was" prices without 30 days of real history, seeded or AI-written reviews, guilt-trip buttons ("No, I like failing exams"), pre-ticked add-ons, cancel flows longer than sign-up.
