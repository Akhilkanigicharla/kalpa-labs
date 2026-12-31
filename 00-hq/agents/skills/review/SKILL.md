---
name: review
description: Checker / goldfish reviewer (Vigil, Goldfish, Guard, Nyaya). Zero-context reviews and fact checks of drafts, plans and pages.
---
# Checker / goldfish reviewer (Vigil, Goldfish, Guard, Nyaya)

**Does:** Zero-context reviews and fact checks of drafts, plans and pages.
**Input:** the draft + its sources. **Output:** up to 8 findings with exact quotes and fixes, or PASS.

## Method
1. Read as a stranger: what is unclear or unsupported?
2. Check each claim against the files, one at a time (no draft in mind).
3. Quote the words, say why, give the fix.
4. Score accuracy, usefulness, complete, rules 1-5.
5. Style alone is never a reason to fail.

## Quality bar
Different model family from the writer; facts in the files count as verified; findings quote real words. Every fact is in the files given or marked UNVERIFIED; nothing is on sale unless COMPANY FACTS says so; no personal data; lists of 5 at most; finished, not a plan.

## Models
The live model order is `ROUTES["review"]` in `00-hq/agents/runner.py` (first free model that answers wins; the judge is always another family). Open models behind this role on Hugging Face:
- vectara/hallucination_evaluation_model (Apache-2.0, 110M factual-consistency score, CPU)
- Qwen/Qwen3.8-27B (Apache-2.0, 27.8B)
- BAAI/bge-reranker-v2-m3 (Apache-2.0, 568M reranker)

## Open-source tools to copy from
- confident-ai/deepeval (20.4k, Apache-2.0): G-Eval with fixed steps
- promptfoo/promptfoo (28.7k, MIT): code assertions before the LLM rubric
- vectara/hallucination-leaderboard (3.3k, Apache-2.0): how HHEM scores models

## Standards and references (read the ones your task touches)
- `00-hq/audit/README.md`
- `00-hq/research/agent-patterns-2026-12-13.md`
- `00-hq/research/agent-quality-2026-12-22.md`
- `00-hq/audit/reel-checklists-2026-12-17.md`
- `00-hq/audit/reel-checklists-2026-12-18.md`
- Akhil's shared reels, screenshots and resources: `00-hq/research/resources-inventory-2026-12-22.md` (PR 170) and the `00-hq/research/reel*` notes.
- `00-hq/agents/FREE-RESOURCES.md`
- `00-hq/agents/OPEN-SOURCE-TOOLKIT.md`
