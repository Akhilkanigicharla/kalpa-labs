# Reel 23 Dec 2026: "Your Claude setup might be the reason Claude feels dumb" (Miguel Ferreira)

Akhil sent it at 14:30 IST (Facebook reel 29313578298312947, public, 191 reactions, 139 comments, 20 shares).
Read frame by frame in the cloud browser (not logged in; the sign-in wall came after one loop). Not one of today's
already-handled reels (top five skills, 5 connectors, 12 things before your first user, impeccable, tidy code PR 213,
4H/1H/15M/5M PR 214, Graphify PR 218).

## What the reel shows
- Frames: a "Your Claude: Sharp ↔ Dumb" gauge ("making it dumber"); "Most setups: bloated prompts, context used" with a
  CLAUDE.md that says "IMPORTANT: you MUST always…"; "Your rules vs the model: Claude → NEVER / ALWAYS / MUST, ~~helping it~~"
  ("instead of helping it"); "The real repo · 18 Dec 2026: anthropics/skills ★ 210k" ("over 25,000"); an "Audit report"
  card listing *Pressure language*, *Prohibition lists*, *Padding + repetition* ("bad habit", "points out every…");
  end card: a DM with "claude-api, the official skill" + "Setup guide: install + run the audit" ("in your DMs").
- Caption: add Anthropic's `claude-api` skill to Claude Code, run `/claude-api prompt-audit`; it reads CLAUDE.md, skills,
  commands and subagents, flags shouting in capitals, long "never" lists, padding and contradicting rules, and gives a report
  with file and line plus a proposed fix; it only edits when told to. `/claude-api harness-audit` checks agent code.
  "Comment SMART and I'll send you…" (comment bait: not done, it needs a Facebook account and a public post).
- No other tool, repo or model is shown. Not about gold trading, so nothing for the gold quant brain thread.

## Each claim, checked (23 Dec 2026)
| Claim | Source 1 | Source 2 | Source 3 | Verdict |
|---|---|---|---|---|
| `prompt-audit` and `harness-audit` are in Anthropic's free `claude-api` skill | GitHub code search: `skills/claude-api/shared/prompt-audit.md` and `harness-audit.md` in anthropics/skills | Commit f6656c12, 13 Aug 2026 "Update claude-api skill: prompt-audit subcommand (#1557)" | The skill bundled in this Claude Code build lists both subcommands | **True** (since August, not new) |
| Licence | `skills/claude-api/LICENSE.txt`: Apache-2.0, © 2026 Anthropic, PBC | — | — | Free; patterns may be adapted with credit |
| anthropics/skills ★210k, 24.5k forks | GitHub API 23 Dec: 211,070 stars, 24,642 forks, pushed 22 Dec | — | — | **True** |
| Old prompts make new models worse; soften "CRITICAL: You MUST…" | platform.claude.com Prompting best practices: newer models "might now overtrigger. The fix is to soften any aggressive language" | Same page, migration list: "Tune anti-laziness prompting… reduce that guidance" | prompt-audit.md Group 1a | **True** |
| "Anthropic admitted most setups are broken" | Not said in any of the three sources | — | — | **Overstated** (the docs say old prompting can over-apply, not that most setups are broken) |
| "Over 25,000 developers used it in one day" | No source found | — | — | **Unverified** |

## Kalpa today vs the reel
- Kalpa's Claude-read files are already lean on the reel's three habits: 0 caps pressure words, 0 "think step by step",
  0 boosters across the 10 CLAUDE.md files, our own `.claude` skills and the two skills we sell (map-story, chart-story).
  The reel's habits are what the free check below now blocks from coming back.
- `harness-audit`: not applicable. Nothing live calls Claude (`test_no_claude_runtime.py`, Akhil 19 Dec 2026); the agent
  runner uses free OpenRouter / Groq models, and Anthropic's guide is about Claude models.
- `00-hq/agents/skills` (free models) are scanned too but only WARN, for the same reason. Vendored skills are not touched.

## Prompt audit of the Claude-read files (target: Claude Opus 5.5, the model Claude Code runs here)
Scope: `CLAUDE.md` + 9 world `CLAUDE.md` files, `AGENTS.md` (read by other agents, not Claude), own skills `short-answers`,
`diagrams`, product skills `map-story`, `chart-story`. Not read: `.claude/settings.json`, hooks, `.env`/credential files
(outside the audit by its own rule). Git history: shallow clone, so no blame; findings rest on the repository itself.
This audit did not run your code or prompts, so it has not measured what any change does. Test each change before relying on it.

| # | Location | Evidence | Pattern | Why | Confidence | Action |
|---|---|---|---|---|---|---|
| F1 | CLAUDE.md:32 | "The Kalpa standard = 200 checks … 143 engineering checks" | Group 2, volatile specifics | ENGINEERING-CHECKS.md has 147 rows (144–147 added 22–23 Dec), so the count is already wrong | High | rewrite: no count, point at the file's header; name rows 144–147 |
| F2 | CLAUDE.md:14 | "the map of HQ + seven worlds" | Group 2, contradiction | Line 5 of the same file and README's table list eight worlds (b8 added 12 Nov, VISION.md) | High | rewrite: "HQ + eight worlds (b1–b8)" |
| F3 | CLAUDE.md:22 | "lists of 5 items at most (adapted from the MIT i-have-adhd skill). Plain, short English." | 1i, blanket writing-style rule | Written for replies to Akhil but unscoped, so it also reaches docs, checklists and customer pages (a 147-row checklist can't be 5 items) | Medium | rewrite: add the scope sentence, keep Akhil's rules |
| F4 | CLAUDE.md:49, :56 | "fetch + rebase, then push to `main`" | Group 2, conflict with practice | Reel and fix work now lands as draft PRs that wait for Akhil's merge (PRs 211, 213, 218); which one is current is Akhil's call | — | flag |
| F5 | CLAUDE.md:44 | "Kept only if `00-hq/log/tokens.csv` shows build sprints using 30% fewer tokens over 7 days" | 1d, unenforced / time-sensitive | The 7-day window ended 16 Nov (A200); token-savers.md records no result, though A341 (27 Nov) says "graft stays" | — | flag: record the result or drop the condition |
| F6 | 02-jobcard/CLAUDE.md:7 vs 02-jobcard/apps/CLAUDE.md:7 | "Paid unlocks go through the HQ checkout" vs "three private prototypes… None is live" | Group 2, contradiction | Loaded together for work in `apps/`; Photo Studio launch is PR 157 (open), so "none is live" may still be true | — | flag |

Clean (no finding): `short-answers` (already scoped to replies to Akhil), `diagrams`, `map-story`, `chart-story` (steps
only where order is fragile, every rule carries its reason, trigger text is routing text), the world files' repeated
rule 10 (deliberate, with its reason: "this file can be read on its own").

**Proposed diff** for F1–F3: `00-hq/research/reel-prompt-audit-2026-12-23.claude-md.patch` (3 hunks, one finding each;
`git apply` it). Not applied: changing CLAUDE.md needs Akhil's yes (token-savers.md, 9 Nov 2026). Roadmap A554.

## What was built (A553)
`00-hq/tools/prompt_cruft_check.py` (stdlib, no model, no install) runs a safe subset of prompt-audit's greppable signals on
every push (Kalpa quality, design job): caps pressure words (3+ per file), reasoning scaffolds, generic boosters,
grammar-dropping style rules, retired Claude model names; plus two stale-count checks (engineering checks vs the file's rows,
"HQ + N worlds" vs world folders). Claude-read files FAIL on a signal; stale counts and free-model skills only WARN.
Today: 135 files, 0 FAIL, 2 WARN (F1, F2; both go away with the A554 patch). Tests: `test_prompt_cruft_check.py` (9).
Credit: signal patterns adapted from anthropics/skills `skills/claude-api/shared/prompt-audit.md` (Apache-2.0, © 2026 Anthropic, PBC).

## Sources
- https://github.com/anthropics/skills (API, 23 Dec 2026) · `skills/claude-api/LICENSE.txt` · commit f6656c12
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
- The reel: facebook.com/reel/29313578298312947 (Miguel Ferreira, public)
