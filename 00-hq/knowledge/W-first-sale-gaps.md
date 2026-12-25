# W-first-sale-gaps · What stops a stranger paying today, product by product

_Agent: Disha · model gemini-3.6-flash · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-25T09:44:29Z · status: waits for the free editor (closer.py)_

Question: Can a stranger pay for products today, where do they get stuck, and what single change removes the blocker?

### Products Ranked by Fewest Steps Left

1. Map Story skill
- Can pay today: Yes in India (₹299); No abroad (Source: COMPANY FACTS).
- First step stuck: Needs paid Claude plan with code execution enabled. Abroad buyers see "opens soon" (Source: COMPANY FACTS). Specific money-loop step data is UNVERIFIED due to truncated `00-hq/status/money-loop.json`.
- One change: Enable international payment gateway integration.

2. Chart Story skill
- Can pay today: Yes in India (₹299); No abroad (Source: COMPANY FACTS).
- First step stuck: Needs paid Claude plan with code execution enabled. Abroad buyers see "opens soon" (Source: COMPANY FACTS). Specific money-loop step data is UNVERIFIED due to truncated `00-hq/status/money-loop.json`.
- One change: Enable international payment gateway integration.

3. Exam Kits (₹199)
- Can pay today: No (Source: `00-hq/status/money-loop.json`).
- First step stuck: Closed marker reads "Payments open soon". Gate requires founder sign-off on a finished kit (Source: `00-hq/status/money-loop.json`).
- One change: Founder approves the finished kit and enables the Razorpay checkout gate.

4. Photo Studio app (₹99)
- Can pay today: No (Source: `00-hq/status/money-loop.json`).
- First step stuck: Closed marker reads "Payments open soon". Gate requires founder turn-on word and PayPal keys (Source: `00-hq/status/money-loop.json`).
- One change: Founder turns the product back on and adds Netlify payment keys.

5. PinVeil secure PIN pad
- Can pay today: No (Source: `00-hq/status/money-loop.json`).
- First step stuck: Listed as planned with an empty buy URL (Source: `00-hq/status/money-loop.json`).
- One change: Build the product landing page and wire checkout links.

### Recommendation
RECOMMEND: Focus on launching abroad checkout for Map Story and Chart Story first, as they already take real money in India today.

### Idea for `00-hq/agents/org/ideas.py`
- Proposal: Update `00-hq/status/money-loop.json` with full JSON schemas for Map Story and Chart Story skills so automated agents can track their money loops without truncated data. Source: https://kalpalabs.dpdns.org/map-story
