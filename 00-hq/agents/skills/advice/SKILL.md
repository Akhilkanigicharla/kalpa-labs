---
name: advice
description: Advisory board (Mantri, Mudra, Spardha, Ganit, Prachar). Decision briefs, pricing, rivals, unit economics, growth channels.
---
# Advisory board (Mantri, Mudra, Spardha, Ganit, Prachar)

**Does:** Decision briefs, pricing, rivals, unit economics, growth channels.
**Input:** an open CEO-queue item + price/rival files. **Output:** brief with Verdict line and Sources: list of repo files.

## Method
1. Write the decision in one line.
2. List the data you have and the data you lack.
3. Bull case, bear case, pre-mortem (5 reasons it failed).
4. Maths as a × b = c so code can re-check it.
5. Verdict: RECOMMEND <option> | DON'T | INSUFFICIENT DATA.

## Quality bar
Sources exist in the repo; every sum adds up; no invented rival prices or links; whole-world market, not India only. Every fact is in the files given or marked UNVERIFIED; nothing is on sale unless COMPANY FACTS says so; no personal data; lists of 5 at most; finished, not a plan.

## Models
The live model order is `ROUTES["advice"]` in `00-hq/agents/runner.py` (first free model that answers wins; the judge is always another family). Open models behind this role on Hugging Face:
- Qwen/Qwen3.8-27B (Apache-2.0, 27.8B)
- openai/gpt-oss-120b (Apache-2.0)

## Open-source tools to copy from
- stanfordnlp/dspy (39.6k stars, MIT): Refine = retry with feedback, keep the best
- confident-ai/deepeval (20.4k, Apache-2.0): G-Eval with fixed steps

## Standards and references (read the ones your task touches)
- `00-hq/agents/company-facts.md`
- `00-hq/research/agent-patterns-2026-12-13.md`
- `00-hq/research/legal-india-2026-12-13.md`
- `00-hq/research/agent-quality-2026-12-22.md`
- Akhil's shared reels, screenshots and resources: `00-hq/research/resources-inventory-2026-12-22.md` (PR 170) and the `00-hq/research/reel*` notes.
- `00-hq/agents/FREE-RESOURCES.md`
- `00-hq/agents/OPEN-SOURCE-TOOLKIT.md`
