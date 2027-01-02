# Token savers: result (A200, 9 Nov 2026)

Trial: `.github/workflows/token-savers.yml` on a copy of the repo in GitHub Actions (Akhil said yes, 9 Nov). Raw numbers: `token-savers-raw.md`.

| Question (what a sprint looks up) | plain `grep -rn` | Graft 0.10.1 `graft grep` |
|---|---|---|
| inbox reply send | ~14,600 | ~2,400 |
| billing void invoice | ~11,700 | ~1,300 |
| agents runner free model call | ~86,700 | ~3,000 |
| tap sweep 44 px | ~39,700 | ~2,100 |
| seo check canonical | ~50,200 | ~650 |

Tokens ≈ characters ÷ 4. Graft built the map of 381 files in 3.6 s with no API key; its `graft/` folder is git-ignored.

**Honest limits:** the grep column is a blunt full search; a careful session greps narrower, so the real saving per sprint is smaller than these 80–98% figures. codebase-memory-mcp 0.12.1 indexed in 4.7 s, but our query calls returned only a ~94-token reply (wrong call format), so it is **not measured yet**; pinned 0.10.7 had a missing release file.

**Decision (Akhil said "yes CLAUDE graft", 9 Nov 01:33):** adopted: make Graft the first code lookup in build sprints, fail-soft, by adding one line to CLAUDE.md step 2. Changing the instructions every session follows needs Akhil's explicit yes (the safety check stopped Claude from editing CLAUDE.md on its own). Keep it only if the next 7 days of `00-hq/log/tokens.csv` show build sprints using at least 30% fewer tokens than the 7 days before.

## 1 Jan 2027: free code indexes on the same 10 questions (Akhil: "Install code graph like find similar product which is free")

Ten real Kalpa code questions, each with a known answer file (`00-hq/tools/lookup_bench.py` on the test branch, run on a
throwaway GitHub machine with no keys). Tokens ≈ characters ÷ 4 of what one lookup returns; "found" = the answer file is in it.

| Tool | Licence | Tokens for 10 lookups | Found | Build |
|---|---|---|---|---|
| plain `grep -rIn` | | 28,048 | 10 | none |
| plain `grep -rIl` (file names only) | | 3,535 | 9 | none |
| Graft 0.10.1 `grep` (in use since 9 Nov) | MIT | 7,578 | 10 | 59 s |
| code-review-graph 2.4.0.1 `search` | MIT | 8,245 | 10 | 56 s |
| CodeGraph 1.6.7 `query` | MIT | 1,702 | 9 | 35 s |
| CodeGraph 1.6.7 `explore` | MIT | 62,413 | 2 | same index |
| codebase-memory-mcp 0.13.0 `search_graph` | MIT | 1,052 | 10 | 37 s |
| universal-ctags | GPL-2.0, used as a tool | 463 | 7 | 2 s |

Through `00-hq/tools/code_lookup.py` (file names first, then the index), measured in a Claude cloud session on the same
questions: codebase-memory-mcp 1,018 tokens, 10 found; CodeGraph 1,359, 10 found; grep names 3,534, 10 found.

**Decision:** codebase-memory-mcp first, CodeGraph second, then Graft, then grep, all behind one command with the switch
`KL_CODE_LOOKUP`. All four tools are free and open source with no paid plan on their own pages (read 1 Jan 2027). Left out:
GitNexus (its licence is not a free one for a company), claude-context (needs a paid vector database and an embedding
key), Serena (no one-line lookup to measure; it works as a server inside an editor), ctags (needs `sudo` to install, which
cloud sessions may not use, and it misses file-name questions).

**Honest limits:** this measures lookups, not whole build sessions. The only end-to-end figures published are not
encouraging: a 40-run test on another repo found CodeGraph cut tokens by 22.6% and raised cost by 6.8% (dev.to, Jun 2026),
and a vendor-run benchmark found no measurable saving for CodeGraph or code-review-graph (Tokenade, Oct 2026). Graft's
promised 30% never showed in `00-hq/log/tokens.csv` either. So this stays only if the log shows fewer tokens a step over
the 7 days after it goes in. The November note above called codebase-memory-mcp "not measurable": that was a wrong call
format on version 0.12.1; with the flags its help prints it answers all 10.

Risks read in the source (1 Jan 2027): codebase-memory-mcp downloads a ready-built program from its own GitHub release and
checks it against the release's SHA-256 list (so it is as trustworthy as that release), starts a small background helper
that stops when idle, keeps about 230 MB in `~/.cache`, and sends no usage reports. CodeGraph sends anonymous usage
reports unless told not to; `code_lookup.py` switches them off on every call.

## 1 Jan 2027, evening: all savers on against off, and where Claude's tokens go (Akhil: "what if we used that at full potential", "Not only Claude both Claude and antigravity")

Two real code questions about this repo, each answered once without the savers and once with them (code_lookup.py first, no whole files, several commands a step, answer under 120 words), by fresh helpers. Numbers are the helper tool's own counts.

| Job | Without: tokens, steps | With: tokens, steps |
|---|---|---|
| Daily cap, retired rounds, lookup order | 187,178, 8 | 175,206, 5 |
| Groq cap, legal's oldest lane, Google's reset | 206,311, 11 | 181,504, 10 |
| Both | 393,489, 19 | 356,710, 15 |

9% fewer tokens, 21% fewer steps. Answers right: 6 of 6 without, 5 of 6 with (one named the wrong function). Two jobs are a small sample.

Why the saving is small: a Claude work session is already large before any work. Three sessions that each did a 3-step task ended at 316,164 (24 Dec), 370,501 and 373,373 tokens (1 Jan) of context, and every step reads all of it again. Of 24.1 billion tokens in 134 sessions since 10 Dec, 97% was context read again, 2.3% new input and 0.26% written. Savers that trim lookups, file reads and answers reach only the part above the start load.

What this means for the rules: fewer steps matter more than shorter text; a restart in a fresh session pays only above about 450,000 tokens; plugins and connected apps are a small part of the start load (an estimated 19,000 tokens for the 32 with no clear sign of use, by text size).

Not measured: TokenEconomizer (a Claude Code plugin for a local computer; not usable in cloud sessions), Antigravity (it shows only quota left, no token counts).
