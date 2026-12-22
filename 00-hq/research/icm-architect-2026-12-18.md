# icm-architect / Interpretable Context Methodology: adopt for the agent teams? (18 Dec 2026)

Akhil's screenshot, 18 Dec 2026: the GitHub README of `icm-architect`, an Agent Skills (SKILL.md) skill that turns a
process into an "ICM workspace": numbered folders carry the order of steps, the folder tree decides what context each
step sees, and markdown files hold the state.

**Answer: not adopted. Our teams already work this way, and the method has no measured results yet.** The licence would allow it (MIT).

## What was checked (18 Dec 2026)
- Repo: github.com/RinDig/icm-architect, MIT, "Copyright (c) 2026 Jake Van Clief" (LICENSE file read). About 9.7k
  stars on a page copy of 8 Dec 2026; 13 commits on main. Last commit date: unverified (GitHub's commit page was not readable here).
- Paper: arXiv 2603.16021, "Interpretable Context Methodology: Folder Structure as Agentic Architecture", Jake Van Clief
  and David McDermott, v1 17 Mar 2026, v2 18 Mar 2026 (abstract page read). A preprint, not peer reviewed.
- Evidence in the paper (full text read by a research helper, numbers quoted there): "No controlled comparison has
  been conducted." It reports self-reported use in an invite-only community of 52 members (30 of 33 users of one
  workspace describe the same editing pattern), one model family (Claude Opus/Sonnet 4.6), and design estimates of
  2,000-8,000 tokens of context per stage against 30,000-50,000 for one big prompt. No measured token savings or
  success rates. The only outside write-up found (OpenLight's notes) lists limits: tied to CLAUDE.md loading,
  sequential work only, no versioning, no tracing of an output back to the instructions behind it.

## How our agent teams already compare (measured in this repo)
| ICM idea | Kalpa today |
|---|---|
| Numbered folders give the order | the repo itself: `00-hq` … `08-microapps`; the marketing swarm's stages are ordered in `00-hq/marketing/swarm/crew.json` (`stages`, each reading the earlier outputs) |
| Each step sees only its own context | each task names its files; the worker gets 7,000 characters by default (about 1,750 tokens, `MAX_CONTEXT` in `00-hq/agents/runner.py`, cap 40,000 when a task asks), already below ICM's own 2,000-8,000-token estimate |
| Markdown files hold the role and state | 28 SOP files in `00-hq/agents/sops/` (32,656 bytes in all, about 1.2 KB each), memory per world in `00-hq/agents/memory/*.jsonl`, lessons via `factory.py learn` |
| A person can open a folder and see the state | `python3 00-hq/agents/factory.py status`, the review queue and the Kingdom control room |
| Human review between steps | the approve-or-skip queue for marketing, `factory.py review/close` for drafts, Akhil's yes before anything public |

What ICM would cost: rewriting the swarm (669 lines + its tests), the legal and coder teams, moving tasks from JSON
into folders, and losing what ICM lacks and we use: a different model family judging each stage, code fact checks
before any judge, free models other than Claude (ICM was only tried on Claude), and retries/fallbacks across models.

## When to look again
If a controlled comparison is published (tokens, cost or success rate against a baseline), or if we start a long
sequential workflow that a person must review step by step and that has no board yet. Then try it on that one
workflow first, measured against the current runner on the same tasks.

## Re-check 22 Dec 2026 (Akhil re-sent the screenshot)
- Repo page (copy of 19 Dec): 13.5k stars, 1.1k forks, still 13 commits on main, MIT; the README reports no measured results.
- arXiv 2603.16021 is still v2 (18 Mar 2026). A search on 22 Dec for an evaluation or controlled comparison of ICM / the Model Workspace Protocol found none.
- Answer unchanged: not adopted; the "look again" trigger above has not fired.
