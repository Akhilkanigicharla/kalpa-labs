# R-hq-goldfish-20261211 · Weekly goldfish review of HQ PLAN.md

_Agent: Goldfish · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b) · 2026-12-10T18:50:52Z · status: needs Akhil/Claude review_

**Goldfish Weekly Review – HQ PLAN.md (2026‑12‑11)**  

| # | Line (approx.) | Gap / contradiction / unclear step | One‑line fix |
|---|----------------|-------------------------------------|--------------|
| 1 | 12‑15 | Pricing for BotBhai is listed twice with different numbers (Standard ₹4,999 setup + ₹2,999 mo vs Standard ₹2,999 setup + ₹1,499 mo). | Consolidate to a single, verified price table and mark the alternate set **UNVERIFIED**. |
| 2 | 28‑31 | “Gym Standard: ₹6,999 + ₹3,499” appears in the flagship offers, but the earlier BotBhai price ladder does not mention a gym tier. | Add a clear sub‑row for the gym tier under BotBhai or remove the entry; flag any missing source as **UNVERIFIED**. |
| 3 | 54‑56 | The “hard‑cap” risk mitigation refers to “section 7”, which does not exist in the current document. | Rename the reference to “section 3 (Risk mitigation)” or create a short Section 7 that defines the gate‑keeping rule. |
| 4 | 84‑88 | Unit economics claim “Fixed cost today: ₹0” yet immediately list Supabase Pro $25/mo as a variable cost after free limits, creating a logical clash. | State “Fixed cost today: ₹0 (no paid services active). Variable cost begins once free limits are exceeded – e.g., Supabase Pro $25/mo.” |
| 5 | 115‑118 | Go‑to‑market says “daily sales quota takes 20 of the 60 minutes and changes by day (section 5)”, but Section 5 is the Unit‑economics table, not a sales‑quota schedule. | Insert a brief “Section 5 – Sales cadence” or update the reference to the correct section number. |

*All fixes keep the document self‑contained, avoid invented data, and respect the Kalpa rule of ≤ 5 list items.*
