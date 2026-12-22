# Reel check 22 Dec 2026: four screenshots (A528)

Akhil sent four screenshots on 22 Dec 2026, 14:38 IST: "50 passive income ideas using AI" (Instagram, alimirza2k, 6 Dec),
`AienTech/dossier` (Instagram, aiwithbibek), supermemory "Company Brain" (Instagram, repopicks) and Fleetbase
(Instagram, githubprojects, 22 Nov). Research only. Nothing installed, copied or deployed. A new product needs Akhil's yes (VISION.md).

## 1. "50 passive income ideas using AI": proposals, not a standard

**The income figures on the card are not data.** The card gives a "$300-$8k/mo" range for every idea and names no source.
TrustMRR, which verifies revenue through Stripe, shows how far apart the claims and real results can be.
FindaJobBoard, a directory of niche job boards founded in Jan 2026, shows **$49 all-time revenue** (trustmrr.com/startup/findajobboard,
updated 17 Dec 2026). The best public job-board story found claims about $100K over four years, and that figure is self-reported
(Indie Hackers, 25 Aug 2026). Every money figure below is a claim unless it says verified.

### 1a. Ideas Kalpa already runs (nothing new to add)
| Card ideas | Kalpa world that already does it |
|---|---|
| 20 study guides, 21 online courses, 38 flashcard and quiz apps | b3 exam kits + kit tracker, TG TET notes (PR 146) |
| 26 Chrome extensions | b4 Tab Lifeboat, AI Chat Vault (PR 143) |
| 8 niche blogs, 19 affiliate review sites | b5 Telugu Deals (Amazon tag, Cuelinks) |
| 14 micro-SaaS tools | b8 micro-apps (QR, PinVeil, Map Story) |
| 37 astrology guides | b2 Kalpa Jyotish |
| 3 children's storybooks, 27 printable kids games | b2 Bhasha Kids + kids pack ($9.99, approved 12 Dec) |
| 10 custom GPTs, 11 prompt packs | agent team template (₹299/$9, approved 12 Dec) |
| 5 Notion, 16 Canva, 28 resume, 33 Excel, 7 planners, 32 wedding printables | same digital-download shelf as the template pack and Ledger Peaks |
| 1 faceless YouTube, 9 lo-fi music, 12/13 faceless TikTok, 34 podcast clips, 39 caption packs, 15 newsletters | the marketing swarm's channels, which promote Kalpa products and are not products of their own |

### 1b. New ideas, ranked on platform rules read today (22 Dec 2026)
| Rank | Idea (card #) | Fit with Kalpa | What the platform's own rules say | Verdict |
|---|---|---|---|---|
| 1 | **Telugu-state government job alerts board + Telegram bot** (40, 35) | Same people as b3 (TG/AP aspirants); feeds kit sales; Telegram and free hosting already run | The Indie Hackers job-board directory gets its traffic from a Telegram alert bot (about 6K members) and pages built from feeds, and it never scrapes. Ours would only read official notifications (TSPSC, APPSC, TSLPRB) | **Suggest as a b3 add-on**, not a new world. Crowded market, so its value is as a free funnel into the kits |
| 2 | **Telugu/Hindi kids picture and colouring books on Amazon KDP** (3, 13) | Reuses Bhasha Kids words once a native speaker checks them | KDP: books made by AI must be declared, even after heavy edits, and the seller stays responsible for the content (KDP help G200672390, read today). Cap of 3 new titles a day (Authors Guild, KDP-confirmed) | **Possible later**. Needs Akhil's KDP account and tax details on his laptop, and the native-speaker check first. No sales data |
| 3 | **Adobe Stock AI images or video** (6, 31) | Uses free image tools | Adobe Stock accepts generative AI if it's labelled "Created using generative AI tools", the seller holds the rights, and no artist, brand or real person is named (Adobe help, read today) | **Low**. Allowed, but the card gives no payout data and the market is flooded |
| 4 | **Etsy printables, wall art, stickers, patterns, recipe books** (18, 22, 24, 25, 29) | Uses design skills | Since 22 Oct 2026, Etsy bans AI-made patterns, recipes and instructions, needs one unedited photo of the real item, and needs AI disclosure (Digital Commerce 360, 26 Oct 2026; Etsy's own page refused this fetch). Etsy also charges a fee per listing | **Drop 25 and 29**, and give the rest a low score. Paid listings break the free-only rule |
| 5 | **AI music, sleep playlists, sound effects** (9, 23, 36) | None | Spotify removed "over 75 million spammy tracks" and is filtering mass uploads (Spotify newsroom, 25 Sep 2025) | **Drop** |
| 6 | **Faceless AI YouTube/TikTok as income channels** (1, 12, 13) | Only as marketing | YouTube does not pay "AI-generated content made with generic or unoriginal templates" and "channels where content feels interchangeable" (YouTube Partner Program policy, updated 15 Jul 2025, read today) | **Drop as income**. Marketing use stays with the swarm |
| 7 | **Paid Discord or community** (30) | Needs an audience Kalpa doesn't have yet | No data found | **Later**, after the b3 Telegram list grows |
| 8 | **Print-on-demand merch, AI audiobooks** (4, 17) | None | No free start that fits Kalpa's rules was found | **Drop for now** |

Should one of these become work? Only #1 is offered: a `[CEO]` question on whether Akhil wants a free TG/AP job-alert bot as a kit funnel.

## 2. `AienTech/dossier`: self-hosted job applications
- Repo page (copy of 3 Nov 2026): about 4.2k stars, 890 forks, 26 commits, **AGPL-3.0**. Built with Next.js 16, PostgreSQL + Prisma and Docker.
  It works with Ollama/LM Studio or hosted models. It writes resumes and cover letters only from the user's own profile facts, flags gaps,
  tracks applications on a board, and has an MCP connector that drafts but never sends.
- Licence: AGPL is "never copied into a sold product" under root CLAUDE.md rule 3. **Ideas only.**
- Fit: low. JobCard (b2) is parked and was about technicians' job cards, not job searching. No Kalpa world sells job search help.
- Ideas worth keeping: (a) "draft only from facts you gave, and list the gaps" is the same rule our kits and BotBhai already follow;
  (b) an MCP or agent connector that can draft but never send or delete is how Kalpa's agents already work, which this confirms. Nothing to build.

## 3. supermemory "Company Brain": for the agent-upgrade thread
- Repo `supermemoryai/company-brain`: **Apache-2.0**, about 1.1k stars, 42 commits (repo page). The screenshot's 739 stars is an older count.
  The hosted product closed and its code was opened (supermemory blog, 25 Sep 2026, updated 8 Oct 2026).
- What it needs: Cloudflare Workers (D1, KV, Durable Objects, Workers AI; the free plan "runs fine", and Workers Paid at $5/mo adds longer
  answers and a sandbox), a **Slack app**, a model key (Anthropic, OpenAI, Google, xAI or **OpenRouter**) and a
  **supermemory API key from supermemory's hosted service**. The repo doesn't document running the memory part yourself.
  Supermemory's free plan gives $5 of credit a month (pricing page). The page doesn't say whether a card is needed.
- Fit for Kalpa HQ: **not adopted.** It runs only in Slack, and Kalpa uses Telegram and GitHub. Its memory is a hosted outside service,
  and Kalpa's agent lessons are 718 lines of plain JSONL in git (`00-hq/agents/memory/`), which cost nothing and are easy to review.
- Two ideas the agent-upgrade work could test, each small and free:
  1. **One ID per memory, built from a hash of its content**, so the same lesson saved twice merges. Our `memory.store` appends every lesson, and `recall` skips only exact duplicates.
  2. **Each memory carries its source and a date, and recall is cut off by score**: Company Brain searches each container and keeps at most 40 hits above a
     0.3 relevance score. Our `memory.recall` ranks by shared rare words and takes the top 5 with any score above zero.
  Its other safety rules match ours: it only searches memory the asker may read, a person approves any write that matters,
  and it caps how often the bot speaks unasked.

## 4. Fleetbase: logistics operating system
- Repo `fleetbase/fleetbase` (copy of 26 Oct 2026): about 4.4k stars, 1.2k forks. **AGPL-3.0, with a paid commercial licence option** (FCL).
  It runs on PHP (FrankenPHP), MySQL and Redis, with React Native driver and customer apps. Modules: Fleet-Ops (dispatch, live tracking, routes),
  Storefront (multi-vendor shop), Ledger (invoices, wallets) and Pallet (warehouse, in development).
- Fit: **none today.** No Kalpa world delivers goods. BotBhai's salons, gyms and estate agents don't need dispatch. AGPL, so ideas only.
- Only idea noted: a photo taken at the doorstep as proof of delivery, in case a Telugu Deals or kit order ever ships something physical. Not needed now.

## Sources (read 22 Dec 2026 unless a page copy says otherwise)
- TrustMRR, FindaJobBoard: https://trustmrr.com/startup/findajobboard
- Indie Hackers, job-board directory at $100K: https://www.indiehackers.com/post/i-built-a-simple-directory-of-job-boards-4-years-ago-it-just-passed-100k-60da9ba8f2
- KDP content guidelines: https://kdp.amazon.com/help/topic/G200672390 · Authors Guild, 3 titles a day: https://authorsguild.org/news/amazon-adds-to-kdp-generative-ai-policy-caps-daily-self-publishing-uploads/
- YouTube Partner Program policies: https://support.google.com/youtube/answer/1311392
- Spotify AI protections: https://newsroom.spotify.com/2025-09-25/spotify-strengthens-ai-protections/
- Etsy AI rules, 22 Oct 2026: https://digitalcommerce360.com/2026/10/26/etsy-ai-policy (Etsy's own page https://www.etsy.com/legal/creativity refused this fetch)
- Adobe Stock generative AI guidelines: https://helpx.adobe.com/stock/contributor/submit-your-content/submit-generative-ai-content/generative-ai-content-guidelines.html
- Dossier: https://github.com/AienTech/dossier
- Company Brain: https://github.com/supermemoryai/company-brain · https://supermemory.ai/blog/open-sourcing-company-brain/ · https://supermemory.ai/pricing · walkthrough https://pyshine.com/Company-Brain-Team-Memory-Teammate-In-Slack-Source-Tour/
- Fleetbase: https://github.com/fleetbase/fleetbase
