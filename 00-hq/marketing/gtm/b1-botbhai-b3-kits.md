# Go-to-market sheets: b1 BotBhai and b3 Exam Kits

Researched 10 Dec 2026 (web, Firecrawl, public pages only). Builds on the repo's earlier work: `01-botbhai/PLAN.md` §2 and §4, `00-hq/research/competitors-2026-11-11.md`, `03-kits/PLAN.md` §4, `03-kits/research/a151-exam-market.md`, `market-teardown-2026-12-04.md` and `near-exams-2026-12-04.md`. None of that is repeated here except where it is re-checked.

**Labels.** **V** = two sources agree (at least one fetched today). **1 src** = one source fetched today. **U** = unverified. **repo** = figure from a repo file, not re-fetched today. Every web figure below was read today unless it says otherwise.

**What could not be fetched today.** The proxy blocked the OpenStreetMap Overpass API (overpass-api.de) and Google autocomplete (suggestqueries.google.com). That means there is no fresh OSM count and no autocomplete demand evidence. Facebook group pages refuse fetchers, so every Facebook group size is **U**. Google Trends was not tried. The proxy rule says not to route round a blocked host.

**Prices.** Only the approved prices are used. No new prices are proposed.

---

## Sheet 1 · b1 BotBhai (salons first, then gyms, then real-estate agents, Hyderabad)

| Row | Finding | Source / label |
|---|---|---|
| **1. Who buys** | The owner-operator of a 2–6 chair unisex or ladies salon in a dense Hyderabad area (SR Nagar/Ameerpet, KPHB, Madhapur/Kondapur, Dilsukhnagar) who loses bookings to missed calls and late-night messages. Gyms come next (January resolution rush), then RERA-registered agents. | repo PLAN §2 |
| **2. How many: salons** | **5,820** "beauty salons" in Hyderabad, plus **991** in Secunderabad (India total 330,978, Aug 2025 data). Separately, **3,270** "hair salons" in Hyderabad plus **485** in Secunderabad. The two categories overlap, so do not add them together. Telangana-wide: 12,566 beauty salons and 10,562 hair salons. | poidata.io beauty-salon and hair-salon India reports · **1 src** (vendor counts, probably built from map listings) |
| | Cross-check (different measure, old): **17,913** salon-running Nayi Brahmin applicants for Telangana's free-power scheme (statewide, July 2021). | telanganatoday.com · old, so the order of magnitude agrees but the figure is not a match |
| | Repo: OSM gave only **142** "salon" rows for Hyderabad. Only 13 had a phone number and 24 were cosmetics shops. Only 3 were near Ameerpet. | repo PLAN §4, docs/sales/README.md (OSM is thin) |
| | Online presence: **91%** of India's beauty salons list no website, and 52% list a phone number. This is national, not Hyderabad. | poidata.io beauty-salon report · 1 src |
| **2. How many: gyms** | **1,819** gyms in Hyderabad, plus **384** in Secunderabad. Telangana has 4,559 (Nov–Dec 2025 data). | poidata.io gym report · 1 src |
| | Cross-check: "Recent business listings estimate **1,145** gyms in Hyderabad (as of Oct 15, 2025)", credited to Rentech Digital. | ezist.net · second source **disagrees by ~60%**, so treat the count as "1,100–2,200" |
| **2. How many: real estate** | **5,473 RERA-registered agents** in Telangana (statewide, not Hyderabad-only), from the live counter on the regulator's home page. | rera.telangana.gov.in · **1 src (official)**. Older figure: 1,492 agents by May 2021 (telanganatoday.com) |
| | 2,122 "real estate agencies" in Hyderabad plus 410 in Secunderabad (Aug 2025). | poidata.io · 1 src |
| **3. Where they are** | **Salons:** on the street. Clusters of 8–15 salons per commercial street (repo, observed). FB groups "Hyderabad Spa and Salon Professionals" and "Beauty salons in Hyderabad" exist, but their member counts are **U** (Facebook blocks fetchers). No salon-owner association with a published member count was found. | facebook.com/groups/420892414760981, /1710756759500694 · U |
| | **Gyms:** Telangana Gym Owners association has a Facebook page (TGYMOA, count U) and an Instagram account @gymownerscommunity with **193 followers** (search snippet). Gym owners are not gathered online in any real number. | instagram.com/gymownerscommunity · 1 src (snippet) |
| | **Real estate:** Hyderabad Realtors Association (HRA): "100% RERA-registered" membership and "100+ events", but **no member count published**. It is NAR-India's Hyderabad chapter. NAR-India claims "45 member associations and over 50,000 realtors" nationally (Facebook post snippet, U). The TGRERA public agent register (rerait.telangana.gov.in) is the official list. | irecindia.com/about-hra · 1 src; NAR-India figure U |
| **4. First channel + why** | **Walk-ins to salon clusters (2 blocks a week).** Why, from the data: (a) 91% of salons have no website and only about half list a phone number, so they cannot be reached online. (b) OSM held contact details for only 13 of 142 salons. (c) The online groups have no verifiable size. (d) The legal options are narrow: no cold calls or SMS (TRAI), no scraping of Maps, Justdial or Instagram, and WhatsApp is opt-in only. (e) The offer is a free pilot, which a face-to-face demo sells best. Gyms come second, timed for the January rush. Real estate comes last: it is the largest verified count (5,473), but its only gathering points are associations and events, not streets. | rows 2–3 above; repo PLAN §4 |
| **5. Offer + approved price** | **13 Dec:** a FREE 14-day pilot. Website chat + callback (**not WhatsApp**), answering in English, Telugu, Hindi, Tenglish and Hinglish, and booking slots. No money until the pilot ends and the owner says yes. After a yes: Starter ₹999 once; Lite ₹1,999 setup + ₹999/month; Standard ₹2,999 + ₹1,499/month; Gym Standard ₹6,999 + ₹3,499/month. Real estate: **no price is on the approved list I was given** (PLAN §2 lists ₹24,999 + ₹7,999, but treat it as unconfirmed), so offer real-estate agents the pilot only. **Fix needed:** PLAN §2 says the Starter pack includes a "WhatsApp chat link + QR poster". With WhatsApp not live, its contents must change to the website chat link + QR before anyone is shown it. | approved prices (brief); repo PLAN §2 |
| **7. Top 3 competitors (today)** | **AiSensy:** Basic ₹1,500/month, plus the AI Agent add-on at ₹1,350/month (1,000 AI messages), plus the chatbot-flows add-on at ₹2,500/month. Meta message fees are extra: marketing ₹1.09, utility and service ₹0.145, with 1,000 free service messages a month. (aisensy.com/pricing) · **V** (matches 11 Nov repo) | |
| | **Wati:** Growth **₹2,699/month billed quarterly** (includes 1 AI agent and 3 users); Pro ₹5,799; Business ₹16,799. (wati.io/pricing) · **V** (matches 11 Nov repo) | |
| | **Zylu** (salon suite with WhatsApp): its India search snippet shows "Standard ₹1,999/monthly, billed annually, ₹9,999 worth of WhatsApp API subscription included". Fetched from a non-Indian address, the same page shows Lite $19 / Grow $49 / Standard $69 / Premium $199 a month. (zylu.co/pricing) · INR figure **1 src** (snippet), USD figure V (own page + Capterra). MioSalon's page showed "49/month/outlet" today from a non-Indian address, with no currency symbol, against the INR 2,500 in the repo on 11 Nov, so MioSalon's INR price is **U** today. | |
| **8. Main risk** | **WhatsApp is not live, and the rivals are WhatsApp-native at similar or lower monthly prices** (AiSensy ₹1,500 + ₹1,350, Wati ₹2,699, Zylu ₹1,999 with WhatsApp API). A salon's customers message on WhatsApp. A website chat on salons that mostly have no website (91% nationally) has to bring its own traffic, through the QR card and a link in the Google profile. The pilot has to prove that bookings arrive through that link. Second risk (repo PLAN §1): founder time at 1 hour a day. | |

### b1 · First 10 pilot sign-ups (1 hour a day, legal in India)
1. **Day 1 (13 Dec), 20 min.** Reprint the A5 leave-behind (repo PLAN §4) so its QR code opens the **website-chat demo + pilot sign-up form**, with no WhatsApp wording. Add a consent tick box: "OK to follow up on WhatsApp/phone". That tick makes later messages opt-in.
2. **Day 1, 40 min.** Pick one cluster of 6–8 salons within about 1 km (SR Nagar/Ameerpet first, per PLAN). Use the repo's walking sheet. Add any salon seen on the street, because OSM lists few.
3. **Two walk-in blocks a week, 60 min each, 11:30 AM–1 PM** (quiet hours, per PLAN). Visit 4 salons per block and spend 10–12 minutes each. Ask the 3 questions from PLAN §4: messages after 9 PM, last Saturday's no-shows, who answers during a facial.
4. **Demo on the owner's own phone.** The owner types "repu haircut kavali" into the web chat, books a slot and receives the callback. If they agree, sign them up there and then. The pilot starts within 48 hours.
5. **Other days, 20 min.** Load each pilot's price list into the bot. Use a photo of the price board only with permission (PLAN demo flow).
6. **Follow-ups go only to owners who ticked consent:** at most 3 (days 2, 5, 10), and stop at "no". No cold calls, SMS or bulk WhatsApp (TRAI and the WhatsApp opt-in rule).
7. **Day 7 of each pilot:** send the owner a one-line count (chats answered, slots booked, callbacks). Ask for one referral to a nearby salon. The PLAN's referral offer is one month free for both sides, but that only applies after a paid conversion.
8. **Week 2.** Open a second cluster (KPHB or Dilsukhnagar) and repeat steps 3–7.
9. **Week 3 (around 27 Dec): gyms.** Use the same flow at 4 gyms per block, aimed at the January joining rush. **Conflict:** PLAN §4 opens the gym setup only after 3 paying salons have been live for 30 days. Ask Akhil whether pilots count toward that gate before visiting gyms.
10. **Real estate: no outreach yet.** Attend one HRA event or expo as a visitor and collect business cards with consent. Do not email or message the TGRERA register in bulk. That would be unsolicited, and no real-estate price is approved.

Arithmetic, not data: 2 blocks × 4 visits = 8 visits a week. Ten sign-ups therefore need a visit-to-pilot rate of about 30% over about 4 weeks. There is **no market data** on that rate. The repo PLAN assumes 8 visits → 3 demos a week.

### b1 sources (all fetched 10 Dec 2026 unless marked)
- https://poidata.io/report/beauty-salon/india
- https://poidata.io/report/hair-salon/india
- https://poidata.io/report/gym/india
- https://poidata.io/report/real-estate-agency/india
- https://ezist.net/best-equipment-maintenance-app-for-gyms-fitness-centers-in-hyderabad-india-a-practical-guide-for-gym-owners/
- https://rera.telangana.gov.in/ (live counters)
- https://telanganatoday.com/rera-project-registrations-jump-58-per-cent-in-two-years (May 2021)
- https://telanganatoday.com/telangana-free-power-scheme-gets-good-response (July 2021)
- https://irecindia.com/about-hra
- Search snippets only: instagram.com/gymownerscommunity; facebook.com/groups/420892414760981; facebook.com/groups/1710756759500694; NAR-India Facebook post
- https://aisensy.com/pricing
- https://www.wati.io/pricing/
- https://zylu.co/pricing/ (page plus INR search snippet); https://www.capterra.com/p/247991/Zylu/pricing/ (snippet)
- https://www.miosalon.com/pricing (no currency shown today)
- Repo: 01-botbhai/PLAN.md §2, §4; 00-hq/research/competitors-2026-11-11.md; 01-botbhai/docs/sales/README.md

---

## Sheet 2 · b3 Exam Kits (AP and Telangana state exams, teacher exams, bank and central exams; Telugu + English)

| Row | Finding | Source / label |
|---|---|---|
| **1. Who buys** | Adult aspirants (20–35) preparing on their own phone for TG/AP state exams, teacher exams (TET/DSC) and bank exams. Many already pay for content, from Sakshi's ₹534 course to Testbook at ₹799 a year. What they lack is a plan, a tracker and exam-date alerts. Second buyer: coaching institutes, at ₹99 a copy with a minimum of 30. Adults only, per DPDP (repo PLAN). | repo teardown §1, §6 |
| **2. How many (latest cycle found)** | **TG TET Jan 2026 cycle: 2,37,754 applications** (Papers 1 + 2). Mid-window count: 1,26,085 (24 Nov 2025). The TG TET Jan 2027 total is not published yet. Its exam runs **3–15 Jan 2027**. | collegedekho.com (2 Dec 2025) · 1 src for the total; hyderabadnewshunt.com mid-window figure is consistent; exam dates **V** (thehansindia.com 17 Nov 2026 + repo near-exams official notice) |
| | **AP TET 2025 phase 2: 2,58,638 applications** (by 23 Nov 2025). | collegedekho.com · 1 src |
| | **AP Mega DSC 2025: 5,77,675 applications from 3,36,305 candidates** for 16,347 posts. The AP DSC 2026 count is not found (2,721 posts notified, 5 Nov 2026). | deccanchronicle.com (6 Jun 2025) · 1 src; posts from careers360 snippet |
| | **TGPSC Group 2: 5,51,943 applications**, 783 posts (Feb 2023). About 2.58 lakh appeared in Dec 2024. | thehansindia.com + siasat.com (5,51,855) · **V** |
| | **APPSC Group 2 (2024): 4,83,525 enrolled**, 4,04,037 appeared, 899 posts. | education.sakshi.com + careers360.com · **V** |
| | **IBPS Clerk 2025: "more than 12,00,100"** applied (the same page also says 7,30,100, so it contradicts itself). | bankersadda.com · 1 src, internally inconsistent |
| **3. Where they are** | **YouTube is the big pool** (live subscriber counts, today): Adda247 Telugu **1.24M**; RamRamesh productions (AP TET/DSC/APPSC) **558K**; PRAVEEN SIR CLASSES **407K** (406K in a separate snippet, so V); Sandeep Sir English **217K**; Achievers (APPSC/TGPSC/TET/DSC) **210K**; Shyam Institute DSC **201K**; NextGen IAS (APPSC/TGPSC) **168K**; Ctet Telugu **138K**; Ramaiah Competitive Coaching **136K**; Telugu TET/CTET Classes **118K**; Harshith DSC **113K**; ACE Online APPSC/TGPSC (Telugu) **111K**; CivicCentre IAS **77.6K**; Vishnu IAS **55.9K**. | YouTube channel search via Firecrawl (scrapecreators) · 1 src each except Praveen Sir |
| | **Telegram (exact counts, today):** "All about TGPSC" **21,376** (a post reached 12.1K views per a t.me snippet); "TGPSC Talks" **14,107**; ACE Engineering Academy official **45,039**. TET/DSC teachers' own Telegram channels are tiny (236 and 9). | t.me via Firecrawl t-me provider · 1 src (exact) |
| | **Reddit:** no TG or AP exam subreddit found. Only scattered posts (r/SahiSarkariJobs, r/Ni_Bondha). | Firecrawl search · not a channel |
| **4. First channel + why** | **Admin-approved posts in the 2 TGPSC Telegram channels, plus a time-boxed TG TET push.** Why: (a) they are the only channels with exact, live, mid-sized audiences (21,376 + 14,107) and public per-post views (~12K). (b) The admins are publicly listed in the channel descriptions, so one polite partnership note is not cold calling or SMS. (c) A free tracker costs the admin's audience nothing. (d) The TG TET exam window (3–15 Jan 2027) is the nearest dated event with 2.37 lakh applicants last cycle. YouTube holds 10–50× more people, but reaching it means a creator collaboration (a 1M-subscriber channel will not post for free) or our own Shorts, which build slowly. Use YouTube second, through the institute offer (row 5). | rows 2–3 |
| **5. Offer + approved price** | **13 Dec:** free study tracker (20 exams), Telugu + English, with exam-date alerts. **Paid, once Razorpay pages exist** (email delivery): single kit ₹199; all-kits bundle ₹499; institutes ₹99/copy, minimum 30 (so ₹2,970 minimum per order). One payment, no expiry. | approved prices (brief) |
| **7. Top 3 competitors (today)** | **Testbook Pass ₹799/year** (33% off), 1.5 lakh+ mocks, multilingual. (testbook.com/pass) · **V** (repo teardown 4 Dec also ₹799) | |
| | **Sakshi Education TGPSC Group-II Telugu Medium: ₹534 all-in**, 2,500+ video lessons, 2 tests, 1-year validity. (onlineclasses.sakshieducation.com/courses/808920) · **V** (repo 4 Dec also ₹534) | |
| | **Adda247 Telugu APPSC Group 2 live classes: ₹2,388.8 (20% off ₹2,986)**; the "Vijetha 2.0" batch is listed at ₹2,874. (adda247.com/appsc-group-2/live-classes-kit and product page 115539) · 1 src (search snippets of its own pages; the repo saw ₹2,299 on 4 Dec, so the price moved) | |
| **8. Main risk** | **Willingness to pay for a tracker alone has no direct data** (repo teardown §9). A full Telugu video course costs ₹534 and the free tracker may satisfy most users, so conversion from free to ₹199 is untested. Timing risk: TGPSC Group notifications are not out (repo near-exams, 4 Dec), so the biggest Telugu pool (4.8–5.5 lakh per Group exam) has no live exam date to sell against this month. | |

### b3 · First 10 customers (1 hour a day, legal in India)
1. **13 Dec (live day).** Put a **TG TET Jan 2027 countdown + 20-day revision plan** on the free tracker's front page. The exam is 3–15 Jan, verified above. Collect email with consent; this is the address the paid kit is delivered to.
2. **13–14 Dec, 15 min.** Send one note each to the listed admins of "All about TGPSC" (21,376) and "TGPSC Talks" (14,107). Offer the free tracker to their members. Disclose "I made this" and include no paid link. Respect any refusal. Do not post in channels or groups without the admin's yes (repo PLAN §4 rule).
3. **Daily, 20 min.** Post one useful item in our own Telegram channel: a countdown, today's topic, or official date changes from `dates.json`. Link every date to the official site (repo rule).
4. **15–20 Dec.** Batch 3 faceless 25-second YouTube Shorts in one session (repo PLAN §4): "TG TET last 20 days: what to revise today", in Telugu, with the free tracker link in the description.
5. **Institutes (from week 2).** Email the 3–5 Telugu coaching channels that publish a business email (for example Shyam Institute DSC 201K, Achievers 210K, Vishnu IAS 55.9K) with the institute offer: ₹99/copy, minimum 30, white-label tracker for their students. This is one B2B email each, with no calls or SMS. One yes is 30 copies.
6. **When Razorpay pages go live.** Email consenting tracker users once: "full kit ₹199, one payment, no expiry". Send no second blast to non-openers.
7. **Referral.** The kits PLAN has a "referred by" field on the payment page, at 30% commission for admins and creators. Offer it to the 2 Telegram admins from step 2.
8. **After TG TET (from 16 Jan).** Switch the front page to the next dated exams in `dates.json`: APPSC Group 1 prelims (24 Jan 2027) and AP police constable (31 Jan 2027). Both are marked **unverified** in the repo's near-exams file (4 Dec); re-check them on official pages first.
9. **Weekly, 10 min.** Count tracker sign-ups by source (Telegram, Shorts, institute) and drop the weakest channel after 2 weeks.
10. **Never** claim ranks or selection. Never buy student lists or scrape Telegram members. Use WhatsApp only for opt-in users, and only once it is live.

Arithmetic, not data: 10 paid customers = 10 single kits (₹1,990), or one institute order of 30 copies (₹2,970). No conversion rate from free tracker to paid kit is known.

### b3 sources (all fetched 10 Dec 2026 unless marked)
- https://www.collegedekho.com/amp/news/over-237-lakh-candidates-register-for-tg-tet-january-2026-74824
- https://hyderabadnewshunt.com/tg-tet-2026-application-count-correction-window
- https://www.thehansindia.com/telangana/tg-tet-for-january-2027-applications-open-1142938
- https://www.collegedekho.com/news/over-258-lakh-candidates-register-for-ap-tet-2025-phase-2-65-female-applicants-74501
- https://www.deccanchronicle.com/southern-states/andhra-pradesh/mega-dsc-2025-exams-from-june-6-to-30-at-137-centres-across-ap-1883621
- https://thehansindia.com/telangana/tough-competition-in-group-ii-recruitment-551943-apply-for-783-posts-783308
- https://www.siasat.com/telangana-nearly-50-pc-of-tgpsc-group-2-aspirants-skip-exam-3148810/amp
- https://education.sakshi.com/en/appsc/education-news/483525-appsc-group-2-applications-received-147852
- https://news.careers360.com/appsc-group-2-prelims-result-2024-out-92250-candidates-qualify-for-mains
- https://www.bankersadda.com/730100-candidates-have-applied-for-ibps-clerk-2025
- Telegram (t-me provider): t.me/tgpsc_groups1234, t.me/SWTL_GROUP1, t.me/aceacademyindia_official, t.me/imrantetdscclasses, t.me/mvrdsconlineclass
- YouTube channel search (scrapecreators provider, queries "TGPSC Group 2 Telugu", "Praveen Sir Classes", "AP DSC TET Telugu"); https://www.youtube.com/@praveensir/videos (snippet: 406K)
- https://testbook.com/pass
- https://onlineclasses.sakshieducation.com/courses/808920
- Snippets of https://www.adda247.com/appsc-group-2/live-classes-kit and adda247.com/product-onlineliveclasses/115539
- Repo: 03-kits/PLAN.md §2–4; research/a151-exam-market.md; market-teardown-2026-12-04.md; near-exams-2026-12-04.md
