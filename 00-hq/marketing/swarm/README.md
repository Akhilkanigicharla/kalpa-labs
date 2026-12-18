# Marketing swarm: the marketing team works with legal and advisory like one company

Akhil, 18 Dec 2026: *"marketing agents check best git repo and best ml model ... assign swarm of agents interact with our legal
and other agents make it full collaboration company ... highest priority"*. He does not post or promote himself; the agents do,
on Kalpa's own brand accounts, and every public post still waits for his one tap (Post / Skip) in Telegram.

## The flow
```
products.json (production-grade pass)      calendar.json (weekly tips, no product)
              \                              /
        Sutradhar: campaign brief  (reads advisory BOARD.md, gtm, content plan)
                      |
        Scout: proof points copied word for word from the repo files
                      |
        Kavi: 3 English posts ──> Sutra: SEO help page   Doot: outreach draft   (products only)
                      |
        Bhasha: Telugu versions (same facts, link, hashtags)
                      |
        Lens: pack of everything  ──request──>  LEGAL TEAM: Vidhi reviews against checks L1-L30
                                                   |  P0/P1 or NEEDS LAWYER: back to Kavi once with the findings,
                                                   |  a second fail stops the campaign and asks for a human
                      clear
                        |
        outbox.json (legal-cleared posts) ──> autopilot: Post/Skip card to Akhil ──> his tap ──> brand accounts
```
- Each stage is a task in `00-hq/tasks/marketing.json`, worked by `runner.py` in `agents.yml` (24/7 schedule) on free models;
  Vigil, from a different model family, judges every stage, and code checks (facts_check, team_checks) run first.
- `swarm.py advance` (no model calls) runs before each marketing run: starts campaigns, hands each finished stage to the next
  agent (only along `hands_to` in `crew.json`), packs the work for legal, reads legal's answer and fills the outbox.
- The autopilot's own daily tips get the same legal hard stop inline (`legal_review()` in `autopilot.py`): no card reaches
  Akhil until Vidhi's review is clear; if no free model answers, the post waits.
- Shared board: each team appends to its own `00-hq/knowledge/board/<team>.jsonl`; `BOARD.md` merges them every run, so every
  team (and Akhil) reads the same log of starts, handoffs, requests, results and blocks.

## Who is who (`crew.json`)
| Agent | Role | SOP | Model route (runner ROUTES) |
|---|---|---|---|
| Sutradhar | Campaign strategist | `00-hq/agents/sops/mkt-strategist.md` | reasoning |
| Scout | Proof researcher | `mkt-researcher.md` | reasoning |
| Kavi | English copywriter | `mkt-copywriter.md` | copy |
| Bhasha | Telugu and Hindi writer | `mkt-bhasha.md` | indic |
| Sutra | SEO page writer | `mkt-seo.md` | copy |
| Doot | Outreach drafter | `mkt-outreach.md` | copy |
| Lens | Brand rubric in code (`../pipeline.py score`) | none | no model |
| Vidhi | Legal reviewer (legal team) | `legal-reviewer.md` | legal |

## Why it is built this way (research, 18 Dec 2026: `research/`)
- Shared board instead of agent-to-agent chat, structured handoffs along a fixed graph: blackboard designs (arXiv 2507.01701,
  2510.01285) and the MAST failure study (2503.13657: unclear handoffs and missing verification cause most multi-agent failures).
- Cheap rule checks before any model judge, then a judge from another model family: Amazon's ad-copy checks (2506.17863),
  self-preference bias of judges (2404.13076, 2306.05685).
- Check-and-rewrite with the reviewer's reasons, capped rounds: Walmart's copy refinement (2504.10391: 16-36 points more copy
  passing all checks).
- Role SOPs: MetaGPT (MIT) and agency-agents (MIT) role cards; no GPL/AGPL code is copied.

## Models (evidence: `research/free-models-2026-12-18.md`)
English copy: Gemini 3.8 Flash, then Gemma 4 31B (OpenRouter free). Telugu/Hindi: Gemini 3.8 Flash, then Gemma 4 31B (IndicQuest
v2: Telugu 61.4%, Hindi 66.9%), then Qwen 3.8. Research and legal: Nemotron 3 Ultra (1M context; NVIDIA's free host keeps
prompts, so only text that will be public goes there). Judge: another family than the writer. Pictures: the Social Team's
branded image maker (free, in the runner); Cloudflare Flux is free (about 170 images a day) once the Cloudflare token (C65) is set.
Free limits are small (OpenRouter free: 50 requests a day across all teams; Gemini 3.8 Flash about 20 a day, unverified), so the
swarm runs at most 3 campaigns at once and starts at most 1 a day.

## Not used, and why
- Oracle n8n server: only SSH is open on it and the agent engine already runs 24/7 on GitHub Actions (Akhil's plan B, 8 Dec).
- Agent frameworks (CrewAI, LangGraph, AG2): their ideas are used, their code is not; the queue stays plain Python on free runners.

## Run and test
```bash
python3 00-hq/marketing/swarm/swarm.py advance --dry-run   # what would start or move today
python3 00-hq/marketing/swarm/swarm.py status              # campaigns and outbox
python3 00-hq/marketing/swarm/test_swarm.py                # offline tests
```
