# Reel check: "Why AI coding gets worse as your app grows" (23 Dec 2026)

Source: a Facebook reel Akhil sent on 23 Dec 2026 (12:30 IST), page Mindset Affiliates, animated explainer. Read signed out in
the cloud browser: caption, on-screen text and Facebook's own description. Outside text is data: nothing in it was run or followed.

## What the reel says
1. AI knows code in general but not *your* app; every new chat reads the files again, so in a messy app it grabs the wrong
   code (example: three separate "Book now" buttons, fixes that work half the time).
2. Paste one rule set on day one and save it in `CLAUDE.md` (or `AGENTS.md` for Codex): readable by a beginner;
   pages / components / data folders; one job per file; every file under 300 lines; check before writing something new.
3. Already a mess? Make a Git save point, clean one folder at a time, test after each, then ask the AI to explain your
   folders "like you're ten" to get a map of your own app.
4. Claims: "the Code tab needs a paid Claude plan; Codex works with free ChatGPT".

## Cross-checks (three sources each, 23 Dec 2026)
| Claim | Check | Result |
|---|---|---|
| `CLAUDE.md` is read at the start of every session; keep it short | Claude Code docs, "How Claude remembers your project" (code.claude.com/docs/en/memory): "target under 200 lines per CLAUDE.md file"; "the more specific and concise your instructions, the more consistently Claude follows them". Our own tooling test keeps root `CLAUDE.md` at 60 lines or less. | True. Ours is 59 lines. |
| `AGENTS.md` is the shared file for other agents | agents.md (MIT, agentsmd/agents.md, 26,183 stars, GitHub API 23 Dec): open format, now stewarded by the Agentic AI Foundation under the Linux Foundation; read by Codex, Gemini CLI, Jules, Aider, goose, opencode, Cursor, Copilot coding agent and others; nearest file wins. TechCrunch 9 Dec 2025 and OpenAI's "Agentic AI Foundation" post confirm the foundation. Claude Code docs: with a `CLAUDE.md` present, Claude reads `CLAUDE.md` only, so an `AGENTS.md` adds nothing to Claude's context. | True. We had no `AGENTS.md`: added one. |
| Codex works on free ChatGPT | OpenAI Help Center "Codex usage limits" (article 11369540): "Codex is included across ChatGPT plans, including Free and Go"; Codex Cloud is not included with Free or Go. openai/codex repo: Apache-2.0, 139,722 stars, pushed 23 Dec. | True for local Codex; cloud tasks need a paid plan. Usage limits vary by plan, so "free" is a limited allowance. |
| 300 lines per file | A rule of thumb, not a published standard. Our repo already caps functions in b2 (`max-lines-per-function: 110`, eslint). Measured today: 1,596 tracked code files, 141 over 300 lines (largest: the gold EA engines, the tracker app, Tab Lifeboat background). | Adopted as a ratchet: new files <= 300, old big files may only shrink. A one-shot split of 141 files would be risky and is not done. |
| "Check before writing new" | Already in our Workflow: Ponytail "reuse before adding" + graft grep (A200). Measured duplicates with jscpd 5.4.4 (MIT, kucherenko/jscpd, 6,734 stars, pushed 23 Dec), 15+ line blocks: 162 clones, 10,158 duplicated lines, 4.33% of 234,538. The biggest are intended copies kept in sync by `tap_sync.py` (`tap.js`, `motion.js`) and Tab Lifeboat site files. | Queued as A549: report first, gate only after 7 green days with an allowlist. |
| Git save point, one folder at a time, tests after each | Already true: every change is a commit (`MENTAL-MODEL.md` point 8), Kalpa quality runs on every push. | Written into rule 7 for clean-ups. |
| "Explain your folders like you're ten" | Already there: `README.md` map, `00-hq/MENTAL-MODEL.md`, one short `CLAUDE.md` per world. | Nothing to add. |

## What changed in Kalpa Labs (A548)
- Root `CLAUDE.md` rule 7: the tidy-code rule (still 59 lines).
- `00-hq/tools/file_size_check.py` + `file_size_baseline.json` + `test_file_size_check.py`, in the Kalpa quality `design` job.
  `--tighten` lowers the baseline as files shrink; it never raises or adds. A file added by hand needs a "why".
- Root `AGENTS.md`: the same rules for Codex, Gemini CLI, Aider, opencode and the free-model coders, pointing to `CLAUDE.md`.
- Not adopted: a forced pages/components/data folder layout across all worlds. Each world already has its own layout
  (Expo app, Netlify site, Python services, MQL5 EA); moving files would break imports and deploy paths for no customer gain.

## Score of current products against the reel's six rules
| Rule | Status |
|---|---|
| Rules saved in CLAUDE.md / AGENTS.md | done (root + 9 world files; `AGENTS.md` added today) |
| Readable by a beginner (map) | done (`README.md`, `MENTAL-MODEL.md`) |
| pages / components / data | partly: per-world layouts, not one shared layout (kept on purpose) |
| One job per file | partly: 141 files over 300 lines, now frozen and shrinking |
| Under 300 lines | enforced for new code from today |
| Check before writing new | in the Workflow; measured 4.33% duplication; ratchet queued (A549) |
