# Every repo Akhil shared, and how it is used in Kalpa (31 Oct 2026)

Akhil, 31 Oct: "stop other work; the main task is to add every repo, AI agent or tool I gave to enhance Kalpa Labs." Each row says where it lives now. "Can't" rows are refused by law or platform rules (CLAUDE.md rules 2–4), never by preference.

| Repo / tool | Where it is used in Kalpa | Status |
|---|---|---|
| obra/superpowers | every Claude build session (`00-hq/vendor/superpowers`) | ✅ in use |
| Ponytail, i-have-adhd, ECC, launch-your-agent, security-audit, anatomy, youtube-agent-skill | vendored skills / rules (`00-hq/vendor`, `.claude/skills`) | ✅ in use |
| cloudflare/security-audit-skill | already installed since 18 Oct (`.claude/skills/security-audit`, identical to upstream on 31 Oct); runs before every go-live on our own code (BotBhai A131) | ✅ in use |
| Nutlope/hallmark | anti-AI-slop design skill, installed `.claude/skills/hallmark`; locked to the Kalpavruksha system; used on every new page (salon app A134, Telugu Deals pages) | 🔧 installed 31 Oct |
| MadsLorentzen/ai-job-search | CV / cover letter / interview method for the b3 Job-Ready Kit (A140); scrapers left out (LinkedIn ban) | 🔧 vendored 31 Oct |
| blader/humanizer | installed `.claude/skills/humanizer`; its 26 'signs of AI writing' go into every agent draft (runner.py) and Claude's copy work | ✅ in use (4 Nov) |
| Kappaemme-git/codex-first-customer-finder-skill | installed `.claude/skills/first-customer-finder`; method for finding first customers / design partners from public signals (C43 AI startups, BotBhai salons, JobCard technicians); agents use it via the K022 task | ✅ in use (6 Nov) |
| bradautomates/claude-video | installed `.claude/skills/video-watch`; only for video files Akhil attaches (no Instagram/YouTube downloads) | 🔧 installed (6 Nov) |
| google-research/timesfm | Google's time-series forecasting model (Apache-2.0, licence to re-check when used). Planned for Ledger Peaks AI-spend forecasts and Trading Lab paper study (A149); runs on GitHub Actions CPU | 📚 planned |
| strelov1/freehire | MIT; IT job postings from companies' own public career pages. Reference for the Job-Ready Kit: point graduates to freehire.me instead of copying 169 MB; no scraping by us | 📚 reference |
| Google Labs: Stitch, Opal, Pomelli, Antigravity, Mixboard | products, not repos. 'Free' and India availability UNVERIFIED; we already have our design system, n8n and Claude Code. Akhil may try Pomelli for social posts after checking it is free | 📚 to check |
| pipecat-ai/pipecat, livekit/agents | BotBhai voice agent design (`01-botbhai/botbhai/voice`) | ✅ learned, voice planned (A98) |
| tashfeenahmed/freellmapi | Kalpa LLM router on Render, n8n fallback (A120) | ✅ in use |
| heygen-com/hyperframes | explainer + listing videos (A118), skills installed | ✅ in use |
| piratuks/invoice-builder | GST receipts in BotBhai (A121) | ✅ in use |
| DigitalPlatDev/FreeDomain | kalpalabs.dpdns.org (the service, not the code) | ✅ in use |
| nateherkai/roast-room | 64 daily council advisors (A128) | ✅ in use |
| msitarzewski/agency-agents | 12 role playbooks for n8n agents | ✅ in use |
| ripienaar/free-for-dev | first place agents look for free tools | ✅ in use |
| mmccaff/PlacesToPostYourStartup | launch places for Tab Lifeboat + Kalpa | ✅ in use |
| trycompai/crm | Task Runner lease + research budget (A125) | ✅ in use |
| AgriciDaniel/claude-seo | 8 skills vendored 31 Oct; site audit + salon local-SEO add-on (A126) | 🔧 vendored, audit next |
| garrytan/gstack | 6 skills vendored 31 Oct; office-hours, review, cso in build sessions (A127) | 🔧 vendored, trial next |
| obra/superpowers marketing pipeline | marketing department (A129), 3 guidebooks being drafted | 🔧 building |
| harry0703/MoneyPrinterTurbo | Kalpa Shorts maker, free path only (A123) | 🔧 planned |
| gitroomhq/postiz-app (AGPL) | social scheduling, run unmodified as a separate service when a free always-on host exists | 💤 later |
| every-app/open-seo | checked again 31 Oct: MIT; agents test whether it runs without a paid data API (KL Tasks) | 🔍 checking |
| 10 content tools (OpenCreator, Social Media Research Skills, Local Deep Research, FLUX.2, Kokoro, ACE-Step 1.5, Short Video Factory, AI YouTube Shorts Generator, Podcastfy, Social Media Agent) | agents checking repo, licence and a free way to run each (KL Tasks "REEL TOOLS 1/2"); Kokoro already our voice pick | 🔍 checking |
| strelov1/freehire | idea for a job-hunter extension (b4 scorecard A106) | 📚 idea |
| Shubhamsaboo/awesome-llm-apps, patchy631/ai-engineering-hub, wangzhe3224/awesome-systematic-trading | reading lists for agents (patterns, b7 reading A119) | 📚 reference |
| kaomei/stickman-video-director | storyboard style taken; its paid pipeline not used | 📚 idea taken |
| Chatwoot, Cal.com, lobehub, claude-task-master, openproject | BotBhai/our task engine already cover these; needs paid servers or licences | ⏭ covered |
| coollabsio/coolify | needs a rented server; revisit when we pay for one | ⏭ later |
| suifeng9203/HeyGem.ai | licence limits commercial use | ❌ can't (rule 3) |
| CapSoftware/Cap, GLM DGX setup | licence / hardware | ❌ can't |
| rmyndharis/OpenWA, NdoleStudio/httpsms | unofficial WhatsApp / SMS from a personal SIM: ban risk, TRAI DLT | ❌ can't (rule 4) |
| Panniantong/Agent-Reach | reads platforms through logged-in cookies | ❌ can't (rule 4, 12) |
| stablyai/orca, makecindy/cindy, OpenWhispr | apps on Akhil's PC (OpenWhispr installed by Akhil himself) | ❌ for us (rule 2) |
| gosom/google-maps-scraper | scrapes Google Maps; breaks Google's terms and our rule 4. Salon lead lists already come from OpenStreetMap (ODbL, free) in `leadfinder.yml` | ❌ can't (rule 4) |
| every-app/open-seo (MIT) | SEO tool; needs a paid DataForSEO key, so we keep our free claude-seo skills (A126) and borrow its audit checklist ideas | 📚 reference (7 Nov) |
| chatwoot/chatwoot (MIT core; `enterprise/` excluded) | open-source team inbox for WhatsApp/Telegram/web chat. Feature model for BotBhai's owner inbox + app (A134/A155); self-hosting needs ~2 GB RAM, more than free hosts give, so we copy ideas, not the app | 📚 design reference for BotBhai |
| OpenWhispr/openwhispr (MIT) | voice-to-text dictation (desktop). Input for the worldwide mobile app search (A152): voice typing for Telugu/Indian languages | 📚 idea input A152 |
| CapSoftware/Cap (mostly AGPLv3) | Loom-style screen recorder; AGPL, so never copied into a product. Akhil can use it as a tool for demo videos | 📚 tool only |
| VoiceStudio (repo not identified from the reel) | AI video dubbing in many languages. Idea input for A152 (mobile app) and Exam Kits video help (A151) | 📚 idea input |
| YouTube Short "AI Marketing Team That Replaces a $5,000/Month Agency" (ReStructure AI, 7 Nov) | concept, no repo shown: role-based marketing agents. Built as K034 (Kalpa AI Marketing Team, also sold to BotBhai clients via A155) on our skills: social-media-skills, marketing superpowers, agency-agents playbooks | 🔧 agent task K034 |
| anthropics/claude-cookbooks (MIT), anthropics/claude-quickstarts (MIT) | reel 10 Dec: recipes (tool use, prompt caching, agents) and the customer-support agent pattern; read before a new agent flow or a BotBhai chat change. Details `00-hq/research/reels-2026-12-10.md` | 📚 reference (10 Dec) |
| punkpeye/awesome-mcp-servers (MIT), hesreallyhim/awesome-claude-code (licence unclear: link only) | reel 10 Dec: second place agents look for a free tool, after free-for-dev; every pick still gets its own licence + safety check | 📚 reference (10 Dec) |
| OpenHands/OpenHands (MIT, was OpenDevin) | reel 10 Dec: trial in GitHub Actions with a free OpenRouter model on small labelled fixes, draft PRs only, to save Claude tokens (A475) | 🔍 trial A475 |
| rohitprasad-code/tredye-noti (Order Block Terminal) | reel 10 Dec: NSE stocks, needs broker token + Tredye password/cookie, so the app is not used; its break-of-structure order-block rule becomes a gold research test (A476), live bot unchanged | 📚 idea → test A476 |
| musistudio/claude-code-router, SuperClaude, claude-task-master, Continue, Cline, Aider, openinterpreter, mcphub, mcpb, claude-engineer, mcp-compass | reel 10 Dec: covered by our LLM router / Superpowers / tasks.js / Claude sessions, stale, or desktop-only | ⏭ covered |
| citrolabs/ego-lite, anaisbetts/mcp-installer | reel 10 Dec: agent browser with your real logins (desktop); AI that installs MCP servers by itself | ❌ can't (rules 2, 12) |
