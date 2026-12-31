# Third-party skills in .claude/skills

Copied unmodified on 18 Oct 2026 with `npx skills add … --copy` (telemetry off), reviewed before commit: no network code, no hooks, no hidden instructions. Exact versions are pinned by hash in `/skills-lock.json`; restore with `npx skills experimental_install`. CEO approval: "approveskills", 18 Oct 2026 02:35 IST.

| Skill folder | Source | Licence |
|---|---|---|
| grill-me, grilling | https://github.com/mattpocock/skills | MIT, (c) 2026 Matt Pocock |
| security-audit | https://github.com/cloudflare/security-audit-skill | MIT, (c) 2025-2026 Cloudflare, Inc. |
| hallmark | https://github.com/Nutlope/hallmark (commit `4f6a46c`, copied 31 Oct 2026; theme pictures `*.jpg` and `photos.json` left out for size) | MIT, (c) 2026 Hallmark contributors |
| humanizer | https://github.com/blader/humanizer (commit `0ef9fe5`, SKILL.md + LICENSE copied unmodified 4 Nov 2026) | MIT, (c) 2025 Siqi Chen |
| first-customer-finder | https://github.com/Kappaemme-git/codex-first-customer-finder-skill (commit `d3f6964`, folder copied unmodified 6 Nov 2026) | MIT, (c) 2026 Francesco Mistero |
| line-art-animation | https://github.com/JDhruv14/line-art-animation (commit `c43d698`, 10 Nov 2026; copied unmodified 11 Nov 2026 without `media/` demo files, 7 MB) | MIT, (c) 2026 JDhruv14 |
| find-skills | https://github.com/vercel-labs/skills (`skills/find-skills`, commit `b335c5c`, SKILL.md + LICENSE copied unmodified 23 Dec 2026; reel check A541: #1 of AIwithchan's "top five skills"). It runs `npx skills find`; telemetry is already off in `.claude/settings.json`, and the skill itself says never install without the user's yes | MIT, (c) 2026 Vercel, Inc. |
| video-watch (skill name `watch`) | https://github.com/bradautomates/claude-video (commit `03ceb42`, skills/watch copied 6 Nov 2026; one Kalpa section added to SKILL.md on 11 Nov 2026, "Agent-Reach first", rest unmodified) | MIT, (c) 2026 Bradley Bonanno |
| Agent-Reach CLI (not copied; used by `00-hq/agents/reach.py` and video-watch) | https://github.com/Panniantong/Agent-Reach release `v1.6.1`, `agent-reach.zip` sha256 `51443d733bcb26064262442083a8f8abf6ba5e3e7df54beebafe98c88be04a60`; repo main last commit 2026-11-08 (reviewed 11 Nov 2026). Installed only in CI, in its own venv with `--no-deps` + pinned requests/loguru/PyYAML/yt-dlp (Unlicense)/yt-dlp-ejs, so yt-dlp's GPL extra `mutagen` is never installed. The PyPI package named `agent-reach` is a different project: never install it by name. | MIT, (c) 2025 Agent Eyes |
| make-interfaces-feel-better | https://github.com/jakubkrehel/make-interfaces-feel-better (commit `35545ea`, skills folder copied unmodified 13 Nov 2026 without `agents/openai.yaml`) | MIT, (c) 2026 Jakub Krehel |
| animate, animate-expo, break-ui, emil-design-eng, mobile-native, pick-ui-library, prototype, review-animations | https://github.com/emilkowalski/skills | MIT, (c) 2026 Emil Kowalski |
| unslop | https://github.com/heydamir/unslop (first copied `a6f121e` on 8 Nov 2026; refreshed to `7b01aa9` on 19 Dec 2026, skills/unslop unmodified; Kalpa rules in `KALPA.md`) | CC BY 4.0, Damir Sokolovsky: keep the credit in copies and anything public made with it |
| logo-design | https://github.com/kaankiziltug/logo-design-skill (commit `9e92d67`, v1.4.5, skills/logo-design copied unmodified 19 Dec 2026 **without** `assets/library/svg/`: those 1,432 logos are other companies' trademarks, git-ignored, fetched only by `00-hq/tools/logo_library.sh`; Kalpa rules in `KALPA.md`) | MIT, (c) 2026 kaankiziltug (skill text, scripts, templates, catalog data only) |
| web-interface-guidelines | https://github.com/vercel-labs/web-interface-guidelines (commit `434b7f9`, `command.md` copied unmodified to `references/command.md` 19 Dec 2026, sha256 in its `SOURCE.txt`; `SKILL.md` and `KALPA.md` are ours, because the wrapper in vercel-labs/agent-skills has no licence) | MIT, (c) 2025 Vercel Labs |
| frontend-design | https://github.com/anthropics/skills (`skills/frontend-design`, commit `719bc4d`, SKILL.md + LICENSE.txt copied unmodified 23 Dec 2026, A546; #5 of AIwithchan's "top five skills"). Used for its plan-review-critique process, its list of AI-generated tells and its writing rules; colours and fonts stay inside the Kalpavruksha system (`KALPA.md`) | Apache-2.0, Anthropic (licence in the skill folder; the repo has per-skill licences) |
| domain-modeling, grill-with-docs | https://github.com/mattpocock/skills (commit `6634aff`, `skills/engineering/domain-modeling` and `skills/engineering/grill-with-docs` copied unmodified 23 Dec 2026 without `agents/openai.yaml`, A546). grill-with-docs = the vendored `grilling` + domain-modeling, #8 on the skills.sh all-time board; decisions go to `00-hq/DECISIONS.md`, words to `00-hq/GLOSSARY.md` (`KALPA.md`) | MIT, (c) 2026 Matt Pocock |
| prompt-master | https://github.com/nidhinjs/prompt-master (commit `b9f82f6`, SKILL.md + references/ + LICENSE copied unmodified 24 Dec 2026, A622; reel "10 Claude skills"). Markdown only; it writes prompts and runs nothing (`KALPA.md`) | MIT, (c) 2026 Nidhin Joseph Nelson |
| brag-slim | https://github.com/latent-spaces/brag (commit `51a7c5a`, skills/brag-slim/SKILL.md + LICENSE copied unmodified 24 Dec 2026, A622). The full /brag with its 265 music and sound files is not copied; videos are shown to Akhil before any use (`KALPA.md`) | MIT, (c) 2026 Shunit Haviv Hakimi |
| video-edit (ours) + ffmpeg-skill (not copied) | https://github.com/kajisho5/ffmpeg-skill commit `1613a319640d3c7795ead88772e50317bb980723` (v4.40.44, read 24 Dec 2026, A622): fetched into the git-ignored `.cache/ffmpeg-skill` by `00-hq/tools/ffmpeg_skill.sh`, which fails on any other commit. Python standard library + ffmpeg, no network calls in `scripts/`. Never run its `npx ffmpeg-skill setup` | MIT, (c) kajisho5 |

Plugin (not copied, loaded by Claude Code): HyperFrames `hyperframes@hyperframes`, https://github.com/heygen-com/hyperframes, Apache-2.0, pinned to tag `v0.8.169` in `.claude/settings.json`. Skills only, no hooks or MCP servers. When a skill says `npx hyperframes@latest`, use `npx hyperframes@0.8.169` instead.

Our own skills (not third-party): `short-answers` (adapted, see its header) and `diagrams` (A77, written 22 Oct 2026). No Anthropic security skill was vendored on 22 Oct 2026: the only one, `claude-security`, is proprietary; see `00-hq/research/agent-tooling-2026-10-22.md`.

humanizer stays on commit `0ef9fe5` on purpose: its 4.0.0 (`b48c832`, 9 Nov 2026) lets the skill add details it "knows to be true", which breaks Kalpa's rule that every claim needs a checked source. Recheck on the next release.
Rechecked 24 Dec 2026 at 5.0.2 (`772ddef`): it still allows adding "a fact you know to be true even when the draft and supplied sources don't mention it", so the pin stays.

Kalpa rules still win: make-interfaces-feel-better is applied inside the Kalpavruksha system (`00-hq/design/`), never as a second styling system. line-art-animation must use Kalpavruksha paper/ink colours from `00-hq/design/tokens.css` instead of its own palette, and its `references/matching.md` X-video download tip is not used (no scraping). Design skills must use the Kalpavruksha system in `00-hq/design/` (CLAUDE.md rule 6); security-audit runs only on our own code.

---

## LICENSE: mattpocock/skills

```
MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## LICENSE: cloudflare/security-audit-skill

```
MIT License

Copyright (c) 2025-2026 Cloudflare, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## LICENSE: emilkowalski/skills

```
MIT License

Copyright (c) 2026 Emil Kowalski

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Hallmark (31 Oct 2026): our design system is locked, so Hallmark must treat `00-hq/design/DESIGN-SYSTEM.md` + `tokens.css` as the locked `DESIGN.md` and never pick one of its own themes or palettes. Do not run `install-hook.mjs` and do not set `TOGETHER_API_KEY` (paid image API). Its `sloplint.mjs` runs only after Akhil approves running it (external code), in Actions or a Codespace.

first-customer-finder (6 Nov 2026): public demand signals only; no private groups, data brokers or scraped contact lists (its own rule, same as our rule 4). It never sends outreach; Akhil sends every message himself.
video-watch (6 Nov 2026): use it only on video FILES Akhil attaches (screen recordings, his own clips). Do not download from Instagram (rule 4) or YouTube (YouTube's terms forbid downloading). Transcription uses our free Groq key; never set a paid OpenAI or Gemini key for it.

---

## LICENSE: JDhruv14/line-art-animation

```
MIT License

Copyright (c) 2026 JDhruv14

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
Agent-Reach (11 Nov 2026): **no-login channels only.** Allow-list in `00-hq/agents/reach.py`: YouTube captions (`yt-dlp`), GitHub public API (`github-api`, no token), Reddit and web pages/RSS through Jina Reader (`public-web`, `jina`). Every call names its backend so Agent-Reach never falls back to its browser tools. Never enable Twitter/X, XiaoHongShu, LinkedIn, Instagram, Facebook, Bilibili, Boss or Xueqiu, never run `agent-reach login`, and never let it copy Chrome cookies. Its CLI gets no secrets (minimal environment). YouTube: captions only, never the video file.

---

## LICENSE: jakubkrehel/make-interfaces-feel-better

```
MIT License

Copyright (c) 2026 Jakub Krehel

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## LICENSE: heydamir/unslop

Creative Commons Attribution 4.0 International, full text in `.claude/skills/unslop/LICENSE`. Credit: unslop by Damir Sokolovsky (https://github.com/heydamir/unslop).

## LICENSE: kaankiziltug/logo-design-skill

MIT, full text in `.claude/skills/logo-design/LICENSE`; the trademark notice is `.claude/skills/logo-design/TRADEMARKS.md`.

---

## LICENSE: vercel-labs/web-interface-guidelines

```
MIT License

Copyright (c) 2025 Vercel Labs

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
