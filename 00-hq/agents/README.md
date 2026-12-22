# Kalpa Labs agent org

`registry.js` lists every agent in the company (228 today, each with its own validator): BotBhai's four setup teams
(sales, delivery, client success), the shared platform (developers, test agents, QA swarm, reviewers, policy, release,
ops, PM, business analysts), HQ, the Kingdom game/UI team, and lean teams for the other six worlds.

Every agent says honestly how it runs: **code** (a program in this repo), **claude** (Claude follows the spec in chats
and scheduled tasks), **human** (needs Akhil), or **planned**.

```
node 00-hq/agents/run.js check     # validate: unique ids, validators, KPIs, code files exist, full setup teams
node 00-hq/agents/run.js summary   # counts by status, world, team
node 00-hq/agents/run.js today     # today's plan: which agents run, within each world's token budget
node 00-hq/agents/run.js proposal  # current vs proposed world token split (PLAN.md §5b)
node 00-hq/agents/run.js export    # compact rows for the Kingdom's Agents tab
```

`state.json` controls spend: only launched setups get sales agents; delivery agents switch on when a setup has clients.
`world_share_approved` stays `false` until Akhil approves the PLAN.md §5b split (CEO queue C01); `today` shows a ⚑ line until then,
and once it is `true` the budgets use `PROPOSED_WORLD_SHARE`.

Since A42 (2026-10-15) the registry also lists what the build sprints made: the Build Sprint team, the roadmap task engine,
the CI quality gate, the Kalpa marketing team, a Social Team per BotBhai setup, and one engine per built world
(b2 invoice, b4 Tab Lifeboat, b5 calculators, b6 ingest + PII guard, b7 paper-trading gate). Trading Lab marketing stays off.

## Autoresearch: agents that improve their own playbooks (OFF)

`autoresearch.py` follows the method of chrisworsey55/atlas-gic (MIT): the playbook is the "weights", Vigil's pass rate is the
loss. Each cycle it scores every task owner on its last 10 Vigil attempts (read from `00-hq/tasks/*.json`), moves Darwinian
weights once a day (start 1.0, range 0.3–2.5, top quarter ×1.05, bottom quarter ×0.95), judges pending experiments after 5 new
attempts (keep if the pass rate beat the baseline, else revert; no attempts in 14 days = revert), then picks the worst agent and
records **one** added playbook line as a PENDING experiment in `autoresearch-ledger.json`.
Safety: a change can only add one line on top of the playbook; the vendored playbooks and the KALPA RULES in `runner.py` are never
edited; lines that weaken rules or game Vigil (ignore/skip/override, "PASS", links, keys) are refused; one pending change per agent,
5-day cooldown; every step goes to the ledger's append-only `log`. No LLM calls, no network.

```
python3 00-hq/agents/autoresearch.py --dry-run              # what it would do (saves nothing)
python3 00-hq/agents/autoresearch.py --write                # run one cycle and save the ledger
python3 -m pytest -q 00-hq/agents/test_autoresearch.py      # 19 tests
```

**Switched ON 11 Nov 2026 (Akhil: yes).** Step 1 below is done (`runner.py` `work()`). Step 2 is not: autoresearch is not scheduled yet (no workflow runs `autoresearch.py --write`), so the ledger only changes when someone runs it by hand. How it was switched on:
1. In `runner.py` `work()`, after building `sys_msg`, add `sys_msg = autoresearch.compose(sys_msg, task.get("owner", ""), autoresearch.load_ledger())`
   so kept and pending lines reach the agent (compose refuses output that lost any KALPA RULES line).
2. In the hourly workflow, after the runner jobs, run `python3 00-hq/agents/autoresearch.py --write` once and commit the ledger.
3. Watch `log` for a week; to undo, delete step 2 and the line from step 1 (the ledger keeps the history).

### A529 (22 Dec 2026): the loop now runs by itself, with reflection
Akhil, 22 Dec: agents that "auto update themselves based on tasks" (the atlas-gic reel, 11 Nov, Tauhid IQ). Until today step 2 was
never done, so the ledger had no entries. Now the agents workflow's editor job runs `autoresearch.py --write --reflect` after every
agents run and commits the ledger. Every feature of the video's system, mapped:
| atlas-gic feature | Kalpa |
|---|---|
| prompts are the weights, one targeted change to the worst agent | one added line on the worst agent's prompt (on top of its SKILL.md and SOP) |
| a real metric | the checker's pass rate over the agent's last 10 attempts |
| 5-iteration test, keep or revert | judged after 5 new attempts: kept if the pass rate beat the baseline, else reverted; 14 days with none = reverted |
| Darwinian weights 0.3-2.5, ×1.05 / ×0.95 daily | same, once a day |
| new specialist when the same gap shows 3+ times in 5 days | `gap` entry in the ledger log (report only: a new agent is Akhil's call) |
| extinction after 20+ days at the floor | `retire_candidate` entry (report only) |
| change written by a model | `--reflect`: a free model reads the agent's own fix notes and writes the line; it still passes `check_line()` (no weakening, links, PASS or skip words) and the keep/revert test; no key = fixed themes |
Safety stays as above: add-only, KALPA RULES and approval gates can't be edited, every step in the append-only `log`.
Tests: `python3 -m pytest -q 00-hq/agents/test_autoresearch.py` (21).

## Always-on work (A446)
`feeder.py` runs before each world's queue in `agents.yml` (twice an hour) and adds that day's recurring tasks from
`recurring.json` (posts, tips, FAQs, goldfish reviews, Chief of Staff top 3). Ids `R-<world>-<key>-<YYYYMMDD>`, once per day,
never more than 6 open per world. Recipes only use repo files (no live web). `heartbeat.yml` alerts Akhil on Telegram if no
agents run succeeds for 3 hours. Tests: `python3 00-hq/agents/test_feeder.py`.

## Legal team + advisory team (A491, 13 Dec 2026)
Akhil: "create new team of legal agents for our company too and make sure they also work 24*7 on company and tasks ... assign advisory team as well".
Both are "worlds" of their own in `agents.yml` (queues `00-hq/tasks/legal.json`, `advisory.json`), so they run on the same 24/7 schedule (two cron slots an hour, the Oracle n8n timer, every push to the task files) and never touch another world's queue.

| Team | Agent | When | What |
|---|---|---|---|
| Legal | Vidhi (legal-reviewer) | every run, up to 4 a day | each new public draft other agents put in review (posts, pages, listings, offers, emails) |
| Legal | Niti (legal-pages-keeper) | Mon privacy + footer, Thu terms / refunds / delivery | policy pages vs COMPANY FACTS (the PR 52 pages join once they exist) |
| Legal | Satya (claims-checker) | Tue, Thu, Fri, Sun | kits page, BotBhai add-ons, Tab Lifeboat listing, Telugu Deals: claims, dark patterns, affiliate labels |
| Legal | Raksha (sebi-data-guard) | Wed + Sat | trading lab (no calls/returns/strategies in public), Bhasha Kids and app privacy |
| Legal | Legal Register (code) | after every legal run | `00-hq/knowledge/legal/REGISTER.md`: P0/P1 + NEEDS LAWYER, one page for the lawyer read (C23/C133) |
| Advisory | Mantri (decision-brief) | every run, up to 2 a day | each open "decide" item in the CEO queue: data, bull vs bear, pre-mortem, RECOMMEND / DON'T / INSUFFICIENT DATA |
| Advisory | Mudra (pricing-analyst) | Mon | decided prices vs rival prices recorded in the repo |
| Advisory | Spardha (competitor-analyst) | Tue, Fri | Tab Lifeboat, exam kits rivals, dated gaps, 3 cheapest moves |
| Advisory | Ganit (unit-economics) | Thu | net per sale, known costs, break-even per product |
| Advisory | Prachar (growth-analyst) | Sat | free, legal promotion channels ranked by the numbers in the files |
| Advisory | Advisory Board (code) | after every advisory run | `00-hq/knowledge/advisory/BOARD.md`: each brief's verdict |

- Law list: `00-hq/agents/legal/CHECKLIST.md` (L1-L30, researched 13 Dec 2026 with sources: `00-hq/research/legal-india-2026-12-13.md`). Agents may cite nothing else; unsure = NEEDS LAWYER. They never call anything "legal" or "compliant".
- Code checks before the judge (`team_checks.py`): a legal finding's quote must really be in the file reviewed; an advisory brief needs a verdict line, sources that exist (no invented URLs) and arithmetic that adds up (`a × b = c` is re-done in code). Patterns and papers behind this: `00-hq/research/agent-patterns-2026-12-13.md`.
- Models (runner `ROUTES["legal"]`, `ROUTES["advice"]`): OpenRouter Nemotron 3 Ultra first (soft cap 35 of the 50 free calls a day), then Google Gemini 3.8 Flash / 3.5 Flash-Lite (long files), Groq gpt-oss-120b, Groq Qwen 3.8 and Cloudflare GLM 4.7 Flash (the free Chinese open models today; OpenRouter's free list has none), judge always from another model family.
- Drafts only: nothing is published, signed, filed or sent; Akhil and a real lawyer decide.
- Tests: `python3 00-hq/agents/test_team.py`.

## A530 · A full specialist company (22 Dec 2026)
`org/` turns 20 broad roles into **101 specialist roles in 13 departments** (roles.json, built by build_roles.py; chart in
ORG-CHART.md). Every role has its own `skills/roles/<id>/SKILL.md`, a free-model route, a checklist and a reviewer from its
department's gate (maker never checks its own work). The runner reads a task's `role` (or the old agent name: Vidhi, Kavi ...),
puts the role's skill in the prompt, runs the department gate's checks in code (0 tokens) and adds the gate's checklist to the judge.
- `performance.py`: stars per agent from judge scores, outcomes and Sir's thumbs; leaderboard.md; retrain / swap / more work.
- `pipeline.py`: G0 idea to G9 release with Sir-only approval, four eyes, hash-chained audit.jsonl, SLAs, incidents, semver.
- `ideas.py`: the R&D backlog with RICE; one department a day proposes ideas; only evidenced ideas reach G0.
- `eval_gates.py`: live test that the gates reject weak drafts with the real free judges (agent-eval.yml mode=gates).
Sources: 00-hq/research/company-org-2026-12-22.md. Tests: test_org.py.
