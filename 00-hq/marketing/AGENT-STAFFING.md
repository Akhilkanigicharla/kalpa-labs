# Agent staffing per world: who does what to sell (11 Dec 2026)

Akhil, 10 Dec 2026: "estimate how many agents need in each and every kalpalabs world … use all the agents I created, if not create more".

**How the work actually runs today.** The always-on engine is GitHub Actions (`.github/workflows/agents.yml`, twice an hour,
up to 2 tasks per world per run) on free models (Groq, Gemini, OpenRouter free). Each task has an **owner** (the agent's name),
a vendored playbook (`00-hq/vendor/agency-agents`, MIT) and repo files to read; **Vigil** (a second free model) checks every
draft. Repeating work comes from `00-hq/agents/recurring.json`. The 22 n8n agents Akhil created in October (Kalpa, Vigil, Echo,
Scout, Kavi, Chitti, Guard, Pixel, Ledger, Deal, Forge, …) live on as these owners; the n8n Cloud copy ended with its trial
(3 Nov) and the self-hosted n8n on Render is handled by another task. The full spec list is `00-hq/agents/registry.js`
(321 agents with validators, `node 00-hq/agents/run.js check`).

**How many is "enough".** One owner per sales role per world, on a weekly beat, is what the free tiers can carry while still
leaving room for build work: about 2–4 extra free-model tasks a day across the company, inside the runner's limits. More agents
would not sell more; Akhil's 1 hour a day of walk-ins and approvals is the real bottleneck, so every agent below either saves
his minutes or puts a ready draft in front of him.

## Coverage matrix (✓ existing · **+** added 11 Dec · — not needed yet, with why)

| Role | b1 BotBhai | b3 Exam kits | b4 Tab Lifeboat | b5 Telugu Deals | b6 AI FinOps | b8 Kalpa QR | b2 Mobile app | HQ |
|---|---|---|---|---|---|---|---|---|
| Research | ✓ Scout | ✓ Echo | ✓ Research | ✓ Research | ✓ Ledger (insight) | ✓ Scout (ideas) | ✓ Research | ✓ Scout |
| Content / social | ✓ Kavi daily post + objections | ✓ Echo daily tip | ✓ Lifeboat listing ×2/wk | ✓ Deals daily post | — (no social; replies only) | — (SEO pages instead) | — until C122 pick | ✓ Kavi |
| SEO pages | **+ Sutra** weekly | **+ Sutra** ×2/wk | **+ Sutra** weekly | **+ Sutra** weekly | **+ Sutra** weekly | **+ Sutra** weekly | — | — (site passes all 16 auto checks) |
| Outreach drafts | **+ Doot** weekly (walk-in script, consented follow-ups) | **+ Doot** weekly (admin note, institute email) | **+ Doot** weekly (help answers) | — (channel, no outreach) | **+ Doot** weekly (public replies) | **+ Doot** weekly (help answers) | — | — |
| Support / FAQ | ✓ Chitti (Kalpa Bhai chat, 5 languages) | ✓ Kavi FAQ | **+ Sahaya** weekly | — (no customers yet) | **+ Sahaya** weekly | **+ Sahaya** weekly | — | — |
| QA / truth check | ✓ Vigil on every task + Guard + Goldfish | ✓ same | ✓ same | ✓ same | ✓ same | **+ Guard** weekly (claims vs code) + Vigil | ✓ Goldfish | ✓ Vigil |
| Analytics | → HQ scorecard | → HQ | → HQ | → HQ | → HQ | → HQ | → HQ | **+ Ganaka** weekly scorecard (Sat) |
| Mentor | → HQ | → HQ | → HQ | → HQ | → HQ | → HQ | → HQ | **+ Guru** weekly review (Sun), YC + Paul Graham, cited |

**Added: 18 recurring jobs (incl. Reel weekly YouTube Short script for @KalpaLabs), 4 new agent names** (Sutra = SEO writer, Doot = outreach drafter, Sahaya = support FAQ,
Guru = mentor) plus Ganaka (existing name) as the analyst. Registry: 13 new specs with validators (b8 has no registry unit until
the world-share table includes it; its jobs still run). All drafts are held for Akhil: agents never post, email or message anyone.

## Per world: headcount for real, today

| World | Agents doing sales work | Tasks a week (approx.) | What would make us add more |
|---|---|---|---|
| b1 BotBhai | 5 (Scout, Kavi, Sutra, Doot, Chitti) + Vigil/Guard | 10 | 3+ live pilots: then add a per-pilot weekly report agent (spec exists: registry `b1.*.success`) |
| b3 Exam kits | 5 (Echo, Kavi, Sutra, Doot, Vigil) | 11 | Razorpay live: add a buyer-email + delivery checker |
| b4 Tab Lifeboat | 5 (Research, Lifeboat, Sutra, Doot, Sahaya) | 6 | Pro payments live: add a review-reply drafter |
| b5 Telugu Deals | 3 (Research, Deals, Sutra) | 8 | Channel live (`DEALS_LIVE=go`): add a link-check + price-drop watcher |
| b6 AI FinOps + AI Guardrails consulting | 5 (Ledger, Sutra, Doot, Sahaya, Forge) | 5 | First pilot signed: add a per-client X-ray report agent and a guardrails-setup checklist agent |
| b8 Kalpa QR | 4 (Scout, Sutra, Doot, Sahaya) + Guard | 5 | Akhil's go on a live address |
| b2 Mobile app | 1 (Research) | 1 | Akhil picks the app (C122) |
| HQ | Ganaka, Guru, Kavi, Vigil, Goldfish | 3 | — |

## What the mentor follows
`00-hq/marketing/skills/mentor.md`: YC's "Essential Startup Advice" (Geoff Ralston, 2017) and Paul Graham's "Do Things that
Don't Scale" (2013), quoted with links, checked 10 Dec 2026, under Kalpa's own rules (no money before delivery is proven,
no WhatsApp claims, TRAI/ASCI/SEBI, never "certified").
