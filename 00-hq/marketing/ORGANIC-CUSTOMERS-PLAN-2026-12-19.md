# Organic customers plan, 19 Dec 2026

Akhil, 19 Dec 2026: "What is the plan to promote product and get real organic clients". Rules kept: he never posts or
promotes; the marketing and sales agents do it on Kalpa's own accounts; every public post still waits for his one Post
(or "Approve all") tap. Only live, checked products are promoted. No spam, no bulk unsolicited messages, no fake or paid
reviews, no claims we can't prove, never his street address. Builds on `REACH-PLAN-2026-12-17.md` (not repeated here).

**Short answer:** today almost nobody can find Kalpa. The site gets about 10 real browser visits a day, Google has not
crawled it in the last 24 hours, and the two Telegram channels have 2 and 3 members. So the first job is not more posts:
it is being findable where buyers already search (Google, the Chrome Web Store, Telegram search, YouTube), then posting
checked, useful material there every day. Three products can be promoted now: free exam notes (leading to the ₹199 kits
once kit email works), Tab Lifeboat (free core) and the Telugu deals channel. The rest wait for their gate.

## 1. Where we stand (measured 19 Dec 2026, about 15:30 IST)

| What | Number | How it was read |
|---|---|---|
| Sales, last 30 days | 0 (all streams) | `00-hq/status/money.json` (CEO job, 19 Dec) |
| Real browser requests to the site, last 24 h | 45 (about 10 home page views) | Netlify observability, user-agent category "browser" |
| Requests from our own tools (smoke tests, link checks) | 758 of 972 | same, category "tooling" |
| Search engine crawlers, last 24 h | GPTBot only (40); no Googlebot, no Bingbot | same, category "crawler" |
| Visits arriving from another website | 0 (only our own pages as referrers) | same, top referrers |
| Kalpa Labs Telegram (t.me/kalpalabs) | 2 members, 3 posts | t.me/s/kalpalabs, read 19 Dec |
| Kalpa Deals Telugu (t.me/Telugudeals2027) | 3 members, 12 posts, 1–3 views each | t.me/s/Telugudeals2027, read 19 Dec |
| Study posts 16–19 Dec | 6 made, 2 posted, 3 expired waiting for a tap, 1 approved | `autopilot/queue/2026-12-16..19.json` |
| Tab Lifeboat on the Chrome Web Store | public, v2.6.0, 3 users, 0 ratings | store page, read 19 Dec |
| Google Search Console | not set up (C66 still open) | no verification tag in `00-hq/site/index.html`; ROADMAP C66 |
| Free notes pages | live: 373 notes (TGPSC Group 2 & 3, SSC CGL, GATE CS) | kalpalabs.dpdns.org/kits/notes/, read 19 Dec |

Could not read: Search Console (not set up), Telegram bot stats beyond the public pages, Cuelinks/Amazon commission
dashboards (no API key), Chrome Web Store dashboard (needs Akhil's login).

## 2. What the data says (each row checked against the sources named)

| Finding | Number | Sources (agree?) |
|---|---|---|
| New pages rarely reach Google's top 10 fast | 1.74% of 1M random URLs (6.11% of 2M English URLs) reached the top 10 within a year | Ahrefs, May 2025; Semrush 2023 study of 28,000 new domains: only 4.2% held a top-10 keyword for all 13 months. Two studies, same direction |
| So SEO is a slow, compounding channel, not a launch channel | 72.9% of top-10 pages are over 3 years old | Ahrefs, May 2025 (1 source) |
| Google penalises pages made at scale without value | "Scaled content abuse": many pages made to rank, with little value, however they are made | developers.google.com spam policies (official) + Google March 2024 update post. Our notes pages are fact-checked three ways, so they qualify as real content; mass AI pages would not |
| Chrome Web Store ranking uses ratings and usage | "a heuristic that takes into account ratings from users as well as usage statistics" + listing metadata | developer.chrome.com/docs/webstore/discovery (official); lilting.ch 18-extension test (title keywords had "the biggest effect"); dev.to/quangpl (ratings drive ranking). 3 agree |
| Most extensions stay tiny | 86–87% have under 1,000 users | TechSpot / Extension Monitor 2019 (87% of 188,620); dev.to/quangpl 2026 (86.3%). 2 agree |
| Paid or incentivised reviews are banned | "inflating product ratings, reviews, or install counts by illegitimate means" | Chrome Web Store spam policy (official). We never buy reviews or installs |
| Edge store is free to join | "There is no registration fee" | learn.microsoft.com (official) |
| Public Telegram channels are found by name in Telegram's own search | "Anyone can find them in Telegram search and join" | telegram.org channels FAQ (official) |
| India is Telegram's biggest country | No. 1 by downloads: 104.04M (2025) / 83.8M | DemandSage (BankMyCell data), GrabOn (World Population Review). 2 agree on rank; numbers differ, so we quote only the rank |
| A Telegram post reaches about 1 in 6 members | median 17.5% views per member | ppc.world study of 88,888 channels (in `05-deals/research/growth-and-bonus-2026-12-13.md`) |
| New YouTube channels get more early views from Shorts | median 1,362 views on a first Short vs 180 on a first long video; 86.5% of new Shorts channels had at least one of their first 10 pass 1,000 views | vidIQ study of 448,413 channels created H1 2025, published Jul 2026 (1 source, large) |
| Education channels that mix Shorts with long videos have more subscribers | median 113,000 vs 82,200 (100K–1M tier); best mix 25–40% Shorts | AIR Media-Tech, 18,000 channels, May 2026 (correlation, not cause) |
| Bing can copy verification and sitemaps from Search Console | import, no second verification | blogs.bing.com (official) + searchengineland.com + seroundtable.com. 3 agree |
| TG TET January 2027 is close | exam 3–15 Jan 2027, hall tickets from 28 Dec | careers360 (updated 17 Nov 2026) + `03-kits/research/near-exams-2026-12-04.md` (official notice Rc.No.555). 2 agree |
| Free-subdomain sites may be trusted less by buyers | no number; "users may trust an unfamiliar suffix less" for payment pages | lamjinlab.com DigitalPlat review; SEJ describes dpdns.org as for hobby and dev sites. No data that Google ranks it lower. Akhil chose to keep the domain (18 Dec) |

Honest read: in the next 4 weeks Google will bring little, whatever we do; the store listing, Telegram search and Shorts
can bring the first people sooner. Search work still starts now because it compounds and is free.

## 3. What may be promoted now (the readiness gate)

| Product | Promote now? | Why |
|---|---|---|
| Free exam notes + free study tracker (b3) | Yes | live, fact-checked; leads to the ₹199 kits |
| Exam kits ₹199 (b3) | Mention only as "coming soon" | checkout closed until the kit email works |
| Tab Lifeboat free core (b4) | Yes | public on the store; Pro payments not wired, so promote the free version |
| Telugu deals channel (b5) | Yes | live and the only stream earning |
| BotBhai (b1) | No (inbound page only) | readiness O1 needs WhatsApp keys; walk-ins are Akhil's own selling, which he declined |
| Photo Studio, PinVeil, Map Story, agent templates | No | not live or checkout closed; prepare their packs now so they go out the day the gate passes |

## 4. Plan per product

Owners are agents in `swarm/crew.json` and the world agents in `agents.yml`; all run on GitHub Actions and the Oracle
timer with free models (OpenRouter free, Groq, Google free tier), never on Claude. "Akhil" in a row means one tap or one
laptop step, never posting or promoting.

### b3 Exam notes and kits (Telugu + English aspirants)

| Channel | What | Owner | Weekly target (goal, not a forecast) | Runs on |
|---|---|---|---|---|
| Google + Bing search | One new notes hub per week from kits already fact-checked three ways; next: TG TET (252 notes), TGPSC Group 1 (133), TS DSC SGT (179). Each page: exam name + "notes in Telugu" in the title, one H1, schema, sitemap + IndexNow after deploy | Sutra (SEO page) + b3 kit-factcheck | 1 hub a week; Googlebot seen in Netlify logs by 2 Jan | GitHub (kit-factcheck.yml, indexnow.py) |
| Telegram study posts | 2 posts a day (08:30, 19:30 IST) of 3 checked notes; TG TET notes first until 15 Jan | Autopilot + Bhasha (Telugu) + Vidhi (legal) | 14 posts a week, 0 expired (needs the daily "Approve all") | Oracle timer + promo-autopilot.yml |
| Telegram search | Channel title and description with the words people type ("TGPSC Group 2 Notes Telugu", "TG TET Notes") + pinned welcome post | Autopilot (bot can edit after Akhil's yes) | done once | Telegram Bot API |
| YouTube Shorts | 3 Shorts a week from checked notes (one fact, Telugu voice, link to the free notes page); 25–40% Shorts if long videos start | Natya (reel script) + social-videos.yml + social-voiceover.yml | 3 a week | GitHub (manim clips, free TTS) |
| Exam-date moments | Posts timed to hall tickets (28 Dec) and exam days (3–15 Jan), from exam-alerts | Nadi (trend radar) + Stambha | follows the calendar | exam-alerts.yml |
| Big study channels | One polite request to the admins of the 2 TGPSC channels already found (21,376 and 14,107 members on 11 Dec, `gtm/README.md`) to share the free notes page; no paid promotion | Doot drafts, Akhil taps Send or Skip | 1 draft a week at most | Doot (outreach route) |

Path to money: notes page → free tracker or Telegram → ₹199 kit once the kit email works (Akhil's laptop step, already
on his list).

### b4 Tab Lifeboat (heavy-tab Chrome users worldwide)

| Channel | What | Owner | Weekly target | Runs on |
|---|---|---|---|---|
| Store listing | Title starts with what people search (for example "Tab Lifeboat: save, restore and back up Chrome tabs"; no rival names in the title), 132-character summary with the problem first, 5 annotated screenshots (tab-lifeboat-shots.yml), facts only (no account, offline, no tab cap) | b4 world agent + Kavi + Vidhi | listing update shipped with the next store version | GitHub |
| In-extension rating ask | After the 3rd successful restore, one dismissible "Rate it" link; never a reward, never repeated after "no" | b4 coder agent | built, tested, in the next version | GitHub (tests in `04-extensions/src`) |
| Edge Add-ons and Firefox Add-ons | Same build (Firefox build exists); both stores are free | b4 agent packs; Akhil opens the two developer accounts once | live on 1 extra store by 31 Jan | GitHub |
| Comparison page on our site | "Save and restore Chrome tabs" page with an honest feature table vs OneTab / Session Buddy (store facts only, dated) | Sutra + Vidhi | 1 page | GitHub, deploy batch |
| Shorts | 15-second "lost 40 tabs? one click back" screen recordings | Natya | 1 a week | GitHub |

Weekly scoreboard: store users and ratings (store page, read daily). Goal: first 5 ratings by 31 Jan. Store data says
86–87% of extensions stay under 1,000 users, so 1,000 users is a real milestone, not a given.

### b5 Telugu deals (the earning stream)

| Channel | What | Owner | Weekly target | Runs on |
|---|---|---|---|---|
| Telegram search | Rename to "Telugu Deals · Kalpa", description with "offers", "deals in Telugu" | Autopilot after Akhil's yes | done once | Bot API |
| Deals pages on our site | Each posted deal also on a crawlable page with the #ad line (ASCI), linking to the channel | deals-poster + Sutra | follows the posts | deals-poster.yml |
| Calculators | Link the b5 calculators to the channel (people who compare prices) | b5 agent | done once | calculators.yml |
| Sale moments | Posts on big store sale days once the store announces them, checked prices only | deals-picker + Kaal (timing) | as sales run | GitHub |

Weekly scoreboard: members (Bot API getChatMemberCount), clicks on /go/ links from real browsers (Netlify logs,
excluding our own KalpaDealsLinkCheck bot, which made 53 of 55 clicks on one link on 19 Dec), commission (Akhil's
dashboard, monthly).

### Products waiting for their gate (BotBhai, Photo Studio, PinVeil, Map Story, agent templates)

The swarm prepares each one's campaign pack now (brief, hooks, posts, Telugu/Hindi, legal review) and holds it in the
outbox. The CEO job releases it the day `money-loop.json` marks the product as taking money. BotBhai gets only its
existing inbound page until WhatsApp is live; outreach to shops stays one message at a time with Akhil's tap (TRAI and
WhatsApp opt-in rules).

## 5. Measuring it (so the CEO job can steer)

| Signal | Source | Who reads it |
|---|---|---|
| Google impressions and clicks per page | Search Console (after C66) | CEO job, weekly |
| Real visits per page and where they came from | Netlify request logs with `NETLIFY_AUTH_TOKEN`, browser category only, our own bots removed | CEO job, daily (new) |
| Telegram members and views | Bot API member count + public channel page | Mapak, daily |
| Store users and ratings | store page | tab-lifeboat-store-status.yml, daily |
| Sales | checkout records (`sales_ledger.mjs`) | CEO job, daily (exists) |

Review every Friday: keep what moved members, visits or sales; drop the rest (Prayog and Abhyas already do this for posts).

## 6. Not doing, and why

- Buying reviews, installs, members or "growth services": against Chrome Web Store policy and our rule on fake proof.
- Reddit, Quora, X, WhatsApp channel automation: no allowed free posting route (`autopilot/channels.json`, 13 Dec).
- Mass-made pages (every city, every exam at once): Google's scaled content abuse policy; one checked hub a week instead.
- Product Hunt now: needs Akhil's own maker account and active launch-day replies, which is promotion by him; revisit
  only if he wants it.
- Cold messages in bulk to shops or channel admins: one drafted message at a time, his tap each time.

## 7. What needs Akhil (taps and one-time laptop steps only)

1. Google Search Console (C66, laptop, about 10 minutes): send the verification tag; the agents do the rest. Then Bing
   imports it with one click. This is the biggest single unlock: Google has not crawled the site in the last 24 hours.
2. One "Approve all" tap a day on the Telegram card: 3 of 6 study posts expired 16–19 Dec waiting for a tap.
3. Yes or no to renaming the two Telegram channels so people find them in Telegram search.
4. Kit email setup (laptop, already on his list): it reopens ₹199 kit sales.
5. Later, optional: free Edge and Firefox developer accounts for Tab Lifeboat.

## 8. Agent tasks this creates (for the roadmap)

1. TG TET notes hub from `03-kits/exam-kits/memory/tg-tet.json` after the three-way fact check; publish before 28 Dec.
2. Telegram study posts: TG TET first until 15 Jan.
3. Tab Lifeboat listing rewrite + rating ask after the 3rd restore (with tests), in the next store version.
4. CEO job: read Netlify request logs daily (browser visits, referrers, our bots removed) into `money.json`.
5. Shorts pipeline: 3 a week from checked notes, 1 a week for Tab Lifeboat, all through the Post/Skip card.
6. Campaign packs prepared and held for each gated product.

## Sources (read 18–19 Dec 2026)

- Ahrefs, How long does it take to rank: https://ahrefs.com/blog/how-long-does-it-take-to-rank/
- Semrush, How long does it take to rank: https://semrush.com/blog/how-long-does-it-take-to-rank
- Google spam policies: https://developers.google.com/search/docs/essentials/spam-policies
- Google March 2024 update: https://developers.google.com/search/blog/2024/03/core-update-spam-policies
- Chrome Web Store discovery: https://developer.chrome.com/docs/webstore/discovery
- Chrome Web Store spam and abuse policy: https://developer.chrome.com/docs/webstore/program-policies/spam-and-abuse
- 18-extension store test: https://lilting.ch/en/articles/chrome-web-store-seo-18-extensions
- First 1,000 installs (author sells review services; used only for the 86.3% figure): https://dev.to/quangpl/how-id-get-a-chrome-extension-to-1000-installs-in-2026-after-watching-86-fail-4n26
- TechSpot on Extension Monitor: https://www.techspot.com/news/81286-most-google-chrome-extensions-have-fewer-than-1000.html
- Microsoft Edge developer account: https://learn.microsoft.com/en-us/microsoft-edge/extensions/publish/create-dev-account
- Telegram channels FAQ: https://translated.telegram.org/faq_channels?setln=ca
- DemandSage Telegram statistics: https://www.demandsage.com/telegram-statistics/
- GrabOn Telegram statistics: https://www.grabon.in/indulge/tech/telegram-users-statistics/
- vidIQ first 10 videos study: https://vidiq.com/research/youtube-first-10-videos-study/
- AIR Media-Tech Shorts study: https://air.io/en/audience-growth/do-youtube-shorts-help-your-long-form-videos-grow-data-from-18000-channels <!-- trufflehog:ignore (URL slug, not a key) -->
- Bing import from Search Console: https://blogs.bing.com/webmaster/september-2019/Import-sites-from-Search-Console-to-Bing-Webmaster-Tools
- Careers360 TG TET 2027: https://competition.careers360.com/articles/tg-tet-2027
- DigitalPlat domain review: https://www.lamjinlab.com/blog/digitalplat-domain
- SEJ on DigitalPlat: https://www.searchenginejournal.com/free-domain-names/554514/
- Live reads: Netlify observability (site kalpa-labs), t.me/s/kalpalabs, t.me/s/Telugudeals2027, Chrome Web Store item kkdmhgljkdoclnifiegbiaklgjmnbfcc
