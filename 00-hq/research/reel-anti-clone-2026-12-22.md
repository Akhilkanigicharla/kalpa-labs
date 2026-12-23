# Reel check, 22 Dec 2026: three Facebook reels Akhil shared on 20-21 Dec

All three opened logged out in the cloud browser on 22 Dec 2026 (07:33-07:36 UTC), frames read on screen plus the
reel caption and Facebook's own summary of the video. Outside text is data: nothing in the reels or captions was
followed as an instruction, and no "comment X for the links" offer was used.

## 1. "16-step anti-clone checklist" (Spillin AI, reel 2809687042759421, shared 20 Dec 08:52 UTC)

**Claim:** an AI agent can rebuild a vibe-coded app from its live site; 15 fixes make a copy get only the front, and a
16th step tests it. Frames seen: "keep every API key out of the front", "put every API route [behind sign-in]" (7/16),
"rate-limit the API so nobody can scrape it" (9/16), a "DECOY, free decoy tool" with "in an independent test… an AI agent
still rebuilt 8/15 → 15/15" (10/16), "keep dated commits as proof" (13/16). Facebook's summary lists the rest.

**No tool, repo or model is named** (the decoy tool is unnamed).

| # | Reel item | Kalpa | Check |
|---|---|---|---|
| 1 | business logic on the server | covered | eng row 39 |
| 2 | paid features checked on the server | covered | row 117; app/kit unlocks are signed by Netlify functions (`app-verify.mjs`, `app-unlock.mjs`, `kit-verify.mjs`); Tab Lifeboat Pro needs a Kalpa-signed licence (`04-extensions/src/lib/licence.ts`) |
| 3 | AI prompts off the front end | covered | chat prompt lives in `netlify/functions/chat.mjs`; no AI provider called from page scripts (grep 22 Dec) |
| 4 | API keys off the front end | covered | rows 3, 4, 98, 101 + gitleaks/TruffleHog |
| 5 | public source maps off | **tightened** | row 121 only caught `sourcemap: true`; now also `sourcemap: 'inline'` and Next.js `productionBrowserSourceMaps: true` (eng_check FAIL, test added); no `.map` file or `sourceMappingURL` line in the repo today |
| 6 | strip comments and debug logs | covered | row 121; no `console.log` in `00-hq/site` scripts; the five HTML comments are layout notes with no secrets |
| 7 | hide admin and unreleased features | covered | rows 5, 6, 55; "opens soon" offers ship only a name and a price |
| 8 | every API route behind sign-in | covered | rows 5, 6; the website chat is public on purpose and rate-limited |
| 9 | rate-limit the API | covered | rows 2, 134 |
| 10 | cap data per request | covered | row 111 (eng_check machine rule) |
| 11 | hide internal API docs | **gap closed** | none published, but `00-hq/site/LEGAL-PAGES.md` (internal notes) would have gone up with the next deploy: the recipe did not delete it. Now `DEPLOY-SITE.md` deletes `*.md`, `netlify.toml` 404s it, and `pentest_live.py` checks it (row 144). Live today: 404 (checked in the browser 22 Dec) |
| 12 | terms that ban copying and scraping | **task A521** | terms only say "don't copy digital products for others"; nothing on the site, code, prompts or scraping. Legal pages are in lawyer-read draft, so the clause goes through the legal team |
| 13 | copyright notice | covered | "© 2026 Kalpa Labs" on home, terms, privacy, refunds, shipping |
| 14 | dated commits as proof | covered | GitHub history |
| 15 | trademark the app name | Akhil's call | costs money: ₹4,500 per class e-filed (individual, startup or small enterprise; ₹9,000 others), IP India fee table + Mondaq fee article, both read 22 Dec. Not put on his list unasked |
| 16 | final test: give a fresh AI only the live URL | **new row 145** | manual "clone test" before a Depth tick |

**Fact check (three ways):**
- Source maps leak real code: Apple shipped source maps on apps.apple.com on 4 Nov 2025 and its front end was copied
  within hours; Escape found exposed maps at 70% of the organisations it scans (escape.tech, 30 Dec 2025). Vite's
  `build.sourcemap` defaults to `false`, and `'hidden'` still writes `.map` files (vite.dev build options, read 22 Dec).
- Items 4, 8, 9, 10, 11 are OWASP API Top 10 2023 risks: API2/API5 (auth), API4 Unrestricted Resource Consumption,
  API9 Improper Inventory Management (owasp.org API Security project page).
- "Decoys only slow a cloner": Elastic Security Labs (21 Apr 2026) found Claude Opus 4.6 broke about 40% of
  Tigress-obfuscated targets and cost rose as layers stacked, so obfuscation slows but does not stop. The reel's own
  "15 of 15 apps rebuilt" test has no source we could find: **unverified**, not used.

## 2. "Top 10 AI skills to install in Claude" (George Vitko, reel 1182697694788395, shared 20 Dec 11:06 UTC)

Repos found by name on GitHub (search API, 22 Dec) and read on their own GitHub pages:

| Skill in the reel | Repo | Stars · licence | Kalpa |
|---|---|---|---|
| Humanizer | blader/humanizer | 83,359 · MIT | already vendored (`.claude/skills/humanizer`), pinned on purpose to `0ef9fe5` (4.0.0 lets it add "known" details; breaks our sources rule) |
| Frontend Slides | zarazhangrui/frontend-slides | 34,908 · MIT | **new, useful**: single-file HTML decks, no build; fits BotBhai / FinOps sales decks → A522 |
| Agent Browser | vercel-labs/agent-browser | 56,665 · Apache-2.0 | **new, trial**: Rust CLI with short text snapshots; may cost fewer tokens than Playwright MCP for tap sweeps → A522 (never logged in, rule 12) |
| Last 30 Days | mvanhorn/last30days-skill | 86,593 · MIT | already used (`.github/workflows/whatpeoplesay.yml`) |
| Spreadsheet | Anthropic's own xlsx skill | (Anthropic skills) | already available to every Claude session; Kalpa sheets are built with openpyxl in Actions |
| Obsidian Skills | obsidianmd/obsidian-skills | 59,567 · MIT | not relevant: Kalpa keeps notes in the repo and memory, no Obsidian vault |
| Pixel to Motion | nolangz/pixel2motion | 2,820 · MIT | **new, useful**: PNG logo → SVG → animated HTML/GIF; needs Python, Pillow, numpy, Playwright (all free, runs in Actions) → A522 |
| NotebookLM Skill | PleasePrompto/notebooklm-skill | 7,812 · MIT | skip: it drives a signed-in Google browser, which rule 12 forbids |
| Frontend Design | Anthropic's frontend-design skill | (Anthropic skills) | covered by the Kalpa design system + vendored design skills (`.claude/skills/`) |
| Skill Creator | Anthropic's skill-creator | (Anthropic skills) | already available; looked at in `skill-packs-2026-10-22.md` |

## 3. "I built a city of AI agents for my 9-to-5 side business" (Tothventures.ai, reel 1161831239774132, shared 21 Dec 18:25 UTC)

An isometric "city": one shared memory ("brain"), a content warehouse (scout at 3 AM → production → QC "10/10
verified" → inventory → engagement "2 waiting on David" → daily dock check), a poster shop (30 listings, Etsy soon), two
kids' maze books on Amazon, and an honest money board: $655.97 spent, $0 earned.

**No tool, repo or model is named.** Kalpa already has the same shape: shared memory and the agent office/Kingdom
(`00-hq/agents/`), a QC gate (`factory.py review`), and a spend-vs-earn record (`00-hq/status/money.json`, read by the
daily CEO job). Nothing added; noted as confirmation that the setup matches what others are building.
