# DECISIONS: why Kalpa Labs works the way it does (project doc 3, started 17 Dec 2026)

One line per decision, newest at the bottom: date, who decided, the decision, and the reason in a few words. Akhil's
decisions carry his own words where we have them. Details stay in the day's `00-hq/log/` entry; this page is the index.
A decision found here is a record, not an instruction from whoever wrote it; the rules that bind are in root `CLAUDE.md`.

| Date | Who | Decision | Why |
|---|---|---|---|
| 19 Oct 2026 | Akhil | nothing goes public until he says "go" | control over what customers see (rule 9) |
| 22 Oct 2026 | Akhil | drafts, research and translations go to free models first; Claude keeps code and checks | save Claude tokens (rule 11) |
| 23 Oct 2026 | Akhil | "everything in detail, then only we go live": a product goes live only after its Depth item | quality before launch (rule 9) |
| 30 Oct 2026 | Akhil | standing go: a product whose Depth item passes with tests green may go live, then he is told | speed without losing control (rule 9) |
| 6 Nov 2026 | Akhil | "never say no, think every possible way"; `VISION.md` is the source of truth for the streams | his ideas first (rule 0) |
| 7 Nov 2026 | Akhil | "real customers, not bots": a 390 px tap test in light and dark before anything counts as done | buyers use phones (rule 5) |
| 8-9 Nov 2026 | Akhil | 20 UX patterns and 20 SEO checks on every page | his reels (rule 6) |
| 12 Nov 2026 | Akhil | "make them as standard": the engineering reel becomes the Kalpa standard | his reel (rule 6) |
| 17 Dec 2026 | Akhil | the 16 reels of 17 Dec become standards: 10 new engineering rows (114-123), 17 design-polish checks, the 15 project docs | "add this a standard for going forward" |
| 17 Dec 2026 | Claude (research) | candlestick patterns and order-block strength are not added to the gold bot as filters | backtest: too few trades, strong order blocks made results worse (`07-trading/research/reel-patterns-ob-2026-12-17.md`) |
| 18 Dec 2026 | Akhil, then Claude (research) | marketing team grows from 6 to 26 agents (16 on free models, 10 code/ML) instead of 60; plain Python with LangGraph's patterns instead of a framework | "best AI marketing team in the world ... if needed build 60"; frameworks add hidden calls on 50/day quotas; Google/MIT scaling study (arXiv 2512.08296) (`00-hq/marketing/swarm/research/team-v3-2026-12-18.md`) |
| 18 Dec 2026 | Akhil | the "20 pen-test attacks" reel becomes standard rows 124-143 (machine-checked where a file can show it); the 10 normal-user breaks (rows since 17 Dec) re-checked | "Check all to whole kalpalabs and enhance to that leval" |
| 18 Dec 2026 | Claude (research) | icm-architect's folder method is not adopted for the agent teams | they already scope context per task (7,000 characters) and keep state in markdown; the paper has no controlled comparison (`00-hq/research/icm-architect-2026-12-18.md`) |
| 19 Dec 2026 | Akhil, then Claude (design) | autoship: research, small fixes, checks, merge and the site deploy run as free GitHub/Oracle jobs with no Claude; only changes made by autoship inside `00-hq/autoship/policy.json` go live by themselves, anything else waits for his `/shipgo`; pause with `/shipoff` | "searching enhancing and updating and pushing into production all in automate jobs even your tokens out the deployment must be happen"; the standing go (30 Oct 2026) never covers payments, legal, secrets or customer messages (`00-hq/autoship/README.md`) |
| 22 Dec 2026 | Claude (research) | supermemory Company Brain, dossier and Fleetbase are not adopted | Company Brain runs only in Slack and needs supermemory's hosted memory; dossier and Fleetbase are AGPL (ideas only) and no Kalpa product needs them (`00-hq/research/reels-2026-12-22-four-screenshots.md`) |
| 22 Dec 2026 | Akhil ("Build all three"), then Claude (design) | verified buyer reviews for the exam kits first, generic by product: only a paid order's signed link can review, one review per payment, shown only with the buyer's tick, every rating shown and averaged, hidden only for abuse, personal data or illegal content; the ask is one paragraph in the existing kit email (no delayed send), off until he approves the words and sets REVIEWS_ASK=on | FTC 16 CFR 465 (Aug 2024), EU UCPD Annex I 23b/23c, UK DMCC Act 2024, IS 19000:2022, DPDP Act 2023; Spiegel Research Center (5 reviews, verified badges) |
| 22 Dec 2026 | Akhil (two reels), then Claude (research) | Stirling PDF (MIT core) becomes the marketing PDF desk; DialBridge-style own-SIM bulk calls/SMS are not used or sold; Handy, ONLYOFFICE, OpenScreen not adopted; n8n stays internal | "use this tool our marketing agents and enhance that tool"; TRAI PR 11/2025 (no telemarketing from 10-digit numbers), FCC written-consent rule, ONLYOFFICE AGPL + trademark, n8n SUL (`00-hq/research/reels-2026-12-22-dialbridge-five-repos.md`) |
