# A176 · Failure + demand check for the 7 worlds

Built 9 Dec 2026 (Build sprint, lane B). Rule 0: the ideas at the end are a list for Akhil. Nothing here changes a product without his yes.

**How it was checked (9 Dec 2026, read-only, public pages):**
- **Loot Drop** ([loot-drop.io](https://www.loot-drop.io/), "1100+ failed startup case studies"; robots.txt allows all pages). I read the 1,000 startup pages listed in its sitemap and matched them to each world by keywords. "Why it died" below is my short summary of the opening of each page's own *Failure Analysis* (the public page shows only the opening lines). Loot Drop warns its entries may contain errors, so treat these as lessons, not facts about the companies.
- **Fix My Itch by Razorpay** ([razorpay.com/m/fix-my-itch](https://razorpay.com/m/fix-my-itch/), "10,000+ real problems faced by Indians"). The page has no per-problem links, so every problem below links to that page. Open the **All Problems** list and use the category filter named in each row. The **Itch Score** is the page's own 0 to 100 score, shown on wide screens. "not shown" means the problem appeared only in the phone layout, which has no score. Only the first page of each category loads without scrolling, so matches come from those first pages.
- The free-model drafts (K294, K297–K300) were rejected: every name, date and reason in them was made up or marked UNVERIFIED.

---

## b1 · BotBhai (WhatsApp booking bot for salons, gyms, coaching, real estate in Hyderabad)

**Dead look-alikes (Loot Drop)**

| Startup | Years | Burned | Why it died | What we avoid |
|---|---|---|---|---|
| [Dukaan](https://www.loot-drop.io/startup/2425-dukaan) (India, no-code shops for small sellers) | 2020–2024 | $17.0M | Its unit economics failed, and the page calls its product-market fit a "mirage". The page blames a basic mismatch in its SaaS model. | Charge from the first salon. Keep each customer's cost to serve below what they pay (Ledger Peaks shows this). |
| [Hike Messenger](https://www.loot-drop.io/startup/2200-hike-messenger) (India's WhatsApp rival) | 2012–2021 | $261.0M | Kept changing direction while up against a winner-take-all rival, and got the timing of growth versus earning money wrong. | Build *on* WhatsApp, never against it. Stay with one customer type (salons) until it pays. |
| [Metigy](https://www.loot-drop.io/startup/2338-metigy) (AI social-media marketing for small firms) | 2014–2022 | $14.0M | No real market need first, then ran out of cash. The page calls it a category error. | Sell the booking result (fewer no-shows, more bookings), not "AI marketing". |

**Matching problems (Fix My Itch)**

| Problem | Itch Score | Category filter | How BotBhai helps |
|---|---|---|---|
| Why do confirmed salon appointments still involve 30-minute waits? | 66 | Beauty & Personal Care | A WhatsApp "your stylist is running 20 min late" message plus a live queue time. |
| Why don't salon bookings guarantee your preferred stylist? | 62 | Beauty & Personal Care | Book by stylist, with that stylist's free slots shown in the chat. |
| Why are CRM systems too complex for 3-person businesses? | not shown | SaaS | The owner runs everything from WhatsApp. There is no CRM to learn. |

## b2 · Phone apps (jyotish, photo-studio, bhasha-kids; JobCard is parked)

**Dead look-alikes (Loot Drop)**

| Startup | Years | Burned | Why it died | What we avoid |
|---|---|---|---|---|
| [VIPKid](https://www.loot-drop.io/startup/2522-vipkid) (online English for children) | 2013–2021 | $1.1B | The page calls it a "masterclass in regulatory risk mismanagement". The business depended on rules that changed overnight. | bhasha-kids: keep children's data minimal (DPDP verified parental consent). No live tutors to pay, so there is no big cost base to protect. |
| [GoGoKid](https://www.loot-drop.io/startup/2313-gogokid) (ByteDance, kids' English) | 2018–2021 | $100.0M | Unit economics that could not last, bad timing with new rules, and weak support from its parent company. | Self-paced practice that costs almost nothing per child. Grow only through paying parents. |
| [Splashup](https://www.loot-drop.io/startup/1660-splashup) (online photo editor) | 2007–2010 | $20K | Built on Flash, which died when HTML5 came in. | photo-studio uses plain web standards (PWA, canvas) and needs no plug-in or app store. |

**Matching problems (Fix My Itch)**

| Problem | Itch Score | Category filter | How it helps |
|---|---|---|---|
| Why don't global learning platforms support high-quality regional language instruction? | not shown | EdTech | bhasha-kids: Telugu first, then Hindi, for children abroad. |
| Why do AC installation charges vary unpredictably? | 70.5 | Home Services | Parked JobCard: a written job card and invoice for every AC job. |
| Why do appliance repair shops not provide warranties? | 72.8 | Home Services | Parked JobCard: a warranty line on the invoice and a 6-month service reminder. |

No dead look-alike or Fix My Itch problem matched jyotish or passport photos in the pages checked.

## b3 · Exam kits (Google Sheets kits for GATE, UPSC, TSPSC and the Job-Ready Kit)

**Dead look-alikes (Loot Drop)**

| Startup | Years | Burned | Why it died | What we avoid |
|---|---|---|---|---|
| [Lido Learning](https://www.loot-drop.io/startup/2145-lido-learning) (India, live tutoring) | 2019–2022 | $20.0M | Revenue never covered costs, and the timing was bad. | No live teachers. A one-time price for a kit that costs nothing to copy. |
| [Byju's](https://www.loot-drop.io/startup/2295-byjus) (India) | 2011–2025 | $6.0B | Growth at any cost hid bad unit economics, plus "operational hubris" in how it ran and sold. | No pressure selling and no loans to parents. Refunds and prices stated plainly. |
| [Xueba100](https://www.loot-drop.io/startup/2534-xueba100) (exam tutoring marketplace) | 2013–2020 | $100.0M | Paid more to win each customer than that customer ever paid back (the CAC-to-LTV trap). | Free channels only (YouTube, Telegram, search). No paid ads until a kit's numbers show it pays back. |

**Matching problems (Fix My Itch)**

| Problem | Itch Score | Category filter | How Kits help |
|---|---|---|---|
| Why are mock tests and analytics inaccessible to low-income exam candidates? | not shown | EdTech | Each kit links checked free official mocks and tracks scores in the sheet. |
| Why must students commit to expensive annual subscriptions before testing exam platforms? | not shown | EdTech | A small one-time price with a free sample sheet first. |
| Why do resumes fail ATS filters despite candidates being qualified for roles? | not shown | EdTech | Job-Ready Kit (A140): fit score and a tailored CV for each job post. |

## b4 · Tab Lifeboat (Chrome extension that backs up your tabs)

**Dead look-alikes (Loot Drop)**

| Startup | Years | Burned | Why it died | What we avoid |
|---|---|---|---|---|
| [Xmarks](https://www.loot-drop.io/startup/762-xmarks) (bookmark, tab and history sync) | 2006–2014 | $9.0M | The browsers built the same sync in for free (Chrome, Firefox). | Do the job Chrome sync does not: timed, restorable backups to the user's own Drive (A234), and crash recovery. |
| [Delicious](https://www.loot-drop.io/startup/2009-delicious) (social bookmarking) | 2003–2017 | $2.0M | After Yahoo bought it, there was no clear leader and the product stopped improving. | Keep a small, steady release rhythm so the product never goes stale. |
| [Youlicit](https://www.loot-drop.io/startup/1645-youlicit) (browser extension, content tips) | 2008–2011 | $200K | Could not stand out once bigger players added the same feature. | One clear promise ("never lose your tabs"), and nothing that a browser gives away free. |

**Matching problems (Fix My Itch):** none. No problem about lost tabs or browser crashes appeared in the categories checked (B2B Services, SaaS, Consumer Services, Other). Demand for Tab Lifeboat has to come from its own signals (store reviews, A113), not from this list.

## b5 · Telugu Deals (money calculators, Telugu deals channel, newsletter)

**Dead look-alikes (Loot Drop)**

| Startup | Years | Burned | Why it died | What we avoid |
|---|---|---|---|---|
| [24quan](https://www.loot-drop.io/startup/2525-24quan) (a Chinese Groupon copy) | 2010–2013 | $10.0M | A subsidy war against many look-alike rivals with no difference between them. | We never pay for discounts. We only pass on real deals, with the affiliate tag shown (ASCI). |
| [Groop](https://www.loot-drop.io/startup/2283-groop) (Turkish group buying) | 2017–2021 | $500K | No need that could be defended, bad unit economics, and an unstable economy. | Our edge is Telugu-language trust, not price. Costs stay near zero (a free channel). |
| [Bountii](https://www.loot-drop.io/startup/1663-bountii) (price comparison extension) | 2007–2010 | $1.0M | Google Shopping built price comparison into search. | Do not compete on price search. Curate and explain in Telugu, which big sites do not do. |

**Matching problems (Fix My Itch)**

| Problem | Itch Score | Category filter | How Deals helps |
|---|---|---|---|
| Why do payment apps have confusing cashback terms? | 81.2 | Payment Issues | Short Telugu "what this cashback really gives you" notes on each deal. |
| Why is reward visibility missing across UPI and wallet ecosystems? | 77.2 | Payment Issues | A calculator that compares cards, UPI and wallet offers for one purchase. |
| Why can't users redeem credit card reward points easily? | 73.2 | Payment Issues | A Telugu guide plus a points-to-rupees calculator. |

## b6 · Ledger Peaks (AI cost per customer in ₹ + compliance evidence for Indian AI startups)

**Dead look-alikes (Loot Drop)**

| Startup | Years | Burned | Why it died | What we avoid |
|---|---|---|---|---|
| [Sleek](https://www.loot-drop.io/startup/2529-sleek) (expense management + corporate cards) | 2019–2023 | $10.0M | Came in late with a product like everyone else's, right into the 2022–23 fintech downturn. | Stay narrow: AI cost per customer in ₹ plus the DPDP evidence pack, which general expense tools do not offer. |
| [Sider](https://www.loot-drop.io/startup/2494-sider) (code review SaaS for developers) | 2012–2024 | $7.0M | Squeezed between free open-source tools and big enterprise platforms. | A free tier that beats DIY scripts, and a price small Indian teams can pay. Do not chase enterprise buyers. |
| [Verelo](https://www.loot-drop.io/startup/1943-verelo) (website monitoring SaaS) | 2012–2013 | $200K | Too little money and too little traction. | Win pilot customers first (A157) and keep costs on free tiers until there is revenue. |

**Matching problems (Fix My Itch)**: these are close, but none is about AI spend itself.

| Problem | Itch Score | Category filter | How Ledger Peaks helps |
|---|---|---|---|
| Why do people struggle to track where their money goes each month? | 90.5 | FinTech | This is a consumer problem. For a team, the same pain is "where did our AI bill go?", which the cost X-ray answers. |
| Why do micro-SMEs waste 10+ hours weekly on invoice management? | 67.5 | B2B Services | Reads provider bills automatically, so there is no hand-made spreadsheet. |
| Why isn't subscription pause logic built into auto-debit infrastructure? | 76.2 | Payment Issues | Alerts that flag idle or duplicate AI subscriptions before the next debit. |

## b7 · Trading Lab (backtests + paper trading; Akhil's own money only, never sold, no tips)

**Dead look-alikes (Loot Drop)**

| Startup | Years | Burned | Why it died | What we avoid |
|---|---|---|---|---|
| [Grasp](https://www.loot-drop.io/startup/2511-grasp) (UK retail investing app) | 2022–2024 | $4.0M | Bad market timing (it launched in 2022), a crowded market where every app looked the same, and unit economics that could not last. | Trading Lab is not a product to sell. It stays an internal tool. |
| [Koinex](https://www.loot-drop.io/startup/1879-koinex) (India crypto exchange) | 2017–2019 | $7.0M | Indian rules changed: RBI barred banks from dealing with crypto firms. | Only SEBI-regulated venues through a registered broker's API. Re-check the rules before any live step. |
| [Voyager Digital](https://www.loot-drop.io/startup/2058-voyager-digital) (crypto yield) | 2018–2022 | $160.0M | Paid customers 8–12% by lending their money to borrowers who did not put up enough security. | Never chase yield. Stop-losses and a daily loss cap are built in (rule 4). |

**Matching problems (Fix My Itch)**

| Problem | Itch Score | Category filter | Note |
|---|---|---|---|
| Why does investing feel intimidating to ordinary people? | 81.5 | FinTech | Recorded only. b7 gives no tips to others (SEBI), so this does not become a product. |

No other FinTech problem in the list matched b7.

---

## New ideas for Akhil (a list only; nothing changes without his yes)

1. **BotBhai "running late" message** for salons (Itch 66). It sends a WhatsApp update with the real wait time, built on the booking flow we already have.
2. **BotBhai template for home beauticians who visit elderly clients:** "Why can't elderly people find at-home beautician services?" scored **75** (Beauty & Personal Care).
3. **JobCard**: Fix My Itch scores AC installation prices (70.5) and missing repair warranties (72.8). That is evidence if Akhil ever wants to un-park it. It stays parked until he says so.
4. **Telugu Deals "cashback decoder"**: a weekly Telugu post plus a calculator for payment-app cashback terms (Itch 81.2, the highest match for our worlds).
5. **Kits free mock pack**: one free official-mock tracker sheet as the sample for each exam, which answers "mock tests inaccessible to low-income candidates".
