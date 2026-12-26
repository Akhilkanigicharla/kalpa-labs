# Open-source tools for the agents' marketing and sales work (22 Dec 2026)

Akhil, 22 Dec 2026: agents should "create videos and posts and run campaigns and generate leads and close the leads and run
like a proper professional company ... check GitHub repos and Hugging Face". Stars, licence and last push below come from
GitHub's search API on 22 Dec 2026 (13:40 UTC); Hugging Face facts from the Hub API the same day. "Free" means free to run
on GitHub Actions, the Oracle server or a free model tier, with no paid plan.

| Job | Picked | Why | Looked at, not picked (why) |
|---|---|---|---|
| Short video | **Pillow + FFmpeg** (`00-hq/studio`) for script-only reels; **HyperFrames** (heygen-com/hyperframes, 111.9k stars, Apache-2.0, pushed 22 Dec) stays for BotBhai's animated templates; **Manim** (44.7k, MIT) for explainers (`manim-clips.yml`) | Same frames every run, no key, no stock footage, renders a 4-scene reel in ~10 s on a free runner | MoneyPrinterTurbo (150.3k, MIT): needs a Pexels key and stock clips that don't show our product. Remotion (80.9k): company licence needed above 3 people. MoviePy (15.4k, MIT): last push Aug 2026; FFmpeg directly is enough. editly (5.7k): last push May 2025 |
| Voice | **Kokoro-82M** (hexgrad, Apache-2.0, 162.5M downloads, CPU) for English; **Indic Parler-TTS** (ai4bharat, Apache-2.0, gated) stays for Telugu/Hindi (`social-voiceover.yml`, needs HF_TOKEN) | Kokoro runs on the free CPU runner with no key | Paid voices (ElevenLabs) are out by rule |
| Posts / carousels | **Pillow** slides from Chitra's carousel script (`00-hq/studio`) | Uses the legal-read words as they are; Noto fonts (OFL) cover Latin, Telugu and Devanagari | Satori (14.3k, MPL-2.0): needs a Node/JSX layer for the same result |
| Scheduling and posting | **Our own autopilot** (`00-hq/marketing/autopilot`, Post/Skip in Telegram, official free APIs) | Already live and tested; one tap per post | Postiz (44.3k, AGPL-3.0) and Mixpost (4.1k, AGPL-3.0): full servers with logins; worth it only if Akhil wants a calendar UI |
| Lead finding | **Crawl4AI** (89.3k, Apache-2.0) inside Kalpa Leads, with OpenStreetMap; NuExtract3 (Apache-2.0) optional | Organisations' own websites only; robots.txt respected | Scrapling (110.2k, BSD-3): fine tool, Crawl4AI already tested here. Google Maps scrapers and email harvesters: against those sites' terms and our rules |
| CRM | **Sales desk** (`00-hq/sales`): encrypted JSON on the `crm-data` branch, Telegram cards | Runs on free Actions with nothing to log in to; the repo is public so the data is encrypted | Twenty (62.6k, AGPL + commercial), Krayin (24.4k, MIT), EspoCRM (3.7k, AGPL), Frappe CRM (4.2k, AGPL): good self-hosted CRMs, but each needs a database server and an admin login. If Akhil wants a CRM screen, Twenty on the Oracle server is the upgrade (export: `desk.py export`) |
| Follow-ups | **Sales desk** sequences (first note, 2 follow-ups at +4 and +7 days, stop on any reply) | Each message is Akhil's tap | listmonk (24.8k, AGPL) and Mautic (11.3k): built for opt-in newsletters, not one-to-one partner notes |
| Support inbox | not yet | | Chatwoot (41.8k): worth it once there are customers writing in |
| Writing models | Groq free tier (gpt-oss-120b, then gpt-oss-20b) for anything with lead data | Groq does not train on API data (00-hq/research/free-model-pii.md); free Gemini does, so it never sees lead data | |
