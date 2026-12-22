# Kalpa Labs as a full specialist company (A530, 22 Dec 2026)

Why: Akhil (22 Dec): "In our company only 20 roles ... that's why output are shit", then "increase number of AI ... every agent
gets something like stars", "R&D team which works to earn money ... like real world banks and product based production level".
Before: 20 role skills, one per kind of work (code, copy, legal ...), and one judge (Vigil) for everything.
After: 101 specialist roles in 13 departments, each with its own SKILL.md, free-model route, checklist and a reviewer from its
department's gate; stars per agent; stage gates idea to release; an R&D idea backlog. Code: `00-hq/agents/org/`.

## 1. Org structure (sources opened 22 Dec 2026)
- GitLab handbook, company structure: Engineering (Development, Infrastructure, Quality, Security, Data, UX), Product, Marketing,
  Sales, Customer Success, Support, Finance (FP&A, Accounting, Billing, Tax, Internal Audit), Legal (Commercial, Privacy, Product/IP,
  Compliance), and one Directly Responsible Individual per item. https://handbook.gitlab.com/handbook/company/structure/
- GitLab job families: Frontend, Backend, Fullstack, Database, SRE, Software Engineer in Test, Vulnerability Research, Support
  Engineer (https://handbook.gitlab.com/job-families/engineering/); Product Manager, Product Analyst, Pricing, Product Designer,
  UX Researcher, Technical Writer, Accessibility Engineer (https://handbook.gitlab.com/job-families/product/); Brand Designer,
  Brand Video, Illustrator, Social Media, Lifecycle, Localization, PR, Developer Advocate, Sales Development
  (https://handbook.gitlab.com/job-families/marketing/).
- Spotify squads/chapters: a chapter owns one discipline's standards across squads; copying the model as-is fails.
  https://www.atlassian.com/agile/agile-at-scale/spotify -> here each department gate is that discipline's standards keeper.
- Google SRE incident roles (commander, ops, comms): https://sre.google/sre-book/incident-response/
- Roles tagged "D" in roles.json are Kalpa's own (syllabus verifier, phone tester, extension engineer ...), not from a source.

## 2. Stage gates like a bank (pipeline.py)
- Stage-Gate: stages with go / kill / hold / recycle decisions by gatekeepers, on evidence. https://stage-gate.com/blog/the-stage-gate-model-an-overview
- ITIL 4 change enablement: assess risk, authorise, schedule; standard / normal / emergency changes.
  https://docs.aws.amazon.com/it_it/wellarchitected/latest/change-enablement-in-the-cloud/change-enablement-in-itil4.html
- Maker-checker (four eyes): one makes, another confirms. https://en.wikipedia.org/wiki/Maker-checker
- SOX IT general controls: lack of segregation of duties between development and production is a common material weakness.
  https://kpmg.com/us/en/articles/2024/it-controls-and-icfr.html
- RBI Master Direction on IT Governance (7 Nov 2023, in force 1 Apr 2024): §9(b) segregation of duties, §12(h) product approval
  and QA, §13 change and patch management with approvals and rollback, §15 audit trails fit for forensics, §26 vulnerability and
  penetration tests before go-live. https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12562
- Versions: https://semver.org/ · SLOs and error budgets: https://sre.google/workbook/implementing-slos/ · blameless
  postmortems: https://sre.google/sre-book/postmortem-culture/ · DORA metrics: https://dora.dev/guides/dora-metrics-four-keys
- Built: G0 idea -> G1 research (3 links, signed by the fact checker) -> G2 spec -> G3 build (owner only) -> G4 code review ->
  G5 QA -> G6 security -> G7 staging -> G8 Sir's approval (no agent can sign it) -> G9 release (semver, only upwards).
  Hash-chained audit.jsonl (an edited line is detected), SLA hours per stage, sev1/sev2 incidents block release until a postmortem.

## 3. Stars and self-improvement (performance.py, ideas.py, autoresearch.py)
- Judge rubric scores: G-Eval https://arxiv.org/abs/2303.16634, Prometheus https://arxiv.org/abs/2310.08491; judge bias (position,
  length, own family): https://arxiv.org/abs/2306.05685 -> judges are always another model family (runner.judges_for).
- Shrinkage to a prior: IMDb weighted rating https://help.imdb.com/article/imdb/track-movies-tv/ratings-faq/G67Y87TFYYP6TWAV
- Ranking by the Wilson lower bound: https://evanmiller.org/how-not-to-sort-by-average-rating.html
- Leaderboards: Chatbot Arena (Bradley-Terry) https://arxiv.org/html/2403.04132v1 (pairwise comparison not built yet).
- Self-improvement: Reflexion https://arxiv.org/abs/2303.11366, Self-Refine https://huggingface.co/papers/2303.17651 (already in the
  runner), GEPA https://arxiv.org/abs/2507.19457, ACE https://arxiv.org/html/2510.04618v3 (add-only playbook lines = autoresearch),
  Darwin Godel Machine https://arxiv.org/abs/2505.22954 (keep an archive; swap only after re-test).
- Ideas: RICE https://www.intercom.com/blog/rice-prioritization ; ICE https://www.productplan.com/glossary/ice-scoring-model
- Built: q = 0.4 judge + 0.4 outcome + 0.2 Sir's thumb; stars = 1 + 4 x shrunk mean (10-task prior); retrain under 2.5 stars with
  10+ tasks, swap after 2 failed retrains, work weight 1.5 at 4.5+ stars with 30+ tasks. One department proposes up to 2 ideas a day
  (1 free call); ideas without links stay "needs data"; the best evidenced one opens at G0.

## 4. Free Google options (checked on Google's own pages, 22 Dec 2026)
- Gemini API limits are "applied per project, not per API key" (https://ai.google.dev/gemini-api/docs/rate-limits, updated
  2026-10-28). Each model has its own free quota inside the project; Google shows the numbers only when signed in.
- Gemma 4 runs on the same Gemini key (gemma-4-31b-it, gemma-4-26b-a4b-it: https://ai.google.dev/gemma/docs/core/gemma_on_gemini_api).
  Third-party figure: 30 RPM, 16K TPM, 14.4K requests a day each (https://freeinference.dev/providers/google-ai-studio--gemini-api/,
  read 22 Dec) - not on an official page. Added to every route before SambaNova, with gemini-3.6-flash (own quota).
- More projects or keys to raise limits: Google APIs Terms §2d, "You agree to, and will not attempt to circumvent, such
  limitations" (https://developers.google.com/terms). Not done.
- Free tier data use: "human reviewers may read ... your API input and output" (https://ai.google.dev/gemini-api/terms): no
  customer personal data through the free tier (already a Kalpa rule, 00-hq/research/free-model-pii.md).
- Gemma 4 open weights, Apache 2.0 (https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/); 4-bit memory:
  E4B 4.5 GB, 12B 6.7 GB, 26B A4B 14.4 GB (https://ai.google.dev/gemma/docs/core). Runner: E4B (local_llm.sh). Oracle 24 GB:
  26B A4B fits - next step with the Company brain thread.
- Not free without a card: Google Cloud always-free needs a billing account ("A Google Cloud billing account is required",
  https://docs.cloud.google.com/free/docs/free-cloud-features); Vertex AI is paid. Colab bars unattended use and web serving
  (https://research.google.com/colaboratory/faq.html). The service account adds no Gemini quota (same project).
- Telegram Serverless (https://core.telegram.org/bots/serverless): JavaScript + SQLite, can call outside APIs, hosts Mini Apps;
  closed beta, no published price. Hosting only, no AI models; the queue-bot thread owns it.
