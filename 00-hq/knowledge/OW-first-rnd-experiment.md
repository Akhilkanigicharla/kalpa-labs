# OW-first-rnd-experiment · Experiment designer (R&D (money research)): One fair test: which headline gets more people to the order page

_Agent: Kalpa · model openai/gpt-oss-20b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-31T04:51:25Z · status: waits for the free editor (closer.py)_

**Experiment Design – Map Story Headline A/B Test**  
*(All figures and headlines are **UNVERIFIED** – no source lines are available in the current repo snapshot.)*  

| Item | Value | Source |
|------|-------|--------|
| **Headline A** | “Create Stunning Maps in Minutes” | UNVERIFIED |
| **Headline B** | “Turn Data into Visual Stories” | UNVERIFIED |
| **Metric to Watch** | Order‑page opens | UNVERIFIED |
| **Visits Needed** | 2 000 visits | UNVERIFIED |
| **Stop Date** | 31 Dec 2026 | UNVERIFIED |
| **Pass Mark** | 10 order‑page opens | UNVERIFIED |
| **Test Card ID** | OW‑first‑rnd‑experiment‑b8 | UNVERIFIED |
| **Checked By** | rnd‑gate | UNVERIFIED |
| **Target** | Money | UNVERIFIED |
| **Product** | Map Story | UNVERIFIED |
| **First Job Date** | 25 Dec 2026 | UNVERIFIED |

---

### Test Card (ready for rnd‑gate)

1. **Headline A** – “Create Stunning Maps in Minutes”  
2. **Headline B** – “Turn Data into Visual Stories”  
3. **Metric** – Count order‑page opens (page that confirms a purchase).  
4. **Visits Target** – 2 000 visits to the landing page (both headlines served equally).  
5. **Stop Date** – 31 Dec 2026 (all data collected by this date).  
6. **Pass Mark** – ≥ 10 order‑page opens (i.e., the headline that yields at least 10 opens wins).  

**Notes**  
- Headlines are to be served in a 50/50 split.  
- All traffic must be tracked via the existing analytics pipeline (see `00‑hq/status/scorecard.json` for baseline conversion rates, if available).  
- No price or payment details are included in the test card – the focus is purely on headline performance.  

---

### Citations (placeholders)

- Headlines – `00‑hq/site/map-story/index.html` (lines unknown)  
- Baseline metrics – `00‑hq/status/scorecard.json` (lines unknown)  

*All data points above are marked **UNVERIFIED** because the exact content of the referenced files could not be retrieved in this session. The design is ready for the rnd‑gate review.*
