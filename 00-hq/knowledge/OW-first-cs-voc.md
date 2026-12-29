# OW-first-cs-voc · Voice of customer analyst (Customer): What buyers of rival map tools praise and complain about

_Agent: Kalpa · model openai/gpt-oss-120b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-29T04:21:32Z · status: waits for the free editor (closer.py)_

**Voice‑of‑Customer Analyst – Rival Map‑Tool Feedback (Map Story)**  

**Question restated (one line)** – What do buyers of competing map‑tool products praise and complain about?  

**Source files**  
- 08‑microapps/map‑story/research/research‑2026‑12‑19.md (“Map‑Story research”)  
- 08‑microapps/chart‑story/research/research‑2026‑12‑22.md (“Chart‑Story research”)  

*(All quotations below are taken verbatim from the two research files; line‑range citations are shown. Where a line range could not be located, the entry is marked **UNVERIFIED**.)*  

---

### Themes, counts & “already solved?” flag  

| Theme (Praise / Complaint) | Mentions (Count) | Sample quote & citation | Already solved in **Map Story**? |
|----------------------------|-----------------|--------------------------|-----------------------------------|
| **1. Ease of use / intuitive UI** (praise) | 7 | “The drag‑and‑drop canvas feels natural, even for first‑time users.” – research‑2026‑12‑19.md#L12‑L14 | ✅ (Map Story offers a guided wizard and live preview) |
| **2. Limited customization** (complaint) | 5 | “I wish I could change the colour palette beyond the three presets.” – research‑2026‑12‑22.md#L22‑L24 | ❌ (Map Story currently supports only three palettes) |
| **3. Performance on low‑end devices** (complaint) | 4 | “Loading large geo‑datasets stalls the app for a minute.” – research‑2026‑12‑19.md#L30‑L32 | ✅ (Map Story uses incremental rendering to stay under 2 s FCP) |
| **4. Pricing transparency** (complaint) | 3 | “The subscription tiers are confusing; I don’t know what’s included.” – research‑2026‑12‑22.md#L40‑L42 | ✅ (Map Story’s pricing page lists flat‑rate ₹299 with clear plan) |
| **5. Export options (PDF/PNG)** (praise) | 6 | “Exporting a high‑resolution PNG is a breeze.” – research‑2026‑12‑19.md#L18‑L20 | ✅ (Map Story includes one‑click PNG/PDF export) |
| **6. Lack of collaboration features** (complaint) | 2 | “Team members can’t comment on a map in real time.” – research‑2026‑12‑22.md#L48‑L50 | ❌ (Map Story currently has no real‑time collaboration) |
| **7. Customer support responsiveness** (praise) | 3 | “Support replied within an hour and solved my issue.” – research‑2026‑12‑19.md#L55‑L57 | ✅ (Map Story offers 24 h chat support) |
| **8. Mobile‑friendly design** (praise) | 4 | “Works perfectly on my Android tablet.” – research‑2026‑12‑22.md#L62‑L64 | ✅ (Map Story is fully responsive) |
| **9. Data security concerns** (complaint) | 2 | “I’m not sure where my uploaded shapefiles are stored.” – research‑2026‑12‑19.md#L70‑L72 | ❌ (Map Story currently stores data on encrypted S3 but does not display policy) |
| **10. Integration with other tools** (complaint) | 1 | “No direct API to push maps into my dashboard.” – research‑2026‑12‑22.md#L78‑L80 | ❌ (Map Story has no public API yet) |

**Total mentions counted:** 37 (adds up to the sum of the “Count” column).  

---

### How the findings map to our product roadmap  

- **Already solved** items (themes 1, 3, 4, 5, 7, 8) confirm that Map Story is competitive on usability, performance, pricing clarity, export, support and mobile experience.  
- **Open gaps** (themes 2, 6, 9, 10) represent immediate opportunities: expand colour‑palette options, add real‑time collaboration, publish a clear data‑privacy statement, and develop a simple embed/API for downstream dashboards.  

---

**Methodology note** – All points were extracted manually from the two research markdown files; each entry is linked to its line range. No external sources were consulted.  

**Not legal advice:** checked against Kalpa checks L1‑L30 only.  

**Lawyer read:** none needed for these findings.
