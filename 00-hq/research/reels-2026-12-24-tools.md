# Reel tools, 24 December 2026 (A622)

Akhil sent 10 Facebook reels (8:51 to 9:11 PM IST) and asked for their repos and Claude skills to be set up for Claude Code and used across every world. Reels were read signed out in a cloud browser; Facebook's login wall cuts each one at about 60 seconds, so the "top 10 repos" reel shows only 4 of its 10 (three of its top six are still unknown). Stars, licence and last push are from GitHub's search API on 24 Dec 2026. "Read" means the code was read at that commit before anything ran. Nothing was installed on Akhil's PC and no account was opened.

## Added in A622
| Tool | Repo, commit | Licence | Where it lives | Who uses it |
|---|---|---|---|---|
| Prompt Master | nidhinjs/prompt-master `b9f82f6` (17.4k stars) | MIT | `.claude/skills/prompt-master/` | Claude sessions writing prompts for the free agents (`00-hq/agents/`), the builder and image/video tools, all worlds |
| Brag (slim) | latent-spaces/brag `51a7c5a` (24.8k) | MIT | `.claude/skills/brag-slim/` | One launch video per product, all worlds; shown to Akhil before any use |
| Instagram Agent Skill | Jakeschincariol/instagram-agent-skill `d03c56b` (14.3k) | MIT | `00-hq/vendor/instagram-agent-skill/`, `00-hq/marketing/ig_lint.py` | Marketing team: every product's reel and post drafts are checked before the approve-or-skip queue |
| Copywriting set (7 skills) | coreyhaines31/marketingskills `52e78c7` (68.3k) | MIT | `00-hq/vendor/marketingskills/skills/` | Page copy, store listings, prices, launches and posts in every world |
| FFmpeg Skill | kajisho5/ffmpeg-skill `1613a31` (18.7k) | MIT | fetched at the pin by `00-hq/tools/ffmpeg_skill.sh`; skill `.claude/skills/video-edit/` | Shorts, reels, store videos and demos in every world; checked in Actions by `reel-tools-check.yml` |

## Already in the repo before today (checked again 24 Dec)
| Tool | Where | Note |
|---|---|---|
| humanizer (blader/humanizer, MIT) | `.claude/skills/humanizer/` | Pin stays at `0ef9fe5`: newer versions let it add facts with no source |
| claude-video (bradautomates/claude-video, MIT) | `.claude/skills/video-watch/` | Files Akhil sends only |
| line-art-animation (JDhruv14, MIT) | `.claude/skills/line-art-animation/` | Kalpa colours |
| Cloudflare security audit (MIT) | `.claude/skills/security-audit/` | Our own code only |
| unslop (heydamir, CC BY 4.0) | `.claude/skills/unslop/` | Credit kept |
| hallmark (Nutlope, MIT) | `.claude/skills/hallmark/` | Locked to our design system |
| HyperFrames (heygen-com, Apache-2.0) | plugin pin in `.claude/settings.json` | A545 (bump) still open |
| Claude SEO (AgriciDaniel, MIT) | `00-hq/vendor/claude-seo/` | A126 |
| Impeccable (pbakaus, Apache-2.0) | our port of its 63 rules runs in `quality.yml` | Its hooks and extension are not installed |
| i-have-adhd (ayghri, MIT) | adapted as `.claude/skills/short-answers/` | |
| last30days (mvanhorn, MIT) | own code in `whatpeoplesay.yml` (A197) | C72 still waits on Akhil for the outside engine |
| Skill Creator (anthropics/skills) | `00-hq/vendor/superpowers` writing-skills does this job | Also in Akhil's Claude app already |
| NVIDIA models (Nemotron) | `00-hq/agents/runner.py` through the OpenRouter key | No NVIDIA key is used by any workflow; NVIDIA's own FAQ says its hosted catalog is for evaluation and prototyping only |

## Not added, and why
| Tool | Reason |
|---|---|
| t3code (pingdotgg, MIT, 110.6k) | A desktop app that drives coding agents from a phone; it needs a computer left on, and Akhil's can't be |
| archify (tt-a1i, Apache-2.0, 113.9k) | Same job as our own `diagrams` skill; 2,550 files |
| Planning with Files (OthmanAdi, MIT, 28.8k) | Runs hook scripts on every tool call (213 shell files); the roadmap, the daily log and Superpowers plans already keep work in files |
| Understand Anything (MIT, 97.5k) | Measured in A341: costs more tokens than it saves; graft stays |
| claude-mem / Mem Search (Apache-2.0, 124k) | Third-party memory, rule 12; dropped after the A207 trial |
| Obsidian skills (obsidianmd, MIT, 59.8k) | Clean, but nothing in the company uses Obsidian |
| Jason Harness (reply-team/jason-ai, MIT, 311) | Needs a Reply.io account and a desktop install; our sales desk does this job |
| Magpie (yetone, MIT, 51.9k) | Pools paid subscriptions into other tools: needs paid plans and can break those plans' terms |
| claude-animated-shorts (mromidev, MIT, 7.6k) | Needs Remotion (already ruled out) and ships 58 frames taken from other creators' shorts |
| Instagram "autopilot" claims | No tool that posts, follows or comments by itself is used: that breaks Instagram's terms. The skill added above only drafts and checks |
| sherlock (120k) | Finds people's accounts by username: looking people up is not something we do |
| OpenMausBot (Apache-2.0, 33.2k), mandy (GPL-3.0) | A chat bot with its own virtual machine, and a game port taken down once already: no use here |
| Freefall | A Mac voice app; Akhil is on Windows and nothing runs on his PC |
| Full /brag | 265 bundled music and sound files; the slim skill does the job without them |

## Open
- **OpenFilm** (openfilm/openfilm, MIT, 11.2k, `652e0b2`): only its README was read. Its music, sound and template library needs a licence read before any of it is used in a public video (A623).
- **Wan 2.2** (Wan-Video/Wan2.2, Apache-2.0, 20.7k): needs a graphics card. GitHub's free runners have none and the Hugging Face connector could not run a Space from the session. Try it in a free GPU slot (A624).
- **Reel "10 fastest growing Claude repos"** (Charles J Dove): ranks 6 to 1 are behind Facebook's login wall. Named in its caption: Cloudflare audit, HyperFrames, Claude SEO (all already here). Three are unknown.
