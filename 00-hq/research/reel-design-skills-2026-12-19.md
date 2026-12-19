# Reel check 19 Dec 2026: "3 free Claude Code skills" for design (A508)

**Reel:** Facebook, page "AI Boost Lab" (public), sent by Akhil 19 Dec 09:42 IST; 4.6K reactions, 580 comments, 689 shares when read (04:13 UTC). Read logged out in the cloud browser, frame by frame over two loops. No link in the caption; it asks viewers to comment "design" for a Notion page (not used).

**What the frames show:** three GitHub repo cards over each repo's page, each with a SKILL.md tag.
1. `heydamir/unslop`: "A Claude skill that turns vibecoded, AI-looking UI into a designed interface", 18,325 stars on screen; before/after of an "EmberAI" dashboard with red labels on gradient text, emoji icons, glows and "!!" copy.
2. `kaankiziltug/logo-design-skill` (folder `logo-design`): "Logo ideas, checked against 1,400+ real logos, then a full brand kit", 7,705 stars on screen; grids of app icons and mock-ups.
3. `patch-gg/pixelfx`: "244 pixel art effects, every one a small piece of code. Plus a Claude Code skill to make your own", 8,239 stars on screen; fire ring, waterfall, portal, lightning on a pixel character.

The caption names the first one "Encelope (~20k Stars)"; that name is wrong (the frame and the repo say unslop).

## Checked three ways (frame + GitHub API + the repo's own files, 19 Dec 2026)

| Skill | Frame | GitHub API today (stars, licence, last push) | Repo files read | Verdict |
|---|---|---|---|---|
| unslop | heydamir/unslop, 18,325 | 31,659 stars, CC-BY-4.0, pushed 18 Dec 2026 | LICENSE = CC BY 4.0 full text; 74 commits; since our copy (`a6f121e`, 8 Nov): path-traversal fix in the story server, local-stylesheet read limit in `snapshot.mjs`, Windows paths, CJK and Hebrew/Arabic guides, and a rule not to fill empty proof slots with made-up numbers or quotes | **Already in use since 9 Nov (A198 unslop passes on 6 UIs). Refreshed to `7b01aa9`**, Kalpa rules kept. |
| logo-design | kaankiziltug/logo-design-skill, 7,705 | 9,615 stars, MIT, pushed 7 Dec 2026 (v1.4.5) | README + LICENSE + TRADEMARKS.md: skill text, scripts, templates, catalog = MIT; the 1,432 SVGs in `assets/library/svg/` are other companies' trademarks, **not** MIT. Scripts are plain Python 3 standard library; the only outside calls are local renderers (rsvg-convert, Inkscape, Chromium, Quick Look); no network code, no hooks | **Added** as `.claude/skills/logo-design` without the trademark SVGs (git-ignored, `00-hq/tools/logo_library.sh` fetches them for look-alike checks only). |
| pixelfx | patch-gg/pixelfx, 8,239 | 13,253 stars, MIT, pushed 13 Nov 2026 | README + NOTICE: code and effects MIT (parts adapted from Hugo Duprez's MIT VFX and Hollow Crown, MIT); the Patch Pixel font is not covered. No dependencies; Node tools export sprite sheets | **Not added.** No Kalpa product has a pixel-art screen; the Kingdom room and CEO room use the Kalpavruksha look. Kept here as the pick if a game or a kids' reward screen (BhashaKids) is ever built; that choice is Akhil's. |

Look-alikes seen in the same search (not adopted): `erkamyaman/unslop-anything` (MIT, 4,585 stars, created 9 Nov 2026) repeats unslop's idea for mobile apps; we already run unslop. `theclaymethod/unslop` and `MohamedAbdallah-14/unslop` are about writing, not UI.

## Why logo-design is useful to Kalpa

Kalpa has 8 worlds and several micro-apps with hand-made marks (`00-hq/site/favicon.svg`, `08-microapps/qr/icon.svg`, `03-kits/tracker-app/web/icon.svg`, `02-jobcard/apps/*/icon.svg`, `05-deals/site/public/favicon.svg`). The skill adds what we lacked: a 16 px and one-colour test, a "shelf test" against real logos in the same industry (catches a mark that looks like a known brand before we sell under it), and a full favicon / app-icon / web-manifest export. The BotBhai glow-up offer (A199) can use it for a customer's logo too, with their written brief.

## Not done in this pass

- The skill's scripts were **not run** here: running downloaded programs needs Akhil's yes in this workspace. A509 runs the critique of our own marks in GitHub Actions after he merges.
- No logo was changed. New marks or swaps are his pick (CLAUDE.md rule 0).

Sources: the reel (facebook.com/reel/1144194931693761, read 19 Dec 04:13 UTC); GitHub search API for each repo (19 Dec 04:16 UTC); each repo cloned at the pinned commit and its README, LICENSE, TRADEMARKS/NOTICE and scripts read.
