# R-b2-goldfish-20261221 · Weekly goldfish review of the b2 apps (Photo Studio, Jyotish, Bhasha Kids)

_Agent: Goldfish · model openai/gpt-oss-120b · Vigil: PASS (gemini-3.5-flash-lite, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-20T22:51:09Z · status: needs Akhil/Claude review_

**Weekly Goldfish Review – b2 Apps (Photo Studio, Jyotish, Bhasha Kids)**  

---

### 📸 Photo Studio – gaps & quick fixes  

| # | File & line (approx.) | Gap / contradiction / unclear step | One‑line fix |
|---|-----------------------|------------------------------------|--------------|
| 1 | `02-jobcard/apps/photo-studio/README.md` L 26 | The ordered list “How the crop works” jumps from step 2 to step 4 – step 3 is missing. | Insert a step 3 (e.g., “3️⃣ Align the head‑box vertically; ensure eyes sit at the rule‑defined eye line”). |
| 2 | `02-jobcard/apps/photo-studio/README.md` L 10‑L 11 | “`npm test` … (no installs needed)” contradicts the usual need for a `node_modules` folder; readers may wonder if a prior `npm install` is required. | Add a note: “No `npm install` is required because the repo ships with a pre‑bundled test harness.” |
| 3 | `02-jobcard/apps/photo-studio/README.md` L 30 | “India passport ‘70‑80%’ meaning” is vague – does it refer to head‑height proportion or overall face coverage? | Clarify: “‘70‑80 %’ = head height as a percentage of the total photo height.” |
| 4 | `02-jobcard/apps/photo-studio/README.md` L 35‑L 36 | “Check each model card’s licence (MIT/Apache only)” conflicts with the earlier “Licence tags … ‘to confirm’ means not checked yet.” | Change to: “Pending licence verification – ensure every model is MIT/Apache before use.” |

---

### 🔮 Jyotish – gaps & quick fixes  

| # | File & line (approx.) | Gap / contradiction / unclear step | One‑line fix |
|---|-----------------------|------------------------------------|--------------|
| 1 | `02-jobcard/apps/jyotish/README.md` L 17‑L 18 | `npx serve .` runs an HTTP server; the PWA needs HTTPS for install prompts, but the README doesn’t mention it. | Add: “For installable PWA use `npx serve -l 443 --ssl` or open via `localhost` with HTTPS.” |
| 2 | `02-jobcard/apps/jyotish/README.md` L 19 (truncated) | The sentence ends abruptly “…manifest makes it installable w”. | Complete: “…manifest makes it installable with a home‑screen shortcut on supported browsers.” |

---

### 📚 Bhasha Kids – missing documentation  

| # | Issue | Fix |
|---|-------|-----|
| 1 | No `README.md` for Bhasha Kids exists in the repo, yet the weekly review asked to cover it. | Mark the app as **UNVERIFIED – README missing** and request the team to add the file before the next review. |

---  

*All references are based on the current repository snapshot; any line numbers may shift if the files change.*
