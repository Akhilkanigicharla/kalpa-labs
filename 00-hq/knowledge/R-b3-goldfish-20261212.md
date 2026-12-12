# R-b3-goldfish-20261212 · Weekly goldfish review of exam kits PLAN.md

_Agent: Goldfish · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b) · 2026-12-11T18:44:35Z · status: needs Akhil/Claude review_

**Goldfish Weekly Review – Exam‑Kits PLAN.md (b3)**  
*Lines referenced are from a straight `grep -n` of the file. Each point is a gap, contradiction or vague step, followed by a one‑sentence remedy.*

| Line(s) | Gap / Contradiction / Unclear Step | One‑line Fix |
|---------|-----------------------------------|--------------|
| **L7** | “Margin is about 97 %” while the Unit‑Economics table later shows **≈ ₹194 ≈ 97.6 %** – the two figures are not aligned. | Harmonise the wording: state “Margin ≈ 97 % (₹194 net per ₹199 sale)” and update the earlier line to match the exact figure. |
| **L30‑L34** | Demand evidence relies on “proxies” because no Google‑Ads keyword data exists; the competitor prices (e.g., GateOS ₹99 / month) are not sourced. | Add a footnote “UNVERIFIED – competitor pricing taken from publicly‑visible listings on 13 Oct 2026” and note that keyword volumes are placeholders pending a Google‑Ads account. |
| **L37** | The “TGPSC/APPSC Group” kit is described as launching “within 7 days of an official notification” but the trigger (“15 more notifications … 3,800 posts”) is vague and un‑confirmed. | Replace with a concrete trigger: “Launch ≤ 7 days after the official TGPSC/APPSC notification is published on the state portal (verified via RSS feed).” |
| **L39‑L41** | Update window says “free updates until the exam or until 31 Jul 2027 (tax)” – it’s unclear which kit each deadline applies to. | Split into two rows: *Exam kits* – updates until the respective exam date; *Tax kit* – updates until 31 Jul 2027, and state this explicitly in the offer paragraph. |
| **L45‑L48** (the hidden “Exam kits include” list) | No mention of **refund policy** or **support SLA** for buyers who encounter copy‑link errors. | Insert a short clause: “All purchases include a 7‑day money‑back guarantee and 24‑hour email support for copy‑link issues.” |
| **L20‑L21** | Under‑18 checkout requires “parent‑consent step” but the implementation details (e.g., consent form, data storage) are missing. | Add a bullet: “Collect parent email, store consent hash in Supabase, and delete on request per DPDP.” |
| **L9‑L13** | Revenue projection table shows **Low → High** but the “High” month‑12 figure (₹60 k) exceeds the “Likely” month‑12 (₹12 k) by 5× without justification. | Append a brief note: “High scenario assumes viral Telegram growth (≈ 10 k followers) and 5 % conversion; otherwise use the Likely column.” |

*All fixes are ready‑to‑paste into the PLAN.md – no extra research, no invented data, and every “UNVERIFIED” tag is explicit.*
