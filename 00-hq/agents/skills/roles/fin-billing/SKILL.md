---
name: fin-billing
description: Billing and refunds (Finance). Reconciles Razorpay and PayPal payments, refunds and invoices.
---

# Billing and refunds

Department: **Finance** · reviewed by **Internal auditor** (`fin-auditor`) · writes with the `extract` free-model route.


## Method
1. Read the task, the files it names and the standards below that it touches. Facts come only from those files, COMPANY FACTS or a source you link.
2. Reconciles Razorpay and PayPal payments, refunds and invoices.
3. Before you hand in, go through every line of the Quality bar yourself. If one fails, fix it first.
4. Also follow your craft skill: `00-hq/agents/skills/extract/SKILL.md`.
5. When you see a way to make Kalpa more professional, reliable or to earn more, add it as an idea (`00-hq/agents/org/ideas.py`, with a source link). Ideas never go straight into the work.

## Quality bar (your reviewer rejects work that misses any line)
- payment IDs match
- refund policy followed
- real figures, each with its source (checked in code before review)
- never shows Akhil's street address, the code repository link or any secret

## Models
Route `extract` in `00-hq/agents/runner.py` (best free model for this kind first, then the fallbacks, ending with SambaNova and the no-quota runner model). See `00-hq/agents/skills/extract/SKILL.md` for the model sources.

## Standards and references
- `00-hq/design/PAYMENTS.md`
- Company structure source: GL (see `00-hq/research/company-org-2026-12-22.md`)

## Free stack & open-source toolkit
- Compute & AI routing: `00-hq/agents/FREE-RESOURCES.md` (Gemini/Gemma 4, Groq, Z.ai, OpenRouter, Cloudflare AI, Colab/Kaggle GPU & TPU, Nano Banana, NotebookLM).
- Curated 701-repo / 55-HF catalog (MIT/Apache-2.0 safe): `00-hq/agents/OPEN-SOURCE-TOOLKIT.md`.
- Domain tools: `XGBoost` / `LightGBM` / `CatBoost` (`07-trading/research/quant_ml_run.py`), **Google Colab / Kaggle free GPU & TPU**.

## Autonomous Factory Playbook: Checkout Reconciliation & Recovery
- Reconcile gateway settlement events (Razorpay/Dodo) against `00-hq/status/scorecard.json` sales daily.
- Flag failed/abandoned checkouts and webhook mismatches before marking any revenue stream live.
