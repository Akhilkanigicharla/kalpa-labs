# Kalpa Open-Source & HuggingFace Toolkit (101-Agent Reference)

Curated from Kalpa's 701-repo and 55-HuggingFace research catalog.
**License rule (`CLAUDE.md` rule 3):** Copy/bundle MIT, Apache-2.0, BSD, or ISC only; keep MPL/LGPL unmodified; never copy GPL/AGPL into sold products (ideas only). Full compute routing: `00-hq/agents/FREE-RESOURCES.md`.

## 1. Engineering, QA & Security (`eng-*`, `qa-*`, `sec-*`)
- **Code maps & rules:** `Graphify-Labs/graphify` (Apache-2.0, live in `00-hq/tools/graph/`), `multica-ai/andrej-karpathy-skills` (MIT, `CLAUDE.md`), `affaan-m/ECC`, `mattpocock/skills`, `garrytan/gstack`, `anthropics/skills`.
- **Browser & E2E verification:** `microsoft/playwright-mcp` (Apache-2.0, `00-hq/site/tests/test_tap_sweep.py`), `walidboulanouar/freefall` (MIT, `00-hq/screen-hand/` look-only check).
- **Security & hardening:** `00-hq/tools/redos/redos_check.mjs`, `00-hq/tools/eng_check.py`, `00-hq/vendor/agent-skills` (`security-and-hardening`), Semgrep / gitleaks hygiene gates.

## 2. Design, Content, Video & Voice (`design-*`, `content-*`)
- **Copy & polish:** `blader/humanizer` (MIT, vendored `.claude/skills/humanizer/`), `00-hq/design/DESIGN-POLISH.md`, `00-hq/design/UI-155.md`.
- **Video & Reels:** `00-hq/tools/ffmpeg_skill.sh`, `00-hq/marketing/autopilot/render_reel.py` (Pillow + `gTTS` + `ffmpeg`), `01-botbhai/botbhai/social/sfx.py`.
- **Voice & TTS (HuggingFace):** `ai4bharat/indic-parler-tts` (Apache-2.0, `.github/workflows/social-voiceover.yml`), `Nano Banana` / `GEMINI_API_KEY` visuals.
- **Exam Kits (`b3`):** NotebookLM (`notebooklm.google.com`) for syllabus synthesis & Audio Overviews; `03-kits/tracker-app/build.py`.

## 3. Marketing, Sales & CS (`mkt-*`, `sales-*`, `cs-*`)
- **Trends & research:** `mvanhorn/last30days-skill` (MIT, `00-hq/tools/whatpeoplesay.py`), `firecrawl/firecrawl` (ideas/open web only, never banned scraping), `PostHog/posthog` (product analytics patterns).
- **Distribution & automation:** `00-hq/marketing/autopilot/autopilot.py` (Telegram, Instagram, Facebook, Threads, Bluesky, Mastodon, Discord), `00-hq/marketing/ig_lint.py`.
- **Voice agents (`b1`):** `livekit/agents`, `pipecat-ai/pipecat` (Apache/BSD voice patterns).

## 4. Finance, Quant Trading (`b7`), R&D, Product, Exec & Legal (`fin-*`, `rnd-*`, `product-*`, `exec-*`, `legal-*`)
- **ML & Quant (`b7`):** `XGBoost`, `LightGBM`, `CatBoost` (`07-trading/research/quant_ml_run.py`), `google/gemma-4-31B-it` (Apache-2.0); run heavy sweeps on **Google Colab / Kaggle free T4 GPU & TPU**.
- **Orchestration & Memory:** `ruvnet/ruflo`, `00-hq/brain/brain.py` (Oracle `129.159.237.246`), `00-hq/agents/runner.py` (Gemini/Gemma 4, Groq, Z.ai, OpenRouter, Cloudflare AI).
- **Rejected / Do-Not-Copy:** `AienTech/dossier` & `fleetbase/fleetbase` (AGPL), `amazon/chronos-bolt-small` (failed OOS Gold benchmark), `supermemoryai/company-brain` (Slack-only).
