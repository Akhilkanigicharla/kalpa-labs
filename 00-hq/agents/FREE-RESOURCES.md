# Free Google & Cloud Resources Used by Kalpa Labs Agents

Every Kalpa agent and builder uses zero-cost tiers only (`CLAUDE.md` rule 1). Use this routing table before hitting local/CI limits.

| Resource | Cost | Used By | How Kalpa Uses It |
|---|---|---|---|
| **Gemini & Gemma 4** (`GEMINI_API_KEY`) | Free tier | All 300 agents (`00-hq/agents/runner.py`) | `gemini-4-hydrogen`, `gemma-4-26b-a4b-it`, `gemma-4-31b-it` for tasks, reviews, and marketing autopilot |
| **Nano Banana** (Gemini Image / Antigravity `image-generator`) | Free | Marketing (`Rekha`, `Chitra`, `Natya`) | Generate clean `#0B0F19` / `#F59E0B` editorial hero visuals when no product screenshot exists in `03-kits/` or `04-extensions/store/` |
| **NotebookLM** (`notebooklm.google.com`) | Free | `b3` Exam Kits, `b6` FinOps, `hq` Research | Upload official syllabus PDFs / competitor docs for grounded Q&A and 2-host Audio Overviews (no hallucinated facts) |
| **Google Colab / Kaggle** (Free T4 GPU & TPU) | Free | `b7` Gold ML (`07-trading/research/quant_ml_run.py`), `b1` Parler-TTS | Run heavy walk-forward XGBoost/LightGBM/CatBoost sweeps and Indic Parler-TTS batches when GitHub Actions CPU runners are slow |
| **GitHub Actions + `ffmpeg` + `gTTS`** | Free | Marketing (`render_reel.py`, `promo-autopilot.yml`) | Render `1080x1920` MP4 Reels with product screenshots, Ken Burns motion, and `en-IN` voiceover (`render-reels.yml`) |
| **Groq / OpenRouter / Z.ai / Cloudflare AI** | Free tier | `runner.py`, `Vigil` QA | Multi-family model fallback and cross-model judging |
| **Oracle Free Tier (`n8n`) + GitHub Pages** | Free | `00-hq/n8n-selfhost/`, `04-extensions/site/` | Scheduled task runner, static product sites, and `tracker-app` PWA hosting |
