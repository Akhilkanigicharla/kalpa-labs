# Every resource Sir shared, and how far Kalpa applies it (22 Dec 2026)

**Method.** Read every reel, video and repo note in `00-hq/research/` (reel*, reels*, videos-*, REPO-INTEGRATION, a276,
skill packs, YouTube tools, Google tools, 39 tricks, token savers), the trading reel notes in `07-trading/research/`, the
checklists in `00-hq/design/` and `00-hq/PROJECT-DOCS.md`, the four files in the project's `standards/` folder, the
audits in `00-hq/audit/`, and the task working notes (grep only). Each verdict was matched to its roadmap item
(`[x]` done, `[~]` started, `[ ]` open, `[!]` decided against) and one claim per note was spot-checked in the repo
(the file, workflow or rule it names exists). Three checkers were run read-only on 22 Dec: `launch20.py` (38 pages,
559 pass, 20 warn, 0 fail), `eng_check.py hq` (80 pass, 5 warn, 0 fail) and `polishcheck.mjs` (clean).
**Status words:** Full = in use or done with proof; Part = adopted but a named piece is missing; None = said "adopt"
or "do" but nothing exists yet; Rejected (reason) = turned down on purpose (licence, cost, risk, rules), which counts as
applied correctly. Stars and dates are as the notes recorded them. Date of this inventory: 22 Dec 2026.

**Counts.** A standards (22): 10 Full, 12 Part. B reels and videos (48 rows, repeats merged): 22 Full, 24 Part, 1 None,
1 Rejected. C repos and tools (91 rows, rejected ones grouped by reason): 48 Full, 14 Part, 10 None, 19 Rejected.
Most Part rows miss one named step, usually a trial never run or a step only Sir can do (an account, a laptop setting).

## A. Standards and checklists

| Standard (source reel) | Shared | Lives in | Status | Gap | Evidence |
|---|---|---|---|---|---|
| 20 SaaS UX patterns (Sohail Jafri) | 8 Nov | `00-hq/design/UX-PATTERNS.md` + 13 per-UI `ux-check.md` | Part | No ux-check for Map Story or Telugu Deals; one open ❌ (QR bulk actions, deferred) | `08-microapps/map-story/` has no `design/` |
| 20 Laws of UX (Charles Liu) | 26 Nov | UX-PATTERNS.md law table + `test_ux_laws.py` (A342) | Part | Template only; no product has filled the per-UI law check | grep "Law" in every ux-check.md: 0 hits |
| 20 SEO checks (Josh Hoeg) + row 21 favicon | 9 Nov | `00-hq/design/SEO-CHECKS.md`, `site/tests/test_seo.py`, 8 seo-check.md | Part | Row 19 Search Console still missing (C66); real PageSpeed number after deploy | `00-hq/design/seo-check-site.md` row 19 |
| ~107 engineering items ("Who's gonna tell vibe coders") | 12 Nov | `ENGINEERING-CHECKS.md` + `eng_check.py` in CI | Part | Machine rows pass; 8 rows "later", 4 "check", several manual per world | status column count, 22 Dec |
| 20 vibe-coded tells (Oct reel) | Oct | `00-hq/design/vibecheck.mjs` + tests | Full | – | `vibecheck.test.mjs` in quality.yml |
| 20 login mistakes (design_with_vinod) | 13 Nov | eng_check rules AUTH-TOKEN-STORAGE, JWT-*, USER-ENUM, DEFAULT-CREDS | Full | Two manual rows (email change, old sessions) wait until logins exist | `00-hq/tools/eng_check.py` |
| 20 scale checks (design_with_vinod) | 20 Nov | ENGINEERING-CHECKS rows 108-113 (A295) | Full | – | eng_check 111-113 machine rules |
| 15 system design concepts (Curious Coder) | 10 Dec | `00-hq/quality/ENGINEERING-CHECKLIST.md` §9 (A474) | Full | – | A474 [x] |
| Hacker's 14 tests | 12 Dec | `00-hq/audit/hacker-checklist-2026-12-12.md` | Part | Five "open" n8n/router items (dashboard webhook, unsigned feedback webhook, chat rate limit, router admin login, unescaped lead alert) not seen fixed | audit table, column "Agents / n8n" |
| 10 ways a normal user breaks an app | 17 Dec | ENGINEERING-CHECKS rows 114-119 | Part | Row 117 still "manual"; kit webhook and auto-delivery code exist but stay off until KIT_LINKS and the mailer are set | `site/netlify/functions/_kits/deliver.mjs` |
| 19 SaaS security holes | 17 Dec | rows 120-123 + mapping section | Full | Row 122 bot check is manual per form (honeypot on home and Map Story) | `00-hq/site/index.html` |
| 17 design polish tips (Charles Liu) | 17 Dec | `DESIGN-POLISH.md` + `polishcheck.mjs` | Part | Machine rows clean; the manual rows were never written under "Design polish" in any ux-check | grep "polish" in ux-check files: 0 |
| 15 project docs (anurag.builds) | 17 Dec | `00-hq/PROJECT-DOCS.md` + `test_project_docs.py` | Full | – | DECISIONS, FLOW, BUGS, MODELS, MENTAL-MODEL, DEPENDENCIES exist |
| 20 pen-test attacks (Braxton Bruzzy) | 18 Dec (again 22 Dec) | rows 124-143, `standards/pentest-20`, `tools/redos/` | Full | Rows 127, 132, 143 are manual | eng_check hq: 0 FAIL |
| 14 quant terms (Facebook reel) | 18 Dec | `07-trading/research/reel-quant-checklist-2026-12-18.md` (A498) | Full | – | A498 [x] |
| 20 trading mistakes (QuantFinance AI) | 19 Dec (again 22 Dec) | `standards/trading-quant-mistakes-20`, trials.csv, rails tests | Full | – | `07-trading/research/reel-quant-mistakes-2026-12-19.md` |
| Launch-exposure 20 (Numa) | 19 Dec | `LAUNCH-20.md` + `launch20.py` in CI | Part | 20 WARN: no cookie-policy link on home + 7 pages; no "full price" line on 3 selling pages; 3 pages lack privacy/terms links | `launch20.py` run 22 Dec |
| 10 things to tell Claude before you ship | 19 Dec | row mapping + `py_dep_audit.py` (A504) | Part | Pillow/torch allow-list expires 31 Jan 2027 (A505); voice server key compare and WebSocket client check | A505 [ ] |
| 10 things before you hand over a site | 19 Dec | SEO row 21, `01-botbhai/docs/ADDONS.md` | Part | Search Console still his step; monthly care plan only an idea | `reel-site-handover-2026-12-19.md` |
| 16-step anti-clone checklist (Spillin AI) | 20 Dec | `standards/anti-clone-16`, rows 144-145 | Part | Terms anti-copy clause A521 open; clone test (row 145) never run on a product | A521 [ ], row 145 "manual" |
| "Run this before deploying" sk- key search (Zach McGriff) | 22 Dec | eng_check key pattern + `site/tests/pentest_live.py` (A523) | Full | – | A523 [x] |
| Pro design pass (his 18 Dec ask) | 18 Dec | `PRO-PASS-2026-12-18.md` | Part | Rules and checks in place; no after-shots of the 40 pages found on main to prove the pass | pay trust line in `_kits/pay-core.mjs` |

## B. Reels, videos and screenshots (by date)

| Date | Reel / video and what it showed | Resources in it | Status | Gap |
|---|---|---|---|---|
| 15 Oct | Valeri Sabev "5 GitHub repos" (YouTube) | Superpowers, Taskmaster, Awesome GPT Image 2, Awesome Agents, I Have ADHD | Full | – |
| 15 Oct | Nate Herk "Reverse Engineer Anything" | morluto/rea | Rejected (his skip; local MCP, safety check) | – |
| 16-18 Oct | SSRR Rise "Smart AI routing with n8n & Jev" | Jev decision model | Part | Router workflow built as draft, never switched on |
| 19 Oct | Vivek Gupta voice agent; Nafis Faysal ECC; meghana.ai launch-your-agent | pipecat, livekit, ECC + AgentShield, launch-your-agent | Part | Pipecat 1.13 in tests; live call test waits on demo SIM (C14) |
| 22 Oct | Batch: Vishnu.ai, Sanskar, Nivedan, Skool, Taskmaster, Grok BA, restructureai, buildwithai, Cindy | security-audit, anatomy, Agent-Reach, Cal.com, Chatwoot, youtube-agent… | Full | – |
| 22 Oct | Pasted "10 AI skills" list | Agent Skills, Karpathy, mattpocock, Taste, UI UX Pro Max, Graphify, Caveman, Ponytail | Part | Caveman token trial A83 never run |
| 22 Oct | His 7 add-on questions (A77) | memory add-ons, OpenViking, security skills | Full | – |
| 25-30 Oct | 31 projects in screenshots (HeyGem to Hallmark) | HyperFrames, MoneyPrinterTurbo, Roast Room, agency-agents, Postiz, gstack, claude-seo… | Part | MoneyPrinterTurbo shorts A123 open; "10 content tools" check not traced to a result |
| 31 Oct | "Add every repo I gave" | REPO-INTEGRATION.md table | Part | Rows marked planned/checking (timesfm A149, open-seo) never closed |
| 6 Nov | Google free tools ask | Gemini API, Stitch, Pomelli, NotebookLM, Opal | Full | Pomelli left for after site v7 (optional) |
| 7 Nov | "Zero dollar startup guide" | Loot Drop, Fix My Itch (A176) | Full | – |
| 7 Nov | 4 videos (Outskill, Nate Herk n8n, Zoho, Agent Router) | free models, AgentRouter | Full | – |
| 7 Nov | 7 videos (Auto Harness, Nate Herk 6 repos, Herdr, cli-printing-press, Hermes) | agent-skills, scroll-craft, expo/skills | Full | – |
| 7 Nov | AutoHarness / Hermes memory / OmniRoute ask | A170-A172 | Part | AutoHarness A170 still [~] |
| 7 Nov | AI Pathways "100,000 price action strategies" | funnel method for b7 | Full | – |
| 8 Nov | Mark Kashef uncensored AI; 100x Engineers 7 advisors | Nuclei, llm-council idea | Full | – |
| 8 Nov | Kulwant Nagi free custom email | mailflare / email routing | None | No business address on our own domain yet |
| 8-9 Nov | Scrapling, Nate Herk mods, SFX reels, skills reels | Scrapling, merge=union, Openverse, earshot, marketingskills, last30days | Full | – |
| 9 Nov | 30 GitHub screenshots | codebase-memory, Graft, Manim, ExifCleaner, paperclip, unsloth, Invoice Builder… | Full | – |
| 11 Nov | 4 shorts + one MCP link | Context7, VibeSec, octabroker | Part | Context7/VibeSec trial A195 [~] needs a laptop session |
| 11 Nov | 20 screenshots | public-apis, TruffleHog, ai-employees, Switch, claude-mem… | Full | – |
| 11 Nov | 8 reels "use it everywhere" | byoc, sure, documenso, line-art-animation, Clinic Map, atlas-gic | Part | Documenso "adopt" never set up; byoc "later" |
| 12 Nov | 5 reels "implement all" | Cloudflare free stack, Descript, github1s, vibe-coder checklist | Full | – |
| 12 Nov | LuxAlgo EMA video | SMA/EMA crossover test | Full | – |
| 13 Nov | 34 screenshots + 8 more | login rules, fundamentals.py, make-interfaces-feel-better, trading repos, TradingAgents | Part | Follow-ups K037-K041 not on roadmap; QR security audit A254 open |
| 13 Nov | 5 trading videos (Kronos etc.) | Kronos, tradingview-mcp | Full | – |
| 14 Nov | 4 videos (Revelio, GitHub RDP, Corey Ganim, day trader) | A276 five repos as services | Part | Revelio strategy needs its rules; A276 offers await his prices |
| 20 Nov | 20 screenshots | phone-harness, Momentum 30/20, SignuDoc, 22 launch sites, Karpathy, Jane Street tutor | Part | Launch sites: copy written, none submitted; SignuDoc not hosted |
| 26 Nov | 11 reels | Understand Anything, AutoClip, Laws of UX, freellmapi, claude-video | Part | freellmapi internal router A343 open |
| 4 Dec | Nate Herk "39 Claude Code tricks" | deny rules, edit hook | Full | – |
| 4 Dec | Reel tools (Mercury, Hyperswitch, BLA, AutoClip…) | 11 tools | Full | – |
| 4 Dec | Nod (n8n Labs) | always-on agent box | Part | A374 [~]; Oracle A1 box (C109) is his laptop step |
| 7 Dec | 8 trading reel screenshots | CRT, D-shape breakout (A437) | Full | – |
| 10 Dec | ego-lite; "20 Claude repos"; Order Block Terminal; 15 system design | cookbooks, OpenHands, tredye-noti | Part | A473 unticked (webhook built, delivery off), A475 OpenHands, A476 OB test open |
| 11 Dec | Jens Heitmann "four horsemen" | gstack, pstack, Karpathy, mattpocock | Part | gstack guard hook trial A484 open |
| 12 Dec | Hardik Agarwal "Harvey" | Sellbird (now AGPL) | Part | Outreach pre-send gate A487 open |
| 12 Dec | Hacker checklist screenshot | 14 tests | Part | see Section A |
| 17 Dec | Re-check of reel repos + solo tools + MT5 build 6380 | OpenJarvis, n8n, Supabase, Vercel, Stripe, Resend, PostHog | Full | – |
| 17 Dec | 4 checklist reels | normal users, 19 holes, 17 polish, 15 docs | Part | see Section A |
| 17 Dec | SpikeCharting harmonics; reel OTE trade; patterns + OB | gold filters T0040-T0048 | Full | – |
| 18 Dec | Pen-test 20; icm-architect screenshot; quant formulas plugin; 14 quant terms; LuxAlgo liquidity; options quiz | 20 attacks, ICM, quant plugin | Full | – |
| 19 Dec | AI Boost Lab "3 design skills" | unslop, logo-design, pixelfx | Part | Logo check of our marks A509 open |
| 19 Dec | hayder "5 design plugins" | awesome-design-md, Impeccable, Taste, web guidelines, Playwright MCP | Part | Impeccable detector in CI waits on his yes |
| 19 Dec | Ship prompts; site handover; launch-exposure; trading mistakes | 4 checklists | Part | see Section A |
| 19 Dec | Sniper entry, sniper + OB, VWAP drift | A502, A503, VWAP port | Full | – |
| 20-21 Dec | Anti-clone 16; "Top 10 AI skills"; "city of AI agents" | frontend-slides, agent-browser, pixel2motion | Part | Skills trial A522 open; terms clause A521 open |
| 22 Dec | Zach McGriff "run this before deploying"; Jens Heitmann "4 repos" | sk- key search, Strix, LLM Wiki | Part | Strix trial A524 open |
| 22 Dec | Two sets of 4 screenshots (re-check + new) | govt job alerts, Telegram Serverless, Oracle, Ruflo | Part | Job-alert bot built in draft PR 154; needs his public channel and go |

## C. Repos and tools

| Name | Licence | Verdict | Status | Gap |
|---|---|---|---|---|
| obra/superpowers | MIT | adopt | Full | – |
| I Have ADHD → short-answers skill | MIT | adapt | Full | – |
| Awesome GPT Image 2 | MIT | idea | Full | – |
| claude-task-master | MIT + Commons Clause | rebuilt as `tasks.js` | Rejected (Commons Clause) | – |
| pipecat-ai/pipecat | BSD-2 | adopt | Part | Voice server not deployed; live call test pending |
| livekit/agents | Apache-2.0 + model licence | learn | Full | – |
| affaan-m/ECC + AgentShield | MIT | 13 skills + Action | Full | – |
| anthropics/launch-your-agent | Apache-2.0 | learn method | Full | – |
| cloudflare/security-audit-skill | MIT | adopt | Part | Run on Kalpa QR before go-live (A254) open |
| wheresryan22/anatomy | MIT | vendor | Full | – |
| jakeschincariol/youtube-agent-skill | MIT | vendor | Full | – |
| heygen-com/hyperframes | Apache-2.0 | adopt | Full | `social-videos.yml` |
| harry0703/MoneyPrinterTurbo | MIT | adopt (A123) | None | Shorts maker never built |
| Kokoro TTS | Apache-2.0 | adopt (A98) | Full | – |
| tashfeenahmed/freellmapi | MIT | router + internal use | Part | Router runs; internal delegation A343 open |
| piratuks/invoice-builder | MIT | learn (A121) | Full | – |
| trycompai/crm | MIT | lease pattern (A125) | Full | – |
| nateherkai/roast-room | MIT | council (A128) | Full | – |
| msitarzewski/agency-agents | MIT | 12 playbooks | Full | – |
| ripienaar/free-for-dev | no licence | link only | Full | – |
| mmccaff/PlacesToPostYourStartup | CC0 | copied | Part | Places picked; nothing posted yet |
| garrytan/gstack | MIT | review + office-hours | Part | Guard hook trial A484 open |
| cursor/plugins pstack | MIT (folder) | 2 skills | Full | – |
| AgriciDaniel/claude-seo | MIT | audit + salon add-on (A126) | Full | – |
| MadsLorentzen/ai-job-search | MIT | 2 skills (A140) | Part | Job-Ready Kit A140 [~] |
| Nutlope/hallmark | MIT | design skill | Full | – |
| blader/humanizer | MIT | pinned older version | Full | – |
| codex-first-customer-finder skill | MIT | adopt | Full | – |
| bradautomates/claude-video | MIT | video-watch skill | Full | – |
| mattpocock/skills | MIT | grill-me, grilling | Full | – |
| Karpathy skills (multica-ai) | no licence file | own-words rules (A300) | Full | – |
| safishamsi/graphify | Apache-2.0 | tried (A82) | Full | – |
| JuliusBrussee/caveman | Apache-2.0 | trial (A83) | None | Token trial never run |
| Taste Skill, UI UX Pro Max | MIT | skip (own design system) | Rejected (clashes with rule 6) | – |
| NanoNets/Graft | MIT | first code lookup (A200) | Full | – |
| DeusData/codebase-memory-mcp | MIT | measured | Rejected (could not measure; Graft won) | – |
| Understand Anything | MIT | measured (A341) | Rejected (token cost) | – |
| ManimCommunity/manim | MIT | reels (A201) | Full | – |
| ExifCleaner idea | MIT | own code (A199) | Full | – |
| Openverse API | MIT code | CC0 sounds/images | Full | – |
| Leonxlnx/earshot | MIT | sound effects | Full | – |
| coreyhaines31/marketingskills | MIT | marketing-psychology | Full | – |
| mvanhorn/last30days-skill | MIT | topic research (A197) | Full | – |
| projectdiscovery/nuclei | MIT | own sites only (A179) | Full | – |
| D4Vinci/Scrapling | BSD-3 | plain fetcher only | Full | Stealth mode banned |
| Loot Drop, Fix My Itch | free sites | demand checks (A176) | Full | – |
| documenso/documenso | AGPL-3.0 (hosted free plan) | adopt for agreements | None | No account or template set up |
| NYLLON SignuDoc | MIT | A298 | Part | Vercel Hobby not allowed for business; no host picked |
| ajayvarmaramineni/byoc | Apache-2.0 | adopt later | None | No product stores customer files yet |
| jdhruv14/line-art-animation | MIT | skill | Full | – |
| atlas-gic | MIT | learn | Full | – |
| ShawnPana/phone-harness | MIT | A296 | Full | – |
| janestreet/agent_skills tutor | MIT | A301 | Full | – |
| 22 launch directories | various | A299 listing copy | Part | Nothing submitted (needs accounts) |
| Momentum 30/20 | idea | tested (A297) | Full | – |
| google-research/timesfm | Apache-2.0 | planned (A149) | None | Never tried |
| tradingagents, Kronos | MIT/various | research workflows | Full | – |
| freqtrade, backtesting.py, vectorbt, Lean, nautilus | GPL/AGPL/CC/LGPL | reference | Rejected (licence: internal only) | – |
| anthropics/claude-cookbooks, quickstarts | MIT | reference | Full | – |
| punkpeye/awesome-mcp-servers | MIT | 2nd tool list | Full | – |
| OpenHands/OpenHands | MIT | free-model trial (A475) | None | Trial not run |
| musistudio/claude-code-router | MIT | idea kept | Rejected (own router does it) | – |
| ethanplusai/sellbird (Harvey) | AGPL-3.0 | idea only (A487) | Part | Pre-send gate not built |
| VoltAgent/awesome-design-md | MIT | format only | Full | `00-hq/design/DESIGN.md` |
| vercel-labs/web-interface-guidelines | MIT | skill (A510) | Full | – |
| pbakaus/impeccable | Apache-2.0 | detector in CI | Part | Waits on his yes |
| microsoft/playwright-mcp | Apache-2.0 | in use | Full | – |
| heydamir/unslop | CC-BY-4.0 | in use | Full | Newer upstream fixes not pulled |
| kaankiziltug/logo-design-skill | MIT (logos excluded) | skill (A508) | Part | Our marks not checked yet (A509) |
| patch-gg/pixelfx | MIT | skip | Rejected (no pixel-art product) | – |
| zarazhangrui/frontend-slides | MIT | sales decks (A522) | None | Not vendored |
| vercel-labs/agent-browser | Apache-2.0 | token trial (A522) | None | Not tried |
| nolangz/pixel2motion | MIT | logo motion (A522) | None | Not vendored |
| usestrix/strix | Apache-2.0 | AI pen test trial (A524) | None | Workflow not added |
| pip-audit | Apache-2.0 | Python audit (A504) | Full | Allow-list ends 31 Jan (A505) |
| steipete/agent-scripts | MIT | own `test_skills.py` | Full | – |
| icm-architect | MIT | not adopted | Rejected (no measured gain) | – |
| n8n Labs Nod | open source preview | trial (A374) | Part | Separate Oracle box not made |
| Govt job-alert bot (A525) | own code | built in draft PR | Part | Needs channel, secret and go |
| HeyGem | custom licence | skip | Rejected (commercial cap) | – |
| Cap, OpenMontage, Postiz, openproject, httpSMS, learnharness, App Privacy Policy Generator | AGPL/GPL | reference or unmodified only | Rejected (copyleft for sold products) | Postiz kept as "later" service |
| OpenWA, httpSMS for customers, Agent-Reach, ego-lite, mcp-installer, NotebookLM skill, cli-printing-press, gosom maps scraper | various | never | Rejected (unofficial APIs, logins, scraping) | – |
| Orca, Cindy, Herdr, OpenJarvis, Continue, Cline, Aider, open-interpreter, mcpb, OpenWhispr, Worktrunk | various | desktop tools | Rejected (nothing on his PC) | – |
| claude-mem, mem0/Zep/Letta, Hermes memory, OmniRoute | various | third-party memory/router | Rejected (rule 12 / free tiers too small) | – |
| Switch, vectorbt, claude-task-master | Commons Clause | internal only | Rejected (cannot sell) | – |
| AgentRouter, octabroker MCP, GitHub RDP | services | avoid | Rejected (scam list, RBI alert list, GitHub terms) | – |
| Coolify, Chatwoot, Cal.com, lobehub, WeKnora, Dify, paperless-ngx (self-host) | various | need paid servers | Rejected (cost) | Dify/paperless kept as client-install offers (A276) |
| Vercel Hobby, Stripe, Framer free, Descript free | services | skip | Rejected (non-commercial terms, India invite-only, limits) | – |
| ScrapeGraphAI, Agent Reach public reads | MIT | measured | Rejected (cost, slower) | – |
| LFM2.5 | LFM licence (<$10M) | wait | Rejected (no free endpoint yet) | Re-read licence if revenue grows |
| tredye-noti app | unclear | idea only (A476) | Part | OB break-of-structure test open |

## D. Top 15 gaps worth closing

Ranked by customer and sales impact first, then safety, then cost savings. Size: S = under a day, M = a few days, L = a week or more.

| # | Gap | Hits | Size |
|---|---|---|---|
| 1 | Clear the 20 launch-20 warnings: cookie-policy link on home and Map Story pages, "price shown is the full price" line on BotBhai add-ons and TG TET notes, privacy/terms links on 3 pages | HQ site, Map Story, kits, BotBhai, Jyotish, PinVeil | S |
| 2 | Switch on automatic kit delivery (code built: webhook + `deliver.mjs`); needs the kit links and mailer settings (his laptop step), then tick A473 and row 117 | b3 kits | S |
| 3 | Write the 20-pattern UX check for Map Story (about to sell) and Telugu Deals before more sales go through them | b8 Map Story, b5 Deals, all | S |
| 4 | Submit the 22 launch directories already written up (A299); marketing agents need an account owner to post | b4 Tab Lifeboat, micro-apps | M |
| 5 | Verify the site in Search Console and submit the sitemap (SEO row 19, C66, his laptop step) | every public page | S |
| 6 | Put the govt job-alert Telegram bot live as a free funnel for exam kits (draft PR 154) | b3 kits | S |
| 7 | Pick and set up one e-sign route for client agreements (Documenso hosted free plan or SignuDoc on an allowed host) | b1 BotBhai, glow-up, b6 consulting | M |
| 8 | Run the clone test (row 145) on each paid product before its Depth tick | kits, apps, Tab Lifeboat, Map Story | M |
| 9 | Add the anti-copy and anti-scraping clause to the Terms (A521) | all legal pages | S |
| 10 | Record the 20 Laws of UX and the manual design-polish rows for every customer UI | all customer UIs | M |
| 11 | Re-check and close the five open hacker-test items in n8n and the LLM router | HQ agents, n8n, router | M |
| 12 | Clear the Pillow/torch allow-list before 31 Jan 2027; constant-time key compare and signed client id on the voice server (A505) | b1 voice | S |
| 13 | Add the Strix AI pen test (A524) and the Impeccable design detector as report-only CI steps | HQ site, all UIs | S |
| 14 | Check Kalpa's own logos with logo-design (A509) and vendor frontend-slides for sales decks (A522) | brand, BotBhai and FinOps sales | S |
| 15 | Run the free-model offload trials that save Claude tokens: OpenHands (A475), freellmapi delegation (A343), agent-browser (A522), Caveman (A83), switch on the Jev router | HQ agents, every world | M |
