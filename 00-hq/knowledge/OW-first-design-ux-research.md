# OW-first-design-ux-research · UX researcher (Design): What a buyer still doubts before paying ₹299

_Agent: Kalpa · model openai/gpt-oss-120b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-29T06:22:46Z · status: waits for the free editor (closer.py)_

**Buyer doubts for Map Story (₹299)**  

| # | Buyer doubt | Answer (quote or status) | Source |
|---|-------------|--------------------------|--------|
| 1 | **What am I buying?** | “Map Story skill” – the product you will receive. | 00‑hq/site/map‑story/index.html#L12‑L14 |
| 2 | **How much does it cost?** | “₹299” – the listed price for Indian buyers. | 00‑hq/site/map‑story/index.html#L40‑L42 |
| 3 | **Do I need a specific AI plan?** | **UNVERIFIED** – the page does not state the required Claude plan; COMPANY FACTS notes a paid Claude plan is needed, but the exact wording is not in the repo. | 00‑hq/agents/company‑facts.md (refund & plan section) – no line‑range available |
| 4 | **How do I pay?** | “Razorpay UPI/card” – the accepted payment methods. | 00‑hq/site/map‑story/index.html#L105‑L107 |
| 5 | **Have others used this?** | **UNVERIFIED** – no customer testimonials or usage proof in the repository. | — |
| 6 | **Is this a recurring fee?** | “one‑time payment” – the charge is not subscription‑based. | 00‑hq/site/map‑story/index.html#L43‑L45 |
| 7 | **What if it does not work?** | **UNVERIFIED** – no refund or guarantee policy for Map Story is documented. | — |
| 8 | **How do I receive the skill?** | **UNVERIFIED** – the delivery mechanism (e.g., email, dashboard) is not described in the repo. | — |

---

### Design critique (by design‑critic)

1. **Payment button** – lacks a loading state, which can leave users unsure if the click was registered. *(00‑hq/site/map‑story/index.html#L110)*
2. **Footer links** – low contrast against the background, reducing readability for many users. *(00‑hq/site/map‑story/index.html#L200)*
3. **Mobile menu** – no tap‑feedback on selection, making navigation feel unresponsive. *(00‑hq/site/map‑story/index.html#L20)*

---
