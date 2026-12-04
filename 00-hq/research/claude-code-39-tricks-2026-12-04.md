# Video: "39 Essential Claude Code Tricks in Just 17 Minutes" (Nate Herk, 4 Dec 2026)

Akhil sent https://youtu.be/hdFfDdPXRVk on 4 Dec 2026.

The transcript couldn't be read from the cloud box: YouTube blocks it, and Firecrawl credits were used up for the day. So this note comes from the description plus the talk the video is built on: Lydia Hallie (Anthropic), "Rethinking Claude Code Best Practices". The talk was cross-checked in two independent write-ups (developersdigest.tech and sean-weldon.com). The 39-trick list itself is **UNVERIFIED** until the transcript can be read.

## Tools named in the video description
| Item | Verdict for Kalpa |
|---|---|
| Clay (500 free leads) | Trial offer, not free on a recurring basis. Skip under rule 1. Our lead lists run in GitHub Actions. |
| Glaido voice-to-text | Free month, then paid. Skip. OpenWhispr (already scanned) is the free option. |
| Hostinger VPS (sponsor code) | Paid. Relevant only to the b7 fixed-IP decision Akhil still owns; no extra action. |
| AI OS template / Skool community | Behind sign-ups. Skip. |

## Talk practices vs Kalpa today
| Practice | Kalpa status |
|---|---|
| Auto mode with plain-English trust settings | Set per session by the app. Nothing to change in the repo. |
| Deny rules for anything you can't take back | **Added 4 Dec:** force push, hard reset, `git clean -f`, `rm -rf` on root/home/repo. We already had `.env`/keys/browser profiles. |
| Hooks with exit code 2 | **Added 4 Dec:** `.claude/hooks/check-edit.py` runs after every Edit/Write. A .py, .json or .js file that no longer parses sends Claude back to fix it. |
| Sandboxing | Cloud sessions are already throwaway machines with no local secrets. Not turned on, so the many network-using workflows don't break. |
| Cloud sessions for long runs; secrets as network secrets | Already how Kalpa works (rule 1, rule 2). |
| Verification points (tests, builds, screenshots) | Already rule 5 and rule 6 (153 checks, quality workflow on every push). |
| CI autofix / merge-when-ready | Not used. We push to main after local tests; quality.yml is the backstop. |
| Orchestrator + threads (Claude Code Projects beta) | Our nearest match is the 300-agent runner plus TEAM.md lanes. |
| Trim CLAUDE.md, drop emphatic "IMPORTANT/NEVER" lines, run the prompt audit | Checked 4 Dec: CLAUDE.md has 0 all-caps IMPORTANT/NEVER/MUST/ALWAYS lines, so there is nothing to trim. |
