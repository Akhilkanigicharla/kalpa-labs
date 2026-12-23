# Reel check 19 Dec 2026 (09:50 IST): "5 design plugins for Claude Code" (A510)

**Answer first:** of the five tools, Playwright MCP is already in use, and Vercel's Web Interface Guidelines and the DESIGN.md format are now in the repo. Impeccable's detector is the one real new gain, but running it was blocked in this session, so it waits on Akhil's yes. Taste Skill stays parked.

Reel: Facebook share link from Akhil, page hayder.developer (public; 2.2K reactions, 3.1K comments, 414 shares when read 19 Dec 04:25 UTC), read frame by frame logged out. Caption: "Don't start vibe coding with Claude Code until these 5 design plugins are in", ends "Comment DESIGN and I'll DM you". No links.

| # | What the reel shows | Repo (checked on GitHub 19 Dec 2026) | Stars | Licence | Kalpa verdict |
|---|---|---|---|---|---|
| 1 | "Design systems of 73 real sites", `@stripe/DESIGN.md use this design system` (no name card; the DESIGN.md collection matches) | VoltAgent/awesome-design-md | 142,549 | MIT (collection notes it claims no ownership of the brands) | **Format adopted, content not.** Copying Stripe's or any other brand's look breaks CLAUDE.md rule 6 and trades on their trade dress. We now ship our own `00-hq/design/DESIGN.md` in the same 9-section format, generated from tokens.css. |
| 2 | `/impeccable audit`, "59 rules", design score 100 | pbakaus/impeccable (npm `impeccable` 4.13.16) | 128,192 | Apache-2.0 | **Detector: proposal waiting for Akhil.** README today: 63 fixed rules, no AI, no key; `npx impeccable detect` gives SARIF/GitHub annotations. Telemetry now asks first and `DO_NOT_TRACK=1` turns it off; the agent hook still runs outside tool approval, so no skill or hook install. Running it here and adding it as a report-only step in `ui-audit.yml` were both blocked by this session's safety check. |
| 3 | Taste Skill, "Leonxlnx · 94k", Bold / Motion / Density sliders | Leonxlnx/taste-skill (v2.6.0) | 131,066 | MIT | **TRY LATER (unchanged).** Its style selector picks new looks, which fights the one Kalpa system (rule 6); the 2.6 build is now offline (Node 22 + local browser review). README carries paid sponsor slots. |
| 4 | "Web Design Guidelines · vercel-labs · agent skill" ("Hit target is 18px. Expand it to ≥ 24px") | Rules: vercel-labs/web-interface-guidelines `command.md` @ `434b7f9` | 1,425 | MIT | **ADOPTED** as `.claude/skills/web-interface-guidelines/` (rules file unmodified, sha256 checked by `00-hq/tools/test_web_guidelines_skill.py`). The wrapper in vercel-labs/agent-skills (36,098 stars) has **no licence file**, so it was not copied; SKILL.md and KALPA.md are ours. Kalpa's 44 px targets beat the guide's 24 px. |
| 5 | Playwright MCP, "Microsoft · 38k": Claude screenshots its own page in a real browser | microsoft/playwright-mcp | 41,222 | Apache-2.0 | **Already ADOPT** (TOOLKIT row 40, `docs/toolkit/claude-setup.md` 3a). Playwright already runs the 390 px tap sweep and `ui-audit.yml` in CI. Nothing new. |

## What changed in the repo (A510)
- `.claude/skills/web-interface-guidelines/` (SKILL.md, KALPA.md, SOURCE.txt, LICENSE, references/command.md) + row and licence in `.claude/skills/THIRD_PARTY.md`.
- `00-hq/design/DESIGN.md` + generator `00-hq/design/design_md.py` (`--check` fails when tokens.css changes and DESIGN.md wasn't regenerated) + `00-hq/design/test_design_md.py`. Both tests run in quality.yml (design job).

## Waiting on Akhil
- **Impeccable detector in CI** (report only, never a gate): one step at the end of `ui-audit.yml` running `npx -y impeccable@4.13.16 detect <each built site folder>` with `DO_NOT_TRACK=1 IMPECCABLE_OFFLINE=1 IMPECCABLE_NO_UPDATE_CHECK=1` and npm scripts off, findings into the run summary. Runs only when ui-audit runs (Mondays, ui/** branches, or by hand). Needs his yes because this session's safety check stopped it.

## Sources
- GitHub API search, 19 Dec 2026 (stars, licences, last push); READMEs at raw.githubusercontent.com on main, read 19 Dec 2026.
- npm registry `impeccable` latest = 4.13.16, Apache-2.0, platform binaries as optional dependencies, no postinstall (read 19 Dec 2026).
