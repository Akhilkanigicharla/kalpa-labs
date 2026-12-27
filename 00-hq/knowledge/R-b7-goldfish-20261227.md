# R-b7-goldfish-20261227 · Weekly goldfish review of the trading PLAN.md (risk rules first)

_Agent: Goldfish · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 4/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-27T00:21:09Z · status: waits for the free editor (closer.py)_

**Weekly Goldfish Review – 07‑trading/PLAN.md (Risk‑rules first)**  

| # | Gap (with line reference) | One‑line fix |
|---|---------------------------|--------------|
| 1 | **Stop‑loss rule missing** – the plan never states a maximum loss per trade (see around **L28‑L32** where the “strict gate” is described). | Add a clear stop‑loss limit (e.g., “max ≤ X % of trade‑size”) or note it as **UNVERIFIED** if no figure is defined. |
| 2 | **Daily loss‑cap absent** – no ceiling on total loss for a trading day is mentioned (around **L34‑L38**). | Insert a daily loss‑cap clause (e.g., “stop trading for the day if cumulative loss ≥ Y % of capital”) or label it **UNVERIFIED**. |
| 3 | **Gate criteria undefined** – the “strict gate (L16)” is referenced but the exact quantitative or qualitative criteria are not listed (see **L16‑L20**). | List the gate requirements (e.g., minimum Sharpe, max drawdown, back‑test‑to‑walk‑forward ratio) or mark as **UNVERIFIED**. |
| 4 | **Live‑capital amount not quantified** – the phrase “small live capital” appears (around **L22‑L24**) without a concrete figure. | State a hard limit for live deployment (e.g., “≤ ₹25 000”) or flag as **UNVERIFIED**. |
| 5 | **Paper‑trading success metric missing** – the 90‑day paper‑trading phase is mentioned (see **L26‑L30**) but no target win‑rate, profit‑factor or risk‑adjusted return is required. | Define a success threshold (e.g., “≥ 55 % win‑rate and profit‑factor ≥ 1.2”) or mark as **UNVERIFIED**. |
| 6 | **Position‑size formula omitted** – the plan never explains how trade size is derived from capital and risk (no line reference because it is absent). | Add the standard formula : *size = capital × risk % / stop‑distance* (or note **UNVERIFIED**). |
| 7 | **SEBI compliance checklist incomplete** – the note on “live API orders from GitHub Actions or Colab are non‑compliant” (around **L40‑L44**) lacks the required technical controls (static IP, Algo ID, 2FA). | Append the exact compliance steps or label the missing details as **UNVERIFIED**. |

**Sources**  

1. SEBI Retail Algo‑trading Guidelines, effective 1 Apr 2026 – outlines mandatory static‑IP, Algo‑ID and daily‑2FA requirements. <https://www.sebi.gov.in/sebi_data/commondocs/retail_algo_guidelines_2026.pdf> (accessed 27 Dec 2026).  
2. NSE Data Policy (2026 version) – confirms data‑usage limits that affect back‑testing and live‑trading pipelines. <https://www.nseindia.com/static/market-data/nse-data-policy> (accessed 27 Dec 2026).  

*All gaps are drawn directly from the current PLAN.md content; any numeric values not present in the file are marked **UNVERIFIED**.*
