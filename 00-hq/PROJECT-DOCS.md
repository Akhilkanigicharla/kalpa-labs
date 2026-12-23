# The 15 project docs: where each one lives in Kalpa Labs

Source: Akhil's reel "Vibe coders, create these 15 .md files before you start working on your project" (anurag.builds),
shared 17 Dec 2026 as a standard going forward. Kalpa already had most of them under other names, so this page maps each
one to its real file instead of making copies that drift. The five that were missing were written on 17 Dec 2026.
`python3 00-hq/tools/test_project_docs.py` checks that every file named here exists and that every world's `CLAUDE.md`
keeps its required sections.

| # | Reel file | What it is for | Kalpa file |
|---|---|---|---|
| 1 | CONSTRAINTS.md | the strict list of what may not be touched, added or done | root `CLAUDE.md` Rules 0-12 + each world's `CLAUDE.md` "Rules and gotchas"; licences `00-hq/research/BRIEF.md` |
| 2 | ARCHITECTURE.md | map of the stack and data stores | `00-hq/design/architecture.md` + `00-hq/quality/ENGINEERING-CHECKLIST.md` "Hosting map" |
| 3 | DECISIONS.md | why a choice was made, not only what | `00-hq/DECISIONS.md` (new) + dated entries in `00-hq/log/` |
| 4 | FLOW.md | how user data moves across APIs, logins and state | `00-hq/FLOW.md` (new) |
| 5 | CLAUDE.md / AGENTS.md | stack conventions and AI instructions | root `CLAUDE.md` (8 sections: Project, Commands, Structure, Style, Rules, Workflow, Gotchas, Done means) + one per world; root `AGENTS.md` gives non-Claude agents the same rules (23 Dec 2026) |
| 6 | HANDOVER.md | living context so a fresh session picks up at once | `00-hq/HANDOFF.md` + each world's HANDOFF-*.md + the day's log |
| 7 | CHECKLIST.md | hard checks before a change is approved | `00-hq/design/ENGINEERING-CHECKS.md` (123) + `00-hq/design/UX-PATTERNS.md` (20) + `00-hq/design/SEO-CHECKS.md` (20) + `00-hq/design/DESIGN-POLISH.md` (17); per world design/eng-check.md |
| 8 | BUGS.md | running ledger of regressions, bad AI output and fixes | `00-hq/BUGS.md` (new) + `00-hq/log/incidents/` + lessons (`python3 00-hq/agents/factory.py recall`) |
| 9 | ROADMAP.md | small, scoped tasks one at a time | `00-hq/ROADMAP.md` (A-items) + `node 00-hq/agents/tasks.js next` |
| 10 | ROLLBACK.md | safe ways back when a change goes wrong | `00-hq/launch/ROLLBACK.md` (per live site) + `git revert` recipe there |
| 11 | DEPENDENCIES.md | approved packages, so no hallucinated installs | `00-hq/DEPENDENCIES.md` (new) + `skills-lock.json` + lock files |
| 12 | DIFFS.md | audit trail of approved changes and commits | git history + pull requests (the trail itself) + the day's log in `00-hq/log/` (what and why, with commit hashes) |
| 13 | ENV.template.md | plain-English list of every secret and key | `<world>/.env.example` (names only, generated from the code) + `00-hq/LINKS.md` accounts |
| 14 | MODELS.md | which AI model does which job | `00-hq/MODELS.md` (new) |
| 15 | MENTAL-MODEL.md | plain-English system logic so the owner never loses control | `00-hq/MENTAL-MODEL.md` (new) |

**Rule from 17 Dec 2026:** a new world or product gets the same set on day one: `CLAUDE.md` (Project, Commands, Rules and
gotchas, Done means; Structure when it has more than one code folder), `README.md`, `PLAN.md`, `.env.example` if it reads any
setting, a rollback line in `00-hq/launch/ROLLBACK.md` before it goes live, and its rows in the files above. Decisions,
bugs and model changes are appended to the HQ files, never kept only in a chat.
