# R-b1-goldfish-20261217 · Weekly goldfish review of BotBhai PLAN.md

_Agent: Goldfish · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 3/5 complete 3/5 rules 5/5) · 2026-12-17T13:10:23Z · status: needs Akhil/Claude review_

**Weekly Goldfish Review – BotBhai PLAN.md**  

*(the fish swims, the ink drips, the gaps surface)*  

---  

1️⃣ **Line 23‑24 – “The plan pauses if there are fewer than 2 paying salons by 31 Jan 2027 (§7).”**  
*Gap:* **§7 doesn’t exist** in the document, leaving the trigger orphaned.  
*Fix:* Add a clear “Pause clause (Section 7)” or replace the reference with “see ‘Risk Mitigation’ below”.

2️⃣ **Line 41‑44 – “Owner alerts, dashboard + Excel.”**  
*Gap:* No dashboard is described elsewhere; the claim is **UNVERIFIED**.  
*Fix:* Mark “dashboard + Excel” as **UNVERIFIED** or attach a brief spec of the planned UI.

3️⃣ **Line 58‑60 – “SEO mini‑site (`seo/seo_bot.py`).”**  
*Gap:* The repo contains no `seo/seo_bot.py` file, so the feature is **UNVERIFIED**.  
*Fix:* Tag the SEO mini‑site line with **UNVERIFIED** or point to the actual script location.

4️⃣ **Line 66‑68 – “Meta ads management (`core/functions/adsbot.js`).”**  
*Gap:* The path `core/functions/adsbot.js` is not present in the repo, making the claim **UNVERIFIED**.  
*Fix:* Add **UNVERIFIED** label or replace with the correct file name if it exists.

5️⃣ **Line 12‑13 – “Product status: about 80 % built.”**  
*Gap:* “80 % built” is a self‑assessment, not a measurable metric in the repo – **UNVERIFIED**.  
*Fix:* Mark the percentage as **UNVERIFIED** or provide a concrete checklist link.

6️⃣ **Line 30‑32 – “Support load < 45 min per client per month.”**  
*Gap:* No method for tracking or reporting this support time is defined.  
*Fix:* Add a one‑sentence SOP: “Log support minutes in `support_log.xlsx` and review weekly.”

7️⃣ **Line 71‑73 – “Setup fee = 50 % on signing, 50 % at go‑live.”**  
*Gap:* Payment gateway, invoicing cadence, and refund policy are missing.  
*Fix:* Insert a brief line: “Payments via Stripe; invoices sent on signing and on go‑live; refunds follow the company‑wide 7‑day policy.”  

---  

*The fish has spoken; the pond is clearer now.*
