# Go-to-market sheets: b4 Tab Lifeboat, b5 Telugu Deals, b6 AI FinOps + guardrails consulting

Researched 10 Dec 2026. Builds on the repo files listed in the brief; it does not redo them.

How the data was collected:
- **Live today** means the page was fetched today with no cache: Firecrawl `maxAge: 0`, Telegram's public profile through Firecrawl's t-me provider, or Reddit through Firecrawl's scrapecreators provider.
- **Stored copy** means WebFetch served a cached copy. Its retrieval date is shown where the tool reported one.
- Marks: **1 source** means a single source; **unverified** means I could not confirm it.
- Reddit, `hn.algolia.com`, `assets.kpmg.com` and `chromewebstore.google.com` are blocked for direct fetches in this session. Reddit and Chrome Web Store numbers therefore come through the Firecrawl providers named above.
- Search volume was not measured (no free tool was run). Nothing here is a search-volume claim.

**Prices: only what Akhil approved, per the repo**

| World | Approved | Where it is recorded | Not approved / open |
|---|---|---|---|
| b4 | Core free; Pro (sync / cloud backup) **$2.99/month or $24 lifetime**, approved 11 Nov 2026 | `00-hq/ROADMAP.md` A213; `00-hq/research/competitors-2026-11-11.md` Addendum 2 | $19/year, and the INR prices ₹149 / ₹999 / ₹1,499, are proposals in `pro-plan-2026-11-27.md`. No approval was found. |
| b5 | Nothing to price: readers pay ₹0. Linked b3 kits: ₹199 single, ₹499 bundle, approved 11 Nov 2026 | ROADMAP A212 | Amazon category mix waits on real rates from Akhil's dashboard |
| b6 | **₹4,999 AI cost + DPDP audit**, or 20% of the first 3 months' proven savings (11 Nov, A215). Guardrails Setup ₹39,999 / $1,800 and ISO 42001 Readiness ₹74,999 / $2,500 (6 Nov, C61). Retainer ₹7,999/month (`offer-pack.md`). **3 free pilots first** (C61) | ROADMAP A215, C61; `06-finops/docs/offer-pack.md` | Monthly SaaS tiers conflict: `06-finops/PLAN.md` says ₹1,999 / ₹4,999 / ₹7,999, and `00-hq/PLAN.md` says ₹1,999 / ₹3,999 / ₹7,999. No approval record was found, so neither is used below. |

---

## b4 Tab Lifeboat (Chrome extension, worldwide, English)

| Row | Finding |
|---|---|
| 1. Who buys | Desktop Chrome users who keep many tabs and have lost them to a crash, an update or an accidental "send all tabs" click. The paying slice is people who want automatic, off-computer backups and longer history (the features rivals charge for, per `willingness-to-pay-2026-11-27.md`). Saving and restoring stay free. |
| 2. How many | **OneTab "2M users", 3.8 stars (14.6K ratings)**; **Session Buddy "1M users", 3.3 stars**; **Tab Session Manager "100K users", 3.5 stars (457 ratings)**. All three are Chrome Web Store own pages, live today, and match the counts the repo recorded on 27 Nov (2nd check). Chrome's desktop share is **67.65% worldwide (Nov 2026)** and **80.99% in Romania** (StatCounter, 1 source each). **Tab Lifeboat's own public listing shows "4users" and "No ratings" (live today).** That conflicts with the "~300+ installs" in `HANDOFF-tab-lifeboat-2026-12-04.md`, which comes from Akhil's dashboard screenshot. The store's public number counts active users and the dashboard may count installs, but this is **unverified**: Akhil should compare the two in the Developer Dashboard. "Most users in Romania" is the founder's statement: **unverified**. |
| 3. Where they are | Chrome Web Store search and the "Related" rail. Tab Lifeboat's listing already shows next to Toby, SnapTabs and TabGroup Vault (live today). Reddit: r/productivity **4,277,881**, r/Romania **1,149,781**, r/chrome **209,281**, r/chrome_extensions **55,707** (mostly developers; it has a "Self Promotion" flair). All Reddit counts are from Firecrawl scrapecreators, today, 1 source each. AlternativeTo: OneTab's page shows **92 likes and 73 alternatives** (stored copy, retrieval date unknown, 1 source). Hacker News: two Show HN tab-manager posts scored **5 points** and **1 point** (hn.svelte.dev mirror of HN items, 1 source each; small sample). Product Hunt was **not checked**. |
| 4. First channel and why | **The Chrome Web Store listing itself: getting the first ratings, plus listing SEO.** All three leaders reached 100K–2M users there and are rated only 3.3–3.8. Tab Lifeboat shows "No ratings", and a zero-rating listing is the bottleneck before any traffic is worth sending. The HN data (5 and 1 points) suggests Show HN is a weak channel for this category. Second channel: Romanian Reddit/forums, **only if** the Romania claim is confirmed in the dashboard's country report. |
| 5. Offer + approved price | Free forever: save, restore, import, backup file, last 3 snapshots (as the live listing says). Pro, when payments exist (C54/A53): **$2.99/month or $24 lifetime** (approved 11 Nov). The listing already promises that "the price will be shown before it opens". |
| 6. First 10 customers | See the plan below. |
| 7. Top 3 competitors (today) | **OneTab**: free, no paid plan on its listing ([CWS](https://chromewebstore.google.com/detail/onetab/chphlpgkkbolifaimnlloiipkdnihall)). **Session Buddy**: free; its listing says a future cloud storage option "will be the only premium-level feature" ([CWS](https://chromewebstore.google.com/detail/session-buddy-tab-bookmar/edacconmaakjimmfgnblocblbcdcpbko); stored copy 26 Oct, user count re-checked live today). **Toby**: free up to 60 saved tabs; Productivity **$6/member/month or $54/year**; Team $10/month or $96/year ([gettoby.com/pricing](https://gettoby.com/pricing), retrieved 10 Dec). |
| 8. Main risk | A distribution gap, not a product gap: 4 public users and 0 ratings against free incumbents with 1–2M users. **Store-policy risk:** the live listing text says "no analytics", but the privacy section discloses PII, web history and user activity. The handoff says 0.5.0 added opt-in PostHog. The listing text, privacy form and code must match before the next upload. |

**First 10 Pro buyers (1 hour a day, legal, no spam)**
At the ~1% conversion `pro-plan` assumes (unverified as typical), 10 buyers needs about 1,000 active users. The first 4 weeks therefore go on active users and ratings.

1. **Day 1 (20 min).** Akhil opens Developer Dashboard → Stats. He notes weekly users, installs and the country split, and confirms or drops the Romania claim. Every later step depends on this.
2. **Day 1 (40 min).** Align the listing text with the shipped build: "no analytics" vs opt-in PostHog. Upload 0.7.0 (C103 already has his "go").
3. **Week 1.** Add a one-time, dismissible "Did Tab Lifeboat save your tabs? Rate it" prompt. It shows only after a successful restore and never repeats, so it stays honest and is not a nag.
4. **Week 1.** Rewrite the listing's first 132 characters around the top pain from the teardown: data loss after updates. Name OneTab and Session Buddy import (factual, not disparaging).
5. **Week 2.** Publish the same build on Edge Add-ons, which is free. OneTab shows "500,000+" Edge users (repo, 4 Dec; not re-checked today).
6. **Weeks 2–4, 15 min a day.** Answer existing r/productivity and r/chrome threads about lost tabs with a real fix. Mention Tab Lifeboat only where the subreddit's rules allow, and disclose that it is our product. Never post the same text twice.
7. **If the dashboard confirms Romania:** keep the Romanian UI and privacy policy (already built). Post one disclosed, helpful post on r/Romania only if its rules allow self-promotion; check its rules first.
8. **Week 3.** Ask the first 5 people who leave feedback on the in-extension page (built in 0.5.0) whether they'd test Pro free for 14 days (built). Collect "would pay" answers.
9. **When payments are live (C54 + A53).** Turn the "Choose" buttons into checkout at $2.99/month or $24 lifetime. Email nobody who didn't opt in.
10. **Kill check** (from `BUSINESS.md`): fewer than 3 paying users 60 days after Pro launches with promotion running means the extension is dropped.

---

## b5 Telugu Deals (Telegram affiliate channel, not live)

| Row | Finding |
|---|---|
| 1. Who buys | Telugu-speaking online shoppers (AP, Telangana and the diaspora) who want fewer, checked deals explained in Telugu. The merchant pays a commission through EarnKaro or Cuelinks. The reader pays ₹0. |
| 2. How many | Telugu speakers: **"8.1 crore"** (Census 2011, per [Deccan Chronicle](https://www.deccanchronicle.com/amp/nation/current-affairs/300618/telugu-language-slips-to-no-4-slot-census.html), stored copy 4 Dec) and **"L1: 83 million (2011 census)"** ([Wikipedia](https://en.wikipedia.org/wiki/Telugu_language), citing the Census Statement 1; stored copy 7 Dec). The two sources differ by 2 million. Telugu internet users: the KPMG–Google 2017 report lists 91 million Telugu speakers (2016). It also gives a 2021 projection label of "31 mn, 6%", but the tool matched that label to Telugu by chart position, so it is **unverified**, and it is a 2017 projection, not a count. **Proven Telugu deal audience:** Telugu Tech TV Deals has **146,542 subscribers**, the exact count from t.me today, with its latest post today (1 source, but exact and live). |
| 3. Where they are | Telegram deal channels (all counts exact, from t.me, today): **TrickXpert 833,227**, **Deals Velocity 478,651**, **Telugu Tech TV Deals 146,542**, **DesiDime 104,667** (DesiDime's own page says "more than 80K", an older claim), **GrabOn India Official 26,777**, **LootAlerts 20,793**. "Srinu tech deals", listed on GrabOn's page, does not exist on Telegram today (404). Reddit (Firecrawl, today): r/hyderabad **634,502**, r/telugu **46,734**. |
| 4. First channel and why | **Telegram.** It is where the only sizeable Telugu deal audience found (146,542) already lives, and the six biggest Indian deal channels found are all on Telegram (20K–833K each). EarnKaro has no qualifying-sales clock (`05-deals/PLAN.md`). Seed it from Akhil's own Telugu WhatsApp groups (people he knows, one personal note each), not from Reddit: r/telugu is mostly culture posts. |
| 5. Offer + approved price | Free channel with 3–5 checked deals a day in Telugu. Every deal line starts "#ad · affiliate link / అనుబంధ లింక్". Income is commission only. Linked upsell: b3 kits at ₹199 / ₹499 (approved 11 Nov). No MF, loan, BNPL or insurance links (`PLAN.md` §3b). |
| 6. First 10 customers | See the plan below. A "customer" is one tracked affiliate purchase. |
| 7. Top 3 competitors (today) | All free to readers. **Telugu Tech TV Deals**, 146,542 subscribers, Telugu, posts constantly ([t.me/telugutechtvdeals](https://t.me/telugutechtvdeals)). **TrickXpert**, 833,227, Hindi/English ([t.me/TrickXpert](https://t.me/TrickXpert)). **DesiDime**, 104,667 on Telegram plus a deal site with an AI bot that replies in Telugu (repo note, 11 Nov) ([t.me/desidime](https://t.me/desidime)). |
| 8. Main risk | A direct, large Telugu incumbent exists. Telugu Tech TV Deals has 146,542 subscribers and over 126,000 posts (its latest post id is 126,613), so "first Telugu deals channel" is no longer true and the `PLAN.md` line "no Telugu-first channel found" is out of date. Our differentiation has to be verified quality: price history, true EMI cost, and #ad upfront in the post as ASCI requires. Volume will not win. Secondary risk: ASCI compliance in our own posts (see the rule below). |

ASCI rule, checked today ([ASCI Influencer Guidelines PDF, Apr 2025](https://www.ascionline.in/social/wp-content/uploads/2025/04/ASCI-Influencer-Guidelines.pdf), stored copy 10 Dec):
- Allowed labels include "Ad" and "Affiliate".
- The disclosure must be "upfront and prominent" and "hard to miss". A label shown only in the bio or profile is likely to be missed.
- The label goes "in English OR in the language as" the ad.

The incumbents above put their affiliate disclosure in the channel bio as a short link. Do not copy that; keep the label in the first line of each post.

**First 10 tracked purchases (1 hour a day; no cold messages, no scraping, #ad on every post)**
1. **Day 1 (30 min).** Akhil signs up for EarnKaro (₹10 minimum payout per `PLAN.md`). He creates the channel and pins a Telugu intro: what we post, the #ad rule, no MF or loan links.
2. **Day 1 (30 min).** Pick a niche the incumbents under-serve, and check it by reading Telugu Tech TV Deals' last 50 posts in his own Telegram app (no scraping). The working assumption is "deals checked against price history + card-offer maths". Write down which categories they skip.
3. **Days 2–30, 25 min a day.** Post 3 deals. Akhil picks each one in his own browser, the agent converts the link through EarnKaro and writes Telugu copy with "#ad · అనుబంధ లింక్" in line 1 and the price with its time.
4. **Days 2–7, 5 min a day.** Send one personal note with the channel link to each Telugu WhatsApp group he already belongs to (family, college, work). One message per group, ever.
5. **Days 2–30, 10 min a day.** In r/hyderabad (634,502) and r/telugu (46,734), answer real "is this a good price?" or EMI questions with the calculator. Mention the channel only where the subreddit's rules allow it, disclosing that it is ours. Read each subreddit's rules first; they were not checked in this pass (**unverified**).
6. **Week 2.** Add a "Share on WhatsApp" button to every deal (forwarding by readers, not by us).
7. **Week 2.** Ask 2–3 small Telugu channels in other niches (jobs, exam prep) for a shout-out swap. Contact them only through each channel's listed contact bot or address, one message.
8. **Week 3.** Sign up for Cuelinks for Flipkart. Ask Cuelinks in writing whether Telegram is allowed (`PLAN.md`).
9. **Week 4.** Check the EarnKaro dashboard: about 10 tracked purchases is the target. If clicks are under 100 a week, change the niche rather than add volume.
10. **At ~300 members only:** apply for Amazon Associates. Its 3 sales in 180 days clock (`PLAN.md`) starts at sign-up.

---

## b6 AI FinOps + AI guardrails consulting (Ledger Peaks is the tool inside)

| Row | Finding |
|---|---|
| 1. Who buys | Founder or CTO of an Indian seed to Series B AI/SaaS startup that spends ₹50k+ a month on LLM APIs (ICP in `PLAN.md`), sells to enterprise or EU buyers, and must meet DPDP's substantive duties from May 2027. The founder is **not certified**. Never say "certified" (`a150` §4). |
| 2. How many | GenAI startups: **"890 GenAI startups in the first half of 2025 compared to 240"** a year earlier. The figure is from the Economic Survey, reported by [YourStory](https://yourstory.com/2026/01/india-3x-increase-number-genai-startups-2025-economic-survey) and [Business Today](https://www.businesstoday.in/union-budget/news/story/economic-survey-startup-snapshot-genai-explodes-but-india-still-lacks-data-curation-startups-513571-2026-01-29): 2 sources, same origin. AI startups overall: **"more than 1,200 Indian AI startups"**, about 75% at the application layer (SenseAI, *State of AI Report 2026*, via [Free Press Journal](https://www.freepressjournal.in/business/senseai-report-2026-highlights-1200-indian-ai-startups-75-focus-on-application-layer-amid-rising-adoption-2); 1 source). The Tracxn article found today counts only operator-founded startups (51 AI firms among 189), so it is **not used** for market size. **DPDP dates:** Rules notified **14 Nov 2025**, with an "eighteen-month period for phased compliance" ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2190655)). Phase 2, consent managers, is Nov 2026; Phase 3, the remaining substantive duties and most Board powers, is **May 2027** ([Chambers](https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect), [Taxmann](https://www.taxmann.com/post/blog/analysis-indias-dpdp-act-and-rules/)). The exact day "13 May 2027", citing G.S.R. 843(E), comes from [ecorpit.com](https://ecorpit.com/dpdp-compliance-cost-indian-startups-2027-deadline/) only (1 source). Penalties are up to **₹250 crore** for security safeguards and ₹200 crore for breach notification (PIB). |
| 3. Where they are | r/StartUpIndia **464,999**; r/indianstartups **142,878** (Firecrawl scrapecreators, today). On 10 Dec r/indianstartups had a top post asking "How did you acquire your first 50–100 users in India…", so founders gather there. Hyderabad, in person: Hyderabad Artificial Intelligence Meetup **2,125 members** and LangChain Hyderabad Community **832 members** (meetup.com, stored copies 10 Dec). Indian MLOps & LLMOps Group **144** (stored copy 24 Nov). LinkedIn: sizes not measurable without login (**unverified**). SaaSBoomi: no public member count found. |
| 4. First channel and why | **Reddit and LinkedIn replies where founders already say they have an AI-cost problem, plus in-person Hyderabad AI meetups.** In the repo's 6 Nov scan, the strongest public signal came from r/indianstartups: one founder spending ₹44K a day on Opus, with 234 comments (`pilot-leads.md`). The founder already replied there on 7 Nov. Meetups are local, free and legal (no cold calls). The 2,125-member group is the largest found in Hyderabad. |
| 5. Offer + approved price | **3 free pilots first** (C61). Then the **₹4,999 AI cost + DPDP readiness audit**, or 20% of the first 3 months' proven savings. Upsell: Guardrails Setup ₹39,999 / $1,800; ISO 42001 readiness gap assessment ₹74,999 / $2,500 (only after the PECB course, and never "certified"); retainer ₹7,999/month. Anchor: TCSA quotes DPDP consulting for startups at "₹1.5–2 Lakhs" (own page, today). |
| 6. First 10 customers | See the plan below. 3 are free pilots and 7 are paid audits. |
| 7. Top 3 competitors (today) | **Langfuse Cloud**: Hobby free; Core **$29/month**; Pro **$199/month**; Enterprise $2,499/month ([langfuse.com/pricing](https://langfuse.com/pricing), retrieved 10 Dec). **Helicone**: Hobby free; Pro **$79/month**; Team **$799/month** ([helicone.ai/pricing](https://www.helicone.ai/pricing)). **TCSA (DPDP consulting, India)**: startup under 50 staff **"₹1.5–2 Lakhs"**, 8–10 weeks ([tcsa.in](https://www.tcsa.in/services/consulting/dpdp-compliance-india); also quoted by ecorpit.com, 2nd source). |
| 8. Main risk | **Trust and credibility:** a solo, uncertified founder with no case study is asking startups for their usage data. Mitigations already planned: metadata only, open-source code, a public sample, 3 named free pilots. Second risk: buyers below ~$2k a month of AI spend get little value from an audit (`a150` §6), so qualify leads on spend first. Third: once rivals offer free tracing, the paid value has to be the doing plus the DPDP paperwork. |

**First 10 clients (1 hour a day; no cold calls or SMS under TRAI, no scraping of LinkedIn, Instagram, Google Maps or Justdial)**
1. **Week 1 (agent work, 0 CEO minutes).** Make sure the public sample X-ray PDF and the one-page trust note ("we never see prompts") are live and match what is built. The offer page must never use the word "certified".
2. **Week 1, 15 min.** Check the A1 thread in `pilot-leads.md` for a reply. Answer anyone who replied, in public, once.
3. **Daily, 20 min.** Search r/indianstartups (142,878) and r/StartUpIndia (464,999) by hand for new posts about AI or LLM bills. Reply with a concrete fix in the thread itself. Mention the free pilot only when the person asks or the subreddit's rules allow it. No DMs unless they ask.
4. **3 times a week, 15 min.** Post on LinkedIn with real numbers only: the "₹ per 1M tokens" table (F-08) and a "DPDP May 2027 for AI teams" countdown. Cite PIB for the penalties and Chambers/Taxmann for the phases. Agents draft; Akhil approves and posts.
5. **Every week with an event.** Attend the Hyderabad AI Meetup (2,125) or LangChain Hyderabad (832) in person. Offer the free X-ray only to founders who describe an AI bill. Collect cards or opt-ins; no follow-up without permission.
6. **Week 2.** Offer an attendees' "DPDP + AI cost" 20-minute talk to one of those meetup organisers, through the meetup's own contact form. One message.
7. **Pilots 1–3.** Free X-ray, then the 45-minute call. In exchange: a written case study and a testimonial, with permission (`a150` §5).
8. **From customer 4.** Paid ₹4,999 audit, or the 20% savings share for clients who prefer it. Before invoicing: the lawyer-reviewed DPA and terms (`PLAN.md`, ₹3–5k spend) and the Razorpay setup.
9. **Partners (week 4).** Write to 3 Hyderabad CA or virtual-CFO firms through their own website contact forms about the GST reverse-charge angle on foreign API bills. They own the client relationship.
10. **Qualify every lead** on AI spend of ₹50k+ a month and an enterprise or EU buyer before spending time on it. Take only 1 paid project at a time (`a150` §3).

---

## Sources (fetched today unless marked)
- Chrome Web Store, live via Firecrawl: [OneTab](https://chromewebstore.google.com/detail/onetab/chphlpgkkbolifaimnlloiipkdnihall), [Session Buddy](https://chromewebstore.google.com/detail/session-buddy-tab-bookmar/edacconmaakjimmfgnblocblbcdcpbko), [Tab Session Manager](https://chromewebstore.google.com/detail/tab-session-manager/iaiomicjabeggjcfkbimgmglanimpnae), [Tab Lifeboat](https://chromewebstore.google.com/detail/tab-lifeboat/kkdmhgljkdoclnifiegbiaklgjmnbfcc)
- [Toby pricing](https://gettoby.com/pricing); [StatCounter desktop browsers worldwide](https://gs.statcounter.com/browser-market-share/desktop/worldwide) and [Romania](https://gs.statcounter.com/browser-market-share/desktop/romania); [AlternativeTo OneTab](https://alternativeto.net/software/onetab/about/) (retrieval date unknown); HN items [44085681](https://hn.svelte.dev/item/44085681) and [43606725](https://hn.svelte.dev/item/43606725)
- Reddit counts: Firecrawl scrapecreators `reddit/subreddit-posts`, field `subreddit_subscribers`, 10 Dec 2026, for r/productivity, r/Romania, r/chrome, r/chrome_extensions, r/telugu, r/hyderabad, r/indianstartups and r/StartUpIndia
- Telegram counts: Firecrawl t-me `posts/channel`, 10 Dec 2026, for telugutechtvdeals, TrickXpert, dealsvelocity, desidime, GrabOnIndiaOfficial and lootalerts. Channel lists: [GrabOn](https://www.grabon.in/indulge/earn-money/loot-deals-telegram-channel/) and [DesiDime](https://www.desidime.com/join-telegram)
- Telugu: [Deccan Chronicle](https://www.deccanchronicle.com/amp/nation/current-affairs/300618/telugu-language-slips-to-no-4-slot-census.html); [Wikipedia, Telugu language](https://en.wikipedia.org/wiki/Telugu_language); [KPMG–Google 2017](https://assets.kpmg.com/content/dam/kpmg/in/pdf/2017/04/Indian-languages-Defining-Indias-Internet.pdf) (stored copy); [ASCI Influencer Guidelines](https://www.ascionline.in/social/wp-content/uploads/2025/04/ASCI-Influencer-Guidelines.pdf)
- b6: [PIB DPDP backgrounder](https://pib.gov.in/PressReleasePage.aspx?PRID=2190655); [Chambers](https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect); [Taxmann](https://www.taxmann.com/post/blog/analysis-indias-dpdp-act-and-rules/); [ecorpit](https://ecorpit.com/dpdp-compliance-cost-indian-startups-2027-deadline/); [YourStory](https://yourstory.com/2026/01/india-3x-increase-number-genai-startups-2025-economic-survey); [Business Today](https://www.businesstoday.in/union-budget/news/story/economic-survey-startup-snapshot-genai-explodes-but-india-still-lacks-data-curation-startups-513571-2026-01-29); [Free Press Journal / SenseAI](https://www.freepressjournal.in/business/senseai-report-2026-highlights-1200-indian-ai-startups-75-focus-on-application-layer-amid-rising-adoption-2); [Langfuse](https://langfuse.com/pricing); [Helicone](https://www.helicone.ai/pricing); [TCSA](https://www.tcsa.in/services/consulting/dpdp-compliance-india); meetup.com pages for [Hyderabad AI](https://www.meetup.com/hyderabad-artificial-intelligence-meetup-group), [LangChain Hyderabad](https://www.meetup.com/langchain-hyderabad-community) and [IMLG](https://www.meetup.com/indian-mlops-and-llmops-group-imlg/)

## Unverified or open
- Tab Lifeboat: the public "4users" vs the dashboard's "300+ installs", and the Romania majority. Both need Akhil's Developer Dashboard (login).
- Product Hunt for tab managers, and the subreddit self-promotion rules (r/productivity, r/Romania, r/hyderabad, r/telugu): not checked.
- Telugu internet-user count: no reliable current figure. The KPMG 2021 "31 mn" is a projection with an uncertain label.
- The exact DPDP Phase-3 day (13 May 2027) has 1 source; "May 2027" has 2.
- LinkedIn audience sizes and SaaSBoomi membership: not measurable without login, or not published.
- b6 monthly SaaS tiers: the two repo files disagree, and no approval was found.
