# Reel check: AIwithchan "top five Claude skills" (23 Dec 2026)

Akhil sent a Facebook reel at 08:01 IST (AIwithchan, caption "Comment 'claude' for all five skills and set up guides").
Read frame by frame in a signed-out browser (Facebook's sign-in wall cut the last seconds; #1 was still readable).
The install counts are the video's own; GitHub numbers below come from the GitHub search API on 23 Dec 2026.

| Reel rank | Skill | Source repo | Stars, last push, licence | What it does (repo README + reel) | Kalpa today |
|---|---|---|---|---|---|
| 5 (1.2M installs) | frontend-design | anthropics/skills | 211k, 22 Dec 2026, per-skill licences | design rules so pages don't look like generic AI | already available in Claude sessions; covered by the Kalpa design system + vendored design skills |
| 4 (1.7M) | grill-me | mattpocock/skills | 356k, 21 Dec 2026, MIT | asks hard questions about a plan before building | already vendored (`.claude/skills/grill-me`, `grilling`) |
| 3 (1.9M) | hyperframes | heygen-com/hyperframes | 112k, 23 Dec 2026, Apache-2.0 | write HTML, render an MP4 with captions and narration | already used: BotBhai social videos (A118, `01-botbhai/botbhai/social/hfvideo.py`) |
| 2 (2.1M) | agent-browser | vercel-labs/agent-browser | 57k, 22 Dec 2026, Apache-2.0 | browser automation CLI for agents | trial already queued (A522), not run yet |
| 1 | find-skills | vercel-labs/skills (`skills/find-skills`) | 45k, 22 Dec 2026, MIT | finds installable skills with `npx skills find` and checks installs, stars and audits before suggesting | **added**: vendored unmodified into `.claude/skills/find-skills` (A541) |

All five are free (open source; no paid plan needed). Only find-skills was new. Its own text tells the agent to treat
search results as untrusted and never install a skill without the user's yes, which matches Kalpa rule 10;
`npx skills` telemetry is already off in `.claude/settings.json`.
