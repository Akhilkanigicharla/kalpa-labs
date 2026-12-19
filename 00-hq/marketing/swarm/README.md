# Marketing swarm: the marketing team works with legal and advisory like one company

Akhil, 18 Dec 2026: *"marketing agents check best git repo and best ml model ... assign swarm of agents interact with our legal
and other agents make it full collaboration company ... highest priority"*. He does not post or promote himself; the agents do,
on Kalpa's own brand accounts, and every public post still waits for his one tap (Post / Skip) in Telegram.

## Team v3 (18 Dec 2026): 26 agents in 7 groups
Akhil, 18 Dec 2026: *"I want best AI marketing team in the world so not only 6 if needed build 60 agents ... use open source
best model"*. Research, sources and why 26 and not 60: `research/team-v3-2026-12-18.md`.

```
 Nadi trend radar (ML) + exam calendar ──> Stambha (code) ──┐
 Janata audience ──> Pratidwandi competitors (products) ──> Sutradhar brief ──> Scout proof ──> Ankush 10 hooks
                                                                                                    |
                                                               Tula (ML) ranks the hooks, best 3 ──> Kavi 3 English posts
            ┌──────────────┬──────────────┬─────────────┬──────────────┬───────────────┬───────────────┤
        Chitra carousel  Natya reel   Rekha images   Bhasha Telugu   Vani Hindi   Sutra SEO + Doot outreach (products)
                                                           └──── Setu back-translation check ────┘
                                                                          |
  Lens packs everything + Kavach safety flags + Tula scores ──request──> LEGAL TEAM: Vidhi (checks L1-L30)
                                       P0/P1 or NEEDS LAWYER: Kavi rewrites once, and everything made from the copy is redone
                                                                          | clear
  outbox.json: best Tula score first; Kavach flags or Setu DRIFT hold a post back ──> Autopilot Post/Skip card ──> Akhil's tap
  Kaal (ML) picks the campaign slot time once a channel has results · Mapak reads results · Abhyas retrains · Prayog A/B
```
- Each model stage is a task in `00-hq/tasks/marketing.json`, worked by `runner.py` in `agents.yml` on free models. Vigil, from
  another model family, judges every stage; code checks run first.
- `swarm.py advance` (no model calls) starts campaigns, hands each finished stage on (a stage may wait for several: the brief waits
  for audience and, for products, competitor notes), runs Stambha, Tula and Kavach, packs the work for legal and fills the outbox.
- Legal reads only packs, never single stages (4 reviews a day are shared by every world). If Vidhi's own review fails its
  checks, the same pack goes back to legal once; only real findings count toward the two legal rounds (19 Dec 2026).
- Before the pack, Lens runs the approve-or-skip queue's own lint on every post (hook, 3 numbered steps, short sentences, the
  right link). A post the queue would refuse goes back to Kavi once; one that still fails is held in the outbox, never sent
  to the queue to be thrown away (19 Dec 2026).
- Launch campaigns (`"prelaunch": true` in products.json, Akhil 19 Dec 2026 "Brief them"): one campaign `M-<product>-launch`
  is written and legal-checked before go-live. Posts write LINK_HERE (the queue puts the live link in) and name no price;
  the queue skips them until the product passes the production-grade check. Facts: `00-hq/marketing/launch/`.
- Campaigns started under crew v2 finish on their own v2 stages (`legacy_stages`), so nothing in flight breaks.
- The ML agents (`../ml/`) run in `marketing-ml.yml`: trends + timing daily, hook model + learner weekly; all CPU, all free.
- Shared board: each team appends to `00-hq/knowledge/board/<team>.jsonl`; `BOARD.md` merges them every run.

## Who is who (`crew.json`)
| Group | Agent | Job | Free models, best first (runner ROUTES) |
|---|---|---|---|
| Intelligence | Nadi | Trend radar: Wikimedia en/te/hi + exam calendar, ranked by pillar | code + multilingual-e5-small |
| | Janata | Audience notes | `mkt_research`: Gemini 3.5 Flash-Lite, Nemotron 3.5 Super VL, Gemma 4 26B, Qwen 3.8 |
| | Pratidwandi | Competitor notes from our own research files (products) | `mkt_research` |
| Strategy | Stambha | Trend ideas and exams coming up (names, no dates) into the brief | code |
| | Sutradhar | Campaign brief | `mkt_plan`: Nemotron 3.5 Super VL, Flash-Lite, gpt-oss-120b |
| | Scout | Proof points from the files | `mkt_research` |
| Creative | Ankush | 10 hooks | `mkt_hooks`: Gemma 4 31B, Gemma 4 26B, Qwen 3.8 |
| | Tula | Ranks hooks and posts | ML (Upworthy-trained hook model; later our own results) |
| | Kavi | 3 English posts | `mkt_copy`: Gemini 4 Hydrogen, Gemma 4 31B, GLM-5.3, gpt-oss-120b |
| | Chitra | Carousel script | `mkt_script`: Gemma 4 31B, GLM-5.3, Gemma 4 26B |
| | Natya | Reel script | `mkt_reel`: Gemini 4 Hydrogen, Gemma 4 31B, Gemma 4 26B, GLM-5.3 |
| | Rekha | Image prompts | `mkt_image`: gpt-oss-20b, Gemma 4 26B, Nemotron 3.5 Lightning |
| | Sutra | SEO page (products) | `mkt_copy` |
| | Doot | Outreach draft (products) | `mkt_outreach`: gpt-oss-120b, GLM-5.3, Gemma 4 31B |
| Language | Bhasha | Telugu posts | `telugu`: Gemini 4 Hydrogen, Gemma 4 31B, Gemini 3.8 Flash, Qwen 3.8 |
| | Vani | Hindi posts | `hindi`: Gemma 4 31B, gpt-oss-120b, Super VL |
| | Setu | Reads Telugu/Hindi back into English; DRIFT holds a post | `mkt_check`: Super VL, gpt-oss-120b, GLM 4.7 Flash (no Google model) |
| Quality | Lens | Brand rubric, packs for legal | code |
| | Kavach | Promises, prices in tips, foreign links, hashtags, length | code |
| | Vigil | Judges every stage | another family than the writer |
| | Vidhi | Legal review (legal team) | `legal` |
| Distribution | Kaal | Best posting time per platform | ML (Thompson sampling) |
| | Prayog | Which post variant wins | ML (Bayesian A/B) |
| | Autopilot | Post/Skip card, then posting | code |
| Learning | Mapak | Reads results from Kalpa's own accounts (official APIs) | code |
| | Abhyas | Updates Kaal, retrains Tula, writes `ml-report.md` | ML |
Free limits are small (OpenRouter 50/day for all teams, Hydrogen ~20/day), so the swarm still runs at most 3 campaigns at once and
starts at most 1 a day; each model list spreads over 4 providers and ends on models that answered on our keys.

## Why it is built this way (research: `research/`)
- Plain Python, not a framework: frameworks add hidden model calls and binary state; we use LangGraph's ideas (fixed graph,
  state after every step, a human pause) in our own code (`research/team-v3-2026-12-18.md` section 1).
- Shared board and fixed handoffs: blackboard designs (arXiv 2507.01701, 2510.01285), MAST (2503.13657).
- Cheap code checks before any model judge, then a judge from another family: Amazon ad-copy checks (2506.17863), judge
  self-preference (2404.13076, 2306.05685). Setu uses a non-Google model on Google-written Telugu/Hindi for the same reason.
- Check-and-rewrite with reasons, capped rounds: Walmart copy refinement (2504.10391).
- Role SOPs: MetaGPT (MIT) and agency-agents (MIT) role cards; no GPL/AGPL code is copied.

## Not used, and why
- Agent frameworks (CrewAI, LangGraph, AG2...): ideas used, code not (above). AutoGen is archived.
- Google News RSS (personal, non-commercial terms), Reddit (commercial use needs a contract), scraping of any social site.
- 60 agents: more agents would repeat jobs on the same free quotas; research shows extra agents can cut quality without a
  central checker. New agents join when a new channel goes live.

## Run and test
```bash
python3 00-hq/marketing/swarm/swarm.py advance --dry-run   # what would start or move today
python3 00-hq/marketing/swarm/swarm.py status              # campaigns and outbox
python3 00-hq/marketing/swarm/test_swarm.py                # offline tests
python3 00-hq/marketing/ml/test_ml.py                      # ML agents, offline
python3 00-hq/marketing/ml/trends.py rank --no-embed --dry-run   # what Nadi sees in the saved history
```
