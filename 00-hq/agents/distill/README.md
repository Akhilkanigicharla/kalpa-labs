# Skill distillation (A571, 23 Dec 2026)

Akhil's reel (Chase AI, 23 Dec 2026): `sybil-solutions/skill-distill` (MIT, 1,643 stars on 23 Dec; checked on its repo,
AlphaSignal and discuss.pytorch.kr). A frontier model (the **teacher**) does a job well; a cheap open model (the **student**)
then learns the same job from a skill file, tested 3 times per version against the teacher's answer, and the skill is fixed
where the student first went wrong, until it matches. After that, the free model does the job and Claude is not needed.

We did not run their code. `distill.py` is our own port inside the agent runner, so the student is the live agent exactly
as it runs (`runner.work()`: same prompt, files, lessons, checks), on free models only.

| Their step | Ours |
|---|---|
| reference session | `cases/<case>/ref-*.md`: the teacher's answer, written from the frozen files only |
| clean starting state | `cases/<case>/` holds a frozen copy of the files the job reads |
| acceptance list + checks.sh, checks must pass on the reference | `case.json` `acceptance` (for the judges) + `checks` (regex); a case whose checks fail on its own reference is refused |
| student skill (Goal, Done means, Steps, Decisions, Don't, Verify) | `00-hq/agents/sops/<playbook>.md`, served as the task's playbook |
| 3 trials per version | `--trials 3` |
| judge: MATCH / CLOSE / MISS / BROKEN, 0-10, first divergence | two free judges of other families than the writer; the stricter verdict counts |
| fix the skill at the first divergence, revert a change that made it worse | a free teacher adds at most 3 general lines; guards refuse case names, copied reference words, rule-weakening lines and a skill over the 2,500-character playbook cap |
| the user makes the final call | the best skill is written to `out/`; it goes live only by a PR Akhil approves (`playbook` in `recurring.json`) |

Run: GitHub → Actions → **Agent skill distill** (case `desk`). Results: `results/<case>-<date>.json` (`SUMMARY` line in the log).
Tests: `python3 00-hq/agents/test_distill.py`.

## Case `desk`: the paper research desk (b7)
The three daily desk jobs (`desk-news`, `desk-fundamentals`, `desk-technicals`) run on free models every weekday. On 23 Dec
the free editor dropped the figures job for a "tested base rate" section it was not asked for, and the accepted news draft
called "below a falling 200-day average" a bull point and missed that two sources give different results dates.
Those are the failures this case teaches away.

## Runs
- 23 Dec 2026, run 51334210341 (`results/desk-2026-12-23.json`): no before/after. The free daily quotas were already used
  (Groq gpt-oss-120b and qwen3.8-27b at the runner's daily cap, Gemini 429, Cloudflare 401, SambaNova 402), so 3 of 18 trials
  got a draft and no judge answered. The code checks still caught one thing: Gemma 4 31B put its private reasoning
  (`<thought>…`) into 2 trend drafts. A run that gets no judgement now ends with exit 3 and writes no skill to `out/`.
  Next: run again after the quotas reset (Actions → Agent skill distill, branch of PR 238).
- 25 Dec 2026, 9:01 AM IST, run 51717507232 (`results/desk-2026-12-25.json`): no answers again. By then the drafting teams
  had used the day's 60% team share (quota_share.py), which an eval run counts against too. Next: 26 Dec 5:32 AM IST,
  2 tries per version and 2 skill versions, started by the one-time timer `agent-distill-timer.yml`.
