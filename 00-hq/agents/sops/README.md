# Role SOPs (A479, 11 Dec 2026)

Kalpa's own role sheets, used by `runner.py` as the agent's playbook when a task names them (`playbook: "<file name>"`).
Each one follows the MetaGPT pattern (Hong et al. 2023, arXiv 2308.00352: standard operating procedures written into the
prompt cut errors that pile up between agents) and the agency-agents shape (deliverable + success measure):
inputs it may use, steps, the exact output, and what makes it fail. They add roles a real company has and Kalpa's team
lacked: bookkeeping, legal check, product manager, code security review. All drafts are held for Akhil; no agent sends,
posts, pays or files anything.

| File | Agent | Kind (model route) |
|---|---|---|
| bookkeeper.md | Nidhi | extract |
| compliance-checker.md | Nyaya | review |
| product-manager.md | Disha | reasoning |
| security-reviewer.md | Probe | code |

**Legal and advisory teams (A491, 13 Dec 2026, Akhil: "create new team of legal agents ... assign advisory team as well ... 24*7").**
They run in their own queues (`00-hq/tasks/legal.json`, `advisory.json`) on the same 24/7 `agents.yml` schedule. Legal SOPs cite only
`00-hq/agents/legal/CHECKLIST.md` (L1-L30); advisory SOPs end in RECOMMEND / DON'T / INSUFFICIENT DATA with sources.
`team_checks.py` checks both in code before the judge (quotes must be in the file, sources must exist, maths must add up).

| File | Agent | Kind (model route) |
|---|---|---|
| legal-reviewer.md | Vidhi | legal |
| legal-pages-keeper.md | Niti | legal |
| claims-checker.md | Satya | legal |
| sebi-data-guard.md | Raksha | legal |
| decision-brief.md | Mantri | advice |
| pricing-analyst.md | Mudra | advice |
| competitor-analyst.md | Spardha | advice |
| unit-economics.md | Ganit | advice |
| growth-analyst.md | Prachar | advice |
