# Agent skills (A529, 22 Dec 2026)

Akhil, 22 Dec 2026: "Create skill.md file or other md files needed for all the agents in the company and update skills with best huggingface models or best GitHub repos".
One `SKILL.md` per agent role (= each task kind in `ROUTES`, `runner.py`); every agent's task maps to one kind (`task_kind()`),
so every agent has a skill. The runner puts the skill's core (Method + Quality bar) into the agent's prompt; the rest is reference.
Kalpa's own role SOPs (`00-hq/agents/sops/`) and vendored playbooks still add the agent's own steps on top.
Stars and licences: GitHub search API, 22 Dec 2026; Hugging Face licences: model cards, 22 Dec 2026. Model scores and sources:
`00-hq/research/agent-quality-2026-12-22.md`. Test: `python3 00-hq/agents/test_runner.py` (every route has a valid skill, every linked file exists).

| Kind | Role | Open models (Hugging Face) | Repos to copy from |
|---|---|---|---|
| `code` | Coder (Forge, Probe) | Qwen/Qwen3.8-27B; openai/gpt-oss-120b | Aider-AI/aider; semgrep/semgrep; 567-labs/instructor |
| `reasoning` | Researcher / analyst (Guru, Ganaka, Research, Scout, Nidhi, Disha …) | Qwen/Qwen3.8-27B; openai/gpt-oss-120b; BAAI/bge-m3 | stanfordnlp/dspy; assafelovic/gpt-researcher |
| `advice` | Advisory board (Mantri, Mudra, Spardha, Ganit, Prachar) | Qwen/Qwen3.8-27B; openai/gpt-oss-120b | stanfordnlp/dspy; confident-ai/deepeval |
| `legal` | Legal team (Vidhi, Niti, Satya, Raksha) | vectara/hallucination_evaluation_model; openai/gpt-oss-120b; google/gemma-4-31B-it | vectara/hallucination-leaderboard; promptfoo/promptfoo |
| `review` | Checker / goldfish reviewer (Vigil, Goldfish, Guard, Nyaya) | vectara/hallucination_evaluation_model; Qwen/Qwen3.8-27B; BAAI/bge-reranker-v2-m3 | confident-ai/deepeval; promptfoo/promptfoo; vectara/hallucination-leaderboard |
| `extract` | Extractor / formatter (Nidhi books, scorecards) | openai/gpt-oss-20b; intfloat/multilingual-e5-small | 567-labs/instructor; promptfoo/promptfoo |
| `long` | Long-file reader (goldfish reviews of whole plans) | google/gemma-4-31B-it; BAAI/bge-reranker-v2-m3; BAAI/bge-m3 | FlagOpen/FlagEmbedding; confident-ai/deepeval |
| `copy` | Writer (Kavi, Quill, Echo, Doot) | google/gemma-4-31B-it; openai/gpt-oss-120b | blader/humanizer; promptfoo/promptfoo |
| `indic` | Telugu / Hindi writer (Translator, Linguist) | google/gemma-4-31B-it; ai4bharat/indictrans2-en-indic-1B; BAAI/bge-m3 | AI4Bharat/IndicTrans2; blader/humanizer |
| `telugu` | Telugu marketing writer | google/gemma-4-31B-it; ai4bharat/indictrans2-en-indic-1B; BAAI/bge-m3 | AI4Bharat/IndicTrans2; blader/humanizer |
| `hindi` | Hindi marketing writer | google/gemma-4-31B-it; ai4bharat/indictrans2-en-indic-1B; BAAI/bge-m3 | AI4Bharat/IndicTrans2; blader/humanizer |
| `mkt_research` | Marketing researcher (Marketing swarm) | intfloat/multilingual-e5-small; BAAI/bge-m3; Qwen/Qwen3.8-27B | assafelovic/gpt-researcher; FlagOpen/FlagEmbedding |
| `mkt_plan` | Marketing strategist (Marketing swarm) | Qwen/Qwen3.8-27B; openai/gpt-oss-120b | stanfordnlp/dspy |
| `mkt_hooks` | Hook writer (Marketing swarm) | google/gemma-4-31B-it; intfloat/multilingual-e5-small | blader/humanizer |
| `mkt_copy` | Marketing copywriter (Marketing swarm) | google/gemma-4-31B-it; openai/gpt-oss-120b | blader/humanizer; promptfoo/promptfoo |
| `mkt_script` | Carousel / script writer (Marketing swarm) | google/gemma-4-31B-it | blader/humanizer |
| `mkt_reel` | Reel writer (Marketing swarm) | google/gemma-4-31B-it | blader/humanizer |
| `mkt_image` | Designer / image-prompt writer (Marketing swarm) | black-forest-labs/FLUX.1-schnell; google/gemma-4-31B-it | promptfoo/promptfoo |
| `mkt_outreach` | Outreach writer (Marketing swarm) | openai/gpt-oss-120b; google/gemma-4-31B-it | blader/humanizer |
| `mkt_check` | Marketing back-checker (Marketing swarm) | vectara/hallucination_evaluation_model; Qwen/Qwen3.8-27B | confident-ai/deepeval; promptfoo/promptfoo |
