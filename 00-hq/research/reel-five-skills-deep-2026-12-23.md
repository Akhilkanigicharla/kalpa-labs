# Deeper pass: AIwithchan "top five Claude skills" reel (A544, 23 Dec 2026)

Akhil sent the same Facebook reel twice (08:01 and 11:22 IST) and asked to "go deeper". The first pass is
`reel-five-skills-2026-12-23.md` (A541, PR 208: find-skills vendored). This pass read the reel again frame by frame,
checked every number against two outside sources, read each skill's code, and looked for higher-ranked skills next to
the five.

## 1. What the reel shows, frame by frame

Read signed out in the cloud browser, 16 frames about 3 s apart. Facebook's sign-in wall covers the video at about
0:45, during the find-skills demo, the same place as the first pass; nothing after it can be read without an account.

| Time | On screen |
|---|---|
| post | Creator AIwithchan, original audio. Caption: "Comment 'claude' for all five skills and set up guides" #claude #aitools #claudecode. 86 reactions, 24 comments, 11 shares (11:23 IST). |
| #5 | Card `frontend-design` · `anthropics/skills` · "1.2M installs+". Demo: a "NORTH/STUDIO — Design that feels made." site on desktop and phone. Line: "design components that actually look…" |
| #4 | Card `grill-me` · `mattpocock/skills`, counter rising 0.9M → 1.7M. Demo chat: "Here's my plan: a booking app…", then Claude asks "Who is this for?", "What does done look like?", "What happens if the API fails?", "Mobile too, or desktop only?"; badges "GAPS LEFT: 0" and "Full picture, then it builds". |
| #3 | Card `hyperframes` · `heygen-com/hyperframes`, 1.8M → 1.9M, tag "Viral in the last 3 months". Demo: `video.html` with `<captions/> <narration/> <animation/>` → "rendering 93%" → `video.mp4`. Line: "a fully rendered video". |
| #2 | Card `agent-browser` · `vercel-labs/agent-browser`, 2.1M, "from Vercel". Demo: Claude fills a quote form on a sample supplier site (name, email, quantity 250) and pulls a price table (bolts, hinges, brackets, shipping 3 days), label "CLAUDE DRIVING". |
| #1 | Crown, card `find-skills` · `vercel-labs/skills`, "#1 OVERALL", 4.8M. Line: "So whenever you need to… you just ask Claude 'Use fin[d-skills]…'", badge "FIND ANY SKILL". Sign-in wall from here. |

No terminal commands, settings or extra repos appear in the readable frames. The "set up guides" are only sent to
people who comment; commenting would be a public post in Akhil's name, so it was not done, and the guides add nothing
the repos' own READMEs don't say.

## 2. The numbers, checked against two other sources

| Skill | Reel | skills.sh all-time board (fetched 23 Dec 2026, 08:05 IST) | Skillselion / dev.to (data of 29 Jul 2026) | GitHub (search API, 23 Dec 2026) |
|---|---|---|---|---|
| find-skills | #1, 4.8M | #1, 4.9M | #1, 2.72M | vercel-labs/skills 44.7k stars, MIT, pushed 22 Dec |
| agent-browser | #2, 2.1M | #2, 2.2M | #4, 591k | vercel-labs/agent-browser 56.7k, Apache-2.0, pushed 23 Dec; npm 0.45.1 |
| hyperframes | #3, 1.9M | #4, 2.0M (hyperframes-cli #3, media-use #5, hyperframes-registry #7 from the same repo) | not in top 10 | heygen-com/hyperframes 112.4k, Apache-2.0, pushed 23 Dec; latest tag v0.10.63 |
| grill-me | #4, 1.7M | #6, 1.8M | #3, 691k | mattpocock/skills 355.6k, MIT, pushed 21 Dec |
| frontend-design | #5, 1.2M | #12, 1.3M | #2, 716k | anthropics/skills 211k, per-skill licences (frontend-design: Apache-2.0 in its folder), pushed 22 Dec |

The reel's numbers match the live board within a few weeks of growth. Its "top five" is a pick, not the board's top
five: it leaves out the other hyperframes skills and Matt Pocock's grill-with-docs (#8, 1.5M), both above
frontend-design. Vercel's own "State of agent skills" (25 Sep 2026) adds that installs are very concentrated (375 skills
hold 62% of installs) and that even the top skill is under 1% of all installs, so install counts show popularity, not
quality.

## 3. Each skill: real source, what it does, and Kalpa today

| Skill | What it does (read in the repo today) | Kalpa before today | Now |
|---|---|---|---|
| find-skills | searches the skills registry with `npx skills find`, checks installs and audits, never installs without a yes | vendored in A541 (PR 208) | no change |
| agent-browser | Rust CLI driving Chrome over CDP; short accessibility snapshots with `@eN` refs; `skills get dogfood` gives a QA bug-hunt routine with screenshots and repro steps | trial queued (A522 part 3), never run; Playwright MCP 0.0.83 used for taps | **trial built**: `agent_browser_trial.py` + `agent-browser-trial.yml` compare tokens per page at 390 px against Playwright on our own site, local server only. The browser download is blocked in this cloud session, so it runs in GitHub Actions; the keep rule stays "30% fewer tokens or drop". |
| hyperframes | HTML → MP4 with captions, narration and animation | plugin pinned to tag v0.8.169 (17 Oct 2026); that tag already holds hyperframes-cli, media-use, hyperframes-registry and hyperframes-animation, so every hyperframes skill on the board is loaded | no change; bump to v0.10.x is a separate job (BotBhai social videos call `npx hyperframes@0.8.169`) → **A545** |
| grill-me | one question at a time until no gaps are left, then builds | vendored (`grill-me`, `grilling`); upstream changed two sentences in `grilling` since (sub-agent wording), no behaviour that matters here | no change |
| frontend-design | design-lead brief: ground the look in the subject, plan then review against the brief, a list of five "AI-generated" looks to avoid, one bold element, plain copy rules | **not in the repo** (the first pass called it "available in Claude sessions"; no plugin or folder loads it here) | **vendored** unmodified (Apache-2.0) with `KALPA.md`: process and tells only, colours and fonts stay inside Kalpavruksha (rule 6) |

## 4. Higher-ranked skills next to the five

| Skill (board rank, installs) | Verdict |
|---|---|
| grill-with-docs (#8, 1.5M), mattpocock/skills, MIT | **added** with `domain-modeling` (#18, 1.1M), which it calls. grill-me's questions plus writing down what was settled: decisions to `00-hq/DECISIONS.md`, words to `00-hq/GLOSSARY.md` (its `KALPA.md`), matching the 15 project docs standard of 17 Dec. |
| hyperframes-cli, media-use, hyperframes-registry, hyperframes-animation (#3, #5, #7, #25) | already loaded by the pinned plugin |
| setup-matt-pocock-skills (#13) | not needed: it is the installer for his whole set |
| web-design-guidelines (#23) | already: `web-interface-guidelines` from the MIT source repo (the vercel-labs/agent-skills wrapper has no licence, so it cannot be copied) |
| vercel-react-best-practices (#24) | not now: only the parked JobCard app uses React; same no-licence repo |
| remotion-best-practices (#17) | no: the skills repo shows no licence, Remotion has its own licence, and HyperFrames (Apache-2.0) already does this job |
| tdd, diagnosing-bugs, improve-codebase-architecture (mattpocock) | Kalpa already runs Superpowers `test-driven-development` and `systematic-debugging`; architecture reviews go through `ponytail-review` and EGM. Not added, to avoid two rulebooks for one job. |

## Checks
`python3 00-hq/tools/test_vendored_skills.py` (pins, licences, Kalpa rules files, THIRD_PARTY rows, no `agents/`
folders) and `python3 00-hq/tools/agent_browser_trial.py --self-test`.

## 5. agent-browser trial result (A522 part 3)

`agent-browser-trial` run on PR 211, commit `3b07e22`, 23 Dec 2026 (GitHub Actions, ubuntu-24.04, agent-browser 0.45.1,
Playwright 1.56.0, our own site on a local server at 390 x 844). Tokens = characters / 4.

| Page | agent-browser `snapshot -i` | agent-browser full | Playwright ARIA |
|---|---|---|---|
| / | 669 | 1,547 | 1,371 |
| /kits/ | 294 | 1,144 | 1,050 |
| /botbhai/ | 378 | 1,208 | 1,832 |
| /chat-vault/ | 325 | 1,461 | 1,177 |
| /privacy.html | 977 | 7,500 | 6,541 |
| /refunds.html | 934 | 1,928 | 2,454 |
| **All** | **3,577** | 14,788 | 14,425 |

`snapshot -i` needs 75% fewer tokens than Playwright's snapshot; the keep rule was 30%, so agent-browser is **kept** for
tap sweeps. Read it fairly: full tree against full tree the two are about equal (14,788 vs 14,425), so the saving comes
from agent-browser's interactive-only mode, which lists exactly what a tap sweep presses. Playwright MCP has no such
mode in 0.0.83. Not measured yet: whether a whole sweep (snapshot, tap, snapshot again) keeps the same ratio; the
Playwright tap sweep stays the gate in CI until a sweep written for agent-browser shows the same findings.
