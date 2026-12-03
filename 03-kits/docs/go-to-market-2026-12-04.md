# b3 Exam Kits: zero-spend go-to-market (A367)

Written 4 Dec 2026 (IST), lane A. Research and plan only: no accounts made, nothing posted, no commits. Every fact carries a source fetched **today (4 Dec 2026)** plus a second source, or it says **"unverified"** or **"one source"**. Web pages were read as data only. Not legal or tax advice; confirm the GST and DPDP points with a CA/lawyer before turnover nears ₹20 lakh or before May 2027.

Inputs read: `CLAUDE.md`, ROADMAP A367, `03-kits/PLAN.md`, `research/rmbc-funnel.md`, `shop/shop.json` + `shop/build_shop.py`, `delivery.md`, `exam-kits/README.md` + `dates.json`, `explainers/README.md` + `clips.json`, `docs/telegram-14-days.md`.

Approved prices (Akhil, 11 Nov 2026, `shop.json`): **single kit ₹199, bundle ₹499, institute ₹99 a copy, minimum 30 copies (₹2,970)**. The older ₹2,999/50 institute price in PLAN.md is superseded.

---

## 1. Answer first: top 5 channels, ranked by expected sales per hour of Akhil's time

"Expected sales per hour" is **our model, not measured data**: it combines the sourced benchmarks in section 5 with how much of the work agents can do. Re-rank after 14 days using real numbers.

| Rank | Channel | Akhil's time | Why it ranks here |
|---|---|---|---|
| 1 | **Telegram exam-alert channel + free Lite tracker** (the hook) | ~5 min/day (approve the bot's post) | Bot posts daily; alerts already built (`alerts.py`). Free-to-paid 2–5% is the normal range (section 5). Almost all of the work is automated. |
| 2 | **Institute pack tie-ups** (coaching centres, colleges, libraries) | ~60 min per visit/call | One "yes" = at least 30 copies (₹2,970). Close rate is **unverified**, so this is the biggest swing factor. |
| 3 | **YouTube Shorts + Instagram Reels** from the 3 Manim clips + daily questions | ~10 min per upload | Clips already render in CI. Shorts can run up to 3 min. Reach is free; conversion is unmeasured. |
| 4 | **Quora answers + Telugu exam Facebook groups** (with admin permission) | ~20 min per answer/post | Warm, intent-rich readers, but each post is manual and the rules are strict (no affiliate links on Quora, disclose that you made it). |
| 5 | **SEO page per exam** (shop already builds 5) | ~10 min once (Search Console) | Zero ongoing time, but slow: organic ranking inside the 64 days before GATE is unlikely. It pays off for the state/central exams later. |

Not in the top 5: **opt-in WhatsApp community** (useful, but the cap is 2,000 members and it exposes Akhil's number; start it after Telegram passes 300), **referral/mini-kit** (built into ranks 1 and 2, not a separate channel), **Google Play** (not zero spend: see section 2).

---

## 2. Where to sell (fees and payout, checked today)

Net per sale is worked out on the ₹199 kit. GST at 18% is added to platform fees where the provider charges it.

| Channel | Fees (source today + second source) | Net on ₹199 | Payout | Verdict |
|---|---|---|---|---|
| **Own site + Razorpay Payment Page** (already wired: `delivery.md`) | Standard domestic **2% + GST** (2.36% effective), **no setup fee, no AMC**; UPI has zero bank MDR, but the 2% platform fee still applies. **New-merchant offer: 0% platform fee for 90 days or ₹5 lakh GMV, for merchants activated on or after 1 Jul 2026.** Sources: Razorpay's own India pages razorpay.com/blog/razorpay-payment-gateway-pricing-explained/ and /payment-gateway-pricing-by-business-category-india/ (razorpay.com/pricing redirected our fetch to the **US** page, so the India rate card itself was not readable today); second source amitralabs.com/blog/razorpay-ecommerce-payment-integration ("2% … standard rate card, July 2026"). **One-time ₹199 KYC fee (PLAN.md): unverified today.** Akhil will see it at sign-up; if it is charged, it is the only spend in this plan. | ₹199.00 during the offer; **₹194.30** after | To Akhil's bank (settlement timing **unverified**) | **PICK** (main checkout) |
| **Cashfree Payment Forms** (backup) | 1.95% + GST, ₹0 setup; **0% platform fee up to ₹20 lakh GMV till 31 Mar 2027 for sign-ups on or after 21 Jul 2026** (cashfree.com/blog/payment-gateway-charges-india-free-payment-gateway/ and cashfree.com/blog/payment-gateway-offers/, both Cashfree's own). One older Cashfree page in search results mentions a **₹4,999 AMC**: conflicting, so **unverified**. No independent second source found today. | ₹199 in the offer; ≈₹194.40 after | Bank | Backup only if Razorpay KYC stalls; check AMC at sign-up |
| **Topmate** | 10% commission on own-link sales, 20% on marketplace sales, transaction charge at least 2% for INR; **the buyer pays a platform fee on top (₹5 for prices ₹101–199, ₹10 from ₹200)**; no monthly fee (topmate.io/fees, "checked against Topmate's own code 2 Nov 2026", and topmate.io/pricing; second source getvik.com/blog/topmate-vs-getvik: "10% … own link, 20% … marketplace, no monthly fee"). Plus 0.1% TDS u/s 194-O (PLAN.md, **not re-checked today**). | Own link **₹175.12** (buyer pays ₹204); marketplace **₹155.22** | Bank (timing **unverified**) | **Second listing for discovery only** (it has a "tutors and exam mentors" category) |
| **Instamojo** | Payment links **2% + ₹3**; store transaction fee 5% + ₹3, and **digital products 10% + ₹3** on the lower plans (5% + ₹3 on the top plan); store plans shown at ₹1,499 and ₹2,499 a month (instamojo.com/pricing; second sources wise.com/in/blog/instamojo-payment-gateway-pricing-charges-features "2% + ₹3 … 18% GST on fee" and saasworthy "2% + ₹3 excl. GST"; Instamojo's own store calculator shows 10% + ₹3). | Link **₹190.76**; digital store **₹171.98** | Bank | Skip (Razorpay is cheaper and already wired) |
| **Gumroad** | **10% + $0.50** direct, **30%** via Discover (gumroad.com/pricing; second sources ecomm.design/gumroad-review and swell.is, which add that card processing is charged on top). Gumroad is Merchant of Record and handles tax. **India bank payouts in INR are supported, minimum $100 balance, payout day Tuesday; UPI shown to Indian buyers at checkout** (gumroad.com/help/article/13-getting-paid). | ≈**₹135** at an assumed ₹88/$ (**rate not checked today**), before card processing | INR bank, after $100 | Skip: the fixed $0.50 eats ~22% of a ₹199 kit |
| **Google Play app** | One-time **$25** developer registration (splitmetrics.com and primetestlab.com); digital content sold in an app goes through Play billing or an approved alternative billing system; **99% of fee-paying developers qualify for a fee of 15% or less**, and India alternative billing is that fee **minus 4%** (support.google.com/googleplay/android-developer/answer/112622; second source splitmetrics). | ≈₹169 at 15% | Google payout | **Not feasible at zero spend** ($25 + a 15% cut). Revisit after ₹10,000 of sales |
| **Direct UPI QR to Akhil's own UPI ID** | ₹0 fee, but no webhook, so delivery is manual and there is no automatic receipt. Rules on using a personal UPI ID for business: **unverified**. | ₹199 | Instant | Fallback for institute invoices only |

**Recommendation:** Razorpay Payment Pages on the kits site (delivery code already built and tested), Topmate as a second listing. Nothing else until 25 sales.

---

## 3. Free reach: the exact play for each channel

### 3.1 Telegram exam-alert channel (the free hook)
- **Fact:** Telegram channels can have an unlimited number of subscribers (telegram.org/faq_channels; **one source**, official).
- **Play:**
  1. Use the existing channel "Library of Ranks" (`docs/telegram-14-days.md`). Every day at 7:30 AM IST: a GATE CS quiz poll from `telegram-14-days.csv`, a "{days} days to GATE" countdown, and yesterday's answer.
  2. `alerts.py` adds 7/3/1-day reminders for every row in `dates.json` (switch on with `EXAM_ALERTS_GO=1` after Akhil's "go").
  3. Footer only: the free Lite tracker link. At most 1 promo post in 5 (agent rule `b3.telegram`).
  4. One channel per exam family later (GATE, TG/AP state, SSC/RRB, banks), so alerts stay relevant.
- **Why it is the hook:** joining a channel is an opt-in, and no phone numbers are stored (`exam-kits/README.md`).

### 3.2 YouTube Shorts + Instagram Reels
- **Fact:** Shorts can be up to 3 minutes long, for uploads on or after 15 Oct 2024 (support.google.com/youtube/answer/15424877 and blog.youtube "Tall updates coming to Shorts"; third source 1of10.com). Instagram Reels length limits: **unverified today** (our clips are 24–29 s, so the limit does not matter).
- **Content (built from what exists):**
  1. The 3 Manim clips (`explainers/`: simple interest, speed-time graph, profit %; 1080×1920, English + Telugu captions). They fit SSC, RRB, bank and TG/AP aptitude sections. Post each one with the question first, then the method.
  2. "Day N question": turn each of the 14 Telegram questions into a 20–30 s Short (question for 5 s → "pause and solve" → worked answer). The agent renders them with the same Manim pipeline; end card: "Daily question + exam alerts: Telegram link in bio".
  3. "60 days to GATE: how I'd split the days": a screen recording of the Kit's tracker sheet (no rank claims).
  4. Telugu-caption versions of every clip for the state-exam audience.
- **Rhythm:** 3 a week (agent `b3.shorts` writes the scripts; Akhil uploads from his PC, ~10 min each; nothing auto-posts without "go").
- **Rule:** before public use, a native speaker reads the Telugu captions (explainers README).

### 3.3 Opt-in WhatsApp community
- **Fact:** a WhatsApp community holds **up to 2,000 members in total**, counting everyone in its sub-groups and the announcement group (faq.whatsapp.com/438859978317289 and faq.whatsapp.com/582420703681043; second source inviter.co). A single group holds 1,024 (inviter.co; faq.whatsapp.com/1418342145436771 for the general chat).
- **Play:**
  1. Open it only after the Telegram channel passes ~300 members.
  2. The join link appears **only** on our site and in the Telegram channel. Joining by link is the opt-in; we never add numbers, never cold-message, and never export the members' numbers (WhatsApp opt-in rule + TRAI, CLAUDE.md rule 4).
  3. Use the announcement group only: the same daily question + exam alerts, with the kit link at most once a week.
- **Cost note:** WhatsApp **Business API** marketing messages cost money per message (≈₹0.86 in PLAN.md, **not re-checked today**). That is why the community uses the free app, not the API.

### 3.4 College / coaching / library tie-ups (institute pack)
- **Offer:** ₹99 a copy, minimum 30 (₹2,970). The institute gets copies for its students with the institute's name on the Start sheet. Option to resell at ₹199 for a 30% share (PLAN.md).
- **Play:**
  1. The agent builds a list of 20 Hyderabad coaching centres, college placement/GATE cells and paid study libraries **from their own websites and public pages only** (no Google Maps or Justdial scraping: CLAUDE.md rule 4).
  2. Akhil visits or calls 2 a week. Leave-behind: a one-page PDF + a free 7-day demo copy.
  3. Payment by a Razorpay Payment Page for the institute tier (quantity field, minimum 30), or invoice + UPI.
- **Rules:** no rank or selection claims in the pitch; any testimonial needs the student's **written consent** (CCPA coaching guidelines, section 7).

### 3.5 Telugu exam Facebook groups and Quora (legitimately, no spam)
- **Quora facts:** answers must **disclose relevant affiliations** in the answer or the credential; **affiliate links are not allowed**; self-promotion that is not part of a direct, helpful answer is not allowed; promoting the same product too often counts as spam (help.quora.com "Question and Answer Policies" and "Platform Policies"; second source reeling.app summary of the same rules).
- **Quora play:** 2 answers a week to real questions ("How to revise for GATE CS in the last 2 months?", "TGPSC Group 2 syllabus tracker?"). Give a full answer in the text. Add one line: "Disclosure: I make the Kalpa exam trackers; the free version is here: <Lite link>". No paid link.
- **Facebook groups:** group rules are set by each group's admins (Meta's own rules on promotion: **unverified today**).
  1. Join 5 Telugu state-exam groups.
  2. Message each admin first: "Can I share a free Telugu syllabus tracker once?"
  3. Post only where the admin says yes, once per group, with "I made this" in the first line.
  4. Never DM members.
- Agent `b3.answers` drafts; Akhil posts (~20 min each).

### 3.6 SEO page per exam
- The shop already builds 5 exam pages (`shop/dist/`: gate-2027-cs, ssc-cgl, rrb-ntpc, tgpsc-group2, tgpsc-group3) with sitemap, robots.txt and llms.txt. Add one page per exam in `exam-kits/exams/` (27 kits).
- Each page: the official syllabus outline + official date table (each row linked to the official notice) + a free Lite download + the paid kit. It must pass `test_seo.py` (20 SEO checks) and the 390 px tap sweep before going live.
- Akhil: verify the domain in Google Search Console and submit the sitemap (needs his Google login; ~10 min on PC).
- Expect slow results: no ranking data exists yet, so no traffic number is claimed.

### 3.7 Referral / free mini-kit
- **Free mini-kit = the Lite tracker** (countdown + bare syllabus checklist, view-only; PLAN.md price ladder). It is the lead magnet on every channel.
- **Referral:** teachers and Telegram admins get **30% of each sale** through a "referred by" field on the Payment Page (PLAN.md). Under ASCI, anyone paid this way must label their posts **"Ad" or "Affiliate"**, upfront, not buried in hashtags; on videos the label must stay on screen for at least 3 s (≤15 s videos) or one-third of the length (15 s–2 min) (ascionline.in Influencer Guidelines PDF + ASCI Code book; second source digigrowvity.com).
- No student-to-student "invite 3 friends" schemes: they push spam and need the same disclosures.

---

## 4. Launch calendar

`dates.json` holds only GATE 2027 today. **Other exams have no checked dates in the repo**, so this calendar keys only to GATE. State and central kits launch within 7 days of each official notification (PLAN.md rule; `b3.calendar` watcher).

GATE 2027 facts (gate2027.iitm.ac.in/important_dates, fetched today; matches `dates.json`, checked 4 Dec 2026): city allotment slip **4 Jan 2027**; exams **6–7, 13–14 and 20–21 Feb 2027**; results **19 Mar 2027**; "all dates are liable to change". From 4 Dec 2026 it is **64 days** to 6 Feb.

| When | What |
|---|---|
| **Day 1–14 (suggested Mon 7 Dec → Sun 20 Dec 2026)** | 14-day launch, below. Needs Akhil's "go" + a live payment page first. |
| 21 Dec → 3 Jan | Keep the daily questions going (agent writes days 15–45); 3 Shorts a week; institute visits 2 a week. |
| **4 Jan 2027** | "City slip is out: check yours on GOAPS" alert. Add this row to `dates.json` (official link) so `alerts.py` sends it. |
| ~7 Jan (30 days to go) | "Last-30-days revision" content week; bundle (₹499) highlighted. No countdown-sale wording. |
| 30 Jan, 3 Feb, 5 Feb | `alerts.py` 7/3/1-day reminders for weekend 1 (then the same for 13 and 20 Feb). |
| 6 Feb → 21 Feb | Exam weeks: alerts only, no selling posts. |
| **19 Mar 2027** | Results: ask buyers for feedback; use a testimonial only with written consent and no rank claims. Switch focus to state/central kits. |

### First 14 days (Akhil ≤ 60 min a day; the agents do the rest)

| Day | Akhil (minutes) | Agents |
|---|---|---|
| 1 | Say "go"; pin the welcome post in Telegram (10) | Shop page live with the payment link; first quiz post; tap-test the live URL |
| 2 | Upload Short/Reel #1, speed-time graph (10) | Render the Telugu version; write next week's scripts |
| 3 | Post Quora answer #1 with the disclosure line (20) | Draft 3 more answers |
| 4 | Call or visit institute #1 (60) | 20-institute list from public sites; leave-behind PDF |
| 5 | Upload Short #2, simple interest (10) | Daily quiz; count Lite opens |
| 6 | Message 5 Facebook group admins for permission (15) | Draft the group post (English + Telugu) |
| 7 | Read the week-1 numbers (10) | Report: members, Lite opens, page visits, sales vs section 5 targets |
| 8 | Upload Short #3, profit % (10) | "Day N question" Short #1 rendered |
| 9 | Post in groups whose admins said yes (20) | — |
| 10 | Search Console: verify + submit sitemap (10) | Add 2 more exam SEO pages (tests green) |
| 11 | Institute #2 (60) | Referral page text for teachers, with the ASCI label rule |
| 12 | Quora answer #2 (20) | — |
| 13 | Upload kit-walkthrough Short (10) | Screen recording of the tracker sheet |
| 14 | 15-min review: keep, change or drop each channel by the numbers | Re-rank section 1 using real data |

---

## 5. Conversion maths (sourced benchmarks)

| Benchmark | Value | Source today + second source |
|---|---|---|
| Landing pages, median, all industries | **6.6%** | unbounce.com/conversion-benchmark-report (41,000 pages, Q4 2024 data); webtonic.io |
| Education landing pages, median | **8.4%** (online course pages 18.3%; tutoring 4.9%) | unbounce.com/conversion-benchmark-report/education-conversion-rate; webtonic.io |
| Pages reached from email, median | **19.3%** (paid social 12.0%) | webtonic.io citing Unbounce 2024 (**one source**) |
| Free → paid (freemium) | **2–5% typical; 3–5% "good"** | kissmetrics.io; subscriptionplaybook.com (ChartMogul 2026); Lenny's Newsletter survey; EdTech freemium **2.1%** (First Page Sage, quoted by milan-novotny.com, **one source**) |
| GATE 2026 market | **10,11,719 registered, 7,97,434 appeared** | IIT Guwahati GATE 2026 report (gate2026.iitg.ac.in); madeeasy.in; jagranjosh.com. CS-paper share: **unverified**, not used |

**Worked funnel for the GATE kit, 7 Dec → 6 Feb (our model, using the low ends):**
- Goal **30 kit sales** (₹199) = ₹5,970 gross, ₹5,970 net in Razorpay's 0% window (₹5,829 after it).
- At 3% free-to-paid we need **~1,000 engaged free users** (Telegram + Lite).
- At the 8.4% education-page median, 30 sales need **~360 sales-page visits**. If the warm Telegram/email traffic converts nearer 19.3%, that falls to ~155.
- Using EdTech's 2.1%, it is **~1,430 free users** for 30 sales.
- **Institute maths:** one deal = 30 copies = ₹2,970 ≈ 15 single sales. Two institute deals in 60 days would match the whole social funnel. Institute close rate: **unverified**, so measure it from day 4.
- **Kill/keep rule (day 14):** if a channel brings fewer than 50 Lite opens per hour of Akhil's time, drop it; if one institute buys, double the visits.

---

## 6. Legal checklist (before anything goes live)

| # | Rule | What we do | Sources |
|---|---|---|---|
| 1 | **ASCI disclosure** | Paid referrers and partner teachers label posts "Ad"/"Affiliate" upfront (not in bio, not in a hashtag pile); video label at least 3 s, or one-third of the length for 15 s–2 min videos. When Akhil posts personally about our kits: "I made this". | ascionline.in Influencer Advertising Guidelines PDF + ASCI Code book; ASCI "Guide for Influencers" (covers 1K to 10M followers); digigrowvity.com |
| 2 | **No rank/selection guarantees, no false urgency** | CCPA's Guidelines for Prevention of Misleading Advertisement in Coaching Sector, 2024 ban false claims about selections, ranks or success rate and false urgency, and require written consent for student testimonials. Our kits may not count as "coaching", but we follow it anyway. No "only today" or countdown-sale wording (Dark Patterns Guidelines 2023, per `telegram-14-days.md`; **not re-checked today**). | pib.gov.in PRID=2073013; chambers.com; consumeraffairs.gov.in CCPA coaching e-book |
| 3 | **Consumer Protection (E-Commerce) Rules 2020: seller details** | Show on the site footer and payment page: legal name, geographic address, website, customer-care email and phone, **grievance officer name, designation and contact**; acknowledge complaints within **48 hours** and resolve within **one month**; clear refund, payment and delivery info. On Topmate (a marketplace), give Topmate the same details plus PAN (GSTIN where applicable). | thc.nic.in Rules PDF (r.4, r.6); taxguru.in notification PDF; consumerprotection.in |
| 4 | **Refund policy** | Keep the current "works-or-refund within 7 days: fix within 48 h or full refund" (`build_shop.py`). Rule 6(3) bars refusing a refund when the product is deficient or not as advertised, so the policy must never say "no refunds". | Same E-Commerce Rules sources |
| 5 | **DPDP for students, including minors** | DPDP Rules were notified **14 Nov 2025** with an **18-month** phase-in. The child-consent rule (Rule 10, verifiable parental consent, child = under 18) starts at the end of that period (~**May 2027**). Now: collect only email + payment ID; privacy notice on the page; a "I am 18 or older, or my parent/guardian is buying" tick at checkout; Telegram alerts store no numbers; a deletion request is honoured within the notice's stated time. | static.pib.gov.in DPDP Rules note (14 Nov 2025, 18-month phase); sansalegal.com and privacyosglobal.com (Rule 10 commences at 18 months); governancedocs.com (child = under 18) |
| 6 | **GST threshold** | Services: registration above **₹20 lakh** aggregate all-India turnover (₹10 lakh in special-category states; Telangana is not one). Supplying services through an e-commerce operator (Topmate, Instamojo store) is also exempt up to ₹20 lakh (**Notification 65/2017-CT**). Kalpa is far below this; price GST-inclusive anyway (PLAN.md). | gstcouncil.gov.in registration flyer; caclubindia.com; theshopmate.com |
| 7 | **TRAI / WhatsApp opt-in** | No cold calls, SMS or WhatsApp; the community is join-by-link only; no bought or scraped numbers. | CLAUDE.md rule 4 (house rule; TRAI text **not re-fetched today**) |
| 8 | **Not affiliated** | Every page and post: "Not affiliated with IIT Madras / TGPSC / SSC …"; official links only; no re-hosted coaching material. | `exam-kits/README.md` |

---

## 7. What only Akhil can do (on his PC; logins don't work on his phone)

| # | Task | Minutes |
|---|---|---|
| 1 | **Razorpay sign-up + KYC** (PAN, bank account; Udyam if asked). If the ₹199 KYC fee appears, decide yes/no (it is the only spend); the backup is Cashfree. | 30 (+ wait for approval) |
| 2 | Create 3 Razorpay **Payment Pages** (kit ₹199, bundle ₹499, institute ₹99 × min 30) from our copy, then do the `delivery.md` switch-on (KV, webhook secret, env vars; never paste secrets in chat) | 20 + 20 |
| 3 | **Decide the grievance-officer details** to publish (name, email, phone, a postal address; a business address if he does not want his home address shown) | 5 |
| 4 | Telegram: give the channel a public username, add the bot as admin, say "go" for `EXAM_ALERTS_GO` | 10 |
| 5 | **YouTube channel + Instagram professional account** for Kalpa exam kits; then upload ~3 Shorts a week | 20 once; 10 per upload |
| 6 | **Topmate profile** (second listing; PAN for TDS) | 15 |
| 7 | **Google Search Console**: verify the kits domain, submit the sitemap | 10 |
| 8 | Institute calls/visits (2 a week) | 60 each |
| 9 | Say **"go"** for each public thing (shop live, Telegram posts, community link) | 1 each |

Total to launch: **~2 h 10 min** of one-time setup (items 1–7 and 9), then ≤60 min a day.

---

## 8. Open points (CEO queue candidates)
- **₹199 Razorpay KYC fee:** unverified today; if real, it breaks "zero spend" by ₹199 (+GST). Akhil decides.
- **Early-bird ₹99 for the first 30 buyers** (PLAN.md) is not in the approved `shop.json` prices; it needs Akhil's yes before any use, and the count must be real.
- **Exam dates beyond GATE:** `dates.json` has none. The agent should add checked rows (official notice + checked date) for UPSC CSE 2027 prelims (PLAN.md says 23 May 2027, **unverified today**) and each TG/AP notification as it is published.
- **Instagram Reels limits, Meta group-promotion rules, Razorpay/Topmate settlement timing:** unverified today; check before relying on them.

## Sources (all fetched 4 Dec 2026)
Razorpay: razorpay.com/blog/razorpay-payment-gateway-pricing-explained/, razorpay.com/blog/payment-gateway-pricing-by-business-category-india/, razorpay.com/blog/payment-gateway-charges-india-first-year/, amitralabs.com/blog/razorpay-ecommerce-payment-integration (razorpay.com/pricing → US page). Cashfree: cashfree.com/blog/payment-gateway-charges-india-free-payment-gateway/, cashfree.com/blog/payment-gateway-offers/. Topmate: topmate.io/fees, topmate.io/pricing, getvik.com/blog/topmate-vs-getvik. Instamojo: instamojo.com/pricing/, wise.com/in/blog/instamojo-payment-gateway-pricing-charges-features, saasworthy.com/product/instamojo. Gumroad: gumroad.com/pricing, gumroad.com/help/article/13-getting-paid, ecomm.design/gumroad-review, swell.is/content/gumroad-pricing. Google Play: support.google.com/googleplay/android-developer/answer/112622, splitmetrics.com/blog/google-play-apple-app-store-fees/, primetestlab.com/blog/google-play-developer-fee. GATE: gate2027.iitm.ac.in/important_dates; gate2026.iitg.ac.in report, madeeasy.in/blog/gate-exam-data-and-statistics, jagranjosh.com. Telegram: telegram.org/faq_channels. YouTube: support.google.com/youtube/answer/15424877, blog.youtube/news-and-events/tall-updates-coming-to-shorts/, 1of10.com. WhatsApp: faq.whatsapp.com/438859978317289, /582420703681043, /1418342145436771, inviter.co/blog/whatsapp-community-member-limit. Quora: help.quora.com Question and Answer Policies, Platform Policies, affiliation-disclosure article; reeling.app. Benchmarks: unbounce.com/conversion-benchmark-report/ (+ education page), webtonic.io, kissmetrics.io/glossary/free-to-paid-conversion, subscriptionplaybook.com, lennysnewsletter.com, milan-novotny.com. ASCI: ascionline.in Influencer Guidelines PDF, ASCI Code book, ASCI Guide for Influencers, digigrowvity.com. CCPA coaching: pib.gov.in PRID=2073013, chambers.com, consumeraffairs.gov.in e-book. E-Commerce Rules: thc.nic.in PDF, taxguru.in PDF, consumerprotection.in. DPDP: static.pib.gov.in (14 Nov 2025 note), sansalegal.com, privacyosglobal.com, governancedocs.com. GST: gstcouncil.gov.in flyer, caclubindia.com, theshopmate.com.
