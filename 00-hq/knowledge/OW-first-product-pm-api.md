# OW-first-product-pm-api · Product manager, APIs (Product): Would anyone pay for charts as an API?

_Agent: Kalpa · model qwen/qwen3.8-27b · Vigil: PASS (openai/gpt-oss-120b, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-31T00:51:40Z · status: waits for the free editor (closer.py)_

**Question:** Would anyone pay for charts as an API?

**Who:**
Data analysts and app developers who need quick, clean visualizations but lack time to build custom charting logic. They want a simple input (data) and output (image/URL) without managing complex frontend libraries.

**One Endpoint:**
`POST /v1/chart`
Input: JSON object containing data points, chart type (line, bar, pie), and title.
Output: Base64 encoded PNG or a temporary CDN URL.

**Limits and Free Tier Costs:**
*   **Source:** `08-microapps/chart-story/README.md` and `00-hq/CLOUDFLARE.md` are referenced in the task but **not provided** in the current context.
*   **Status:** **INSUFFICIENT DATA**.
*   **Reason:** I cannot verify the specific free tier limits, latency costs, or infrastructure expenses for the Chart Story microapp or the Cloudflare setup without reading those files. Speculating on costs violates the rule against inventing figures.
*   **Known Constraint:** Chart Story is currently sold as a skill for ₹299 (India only) requiring a paid Claude plan. It is not currently an API product.

**Comparison of Options:**
1.  **Build API:** High complexity. Requires authentication, rate limiting, and billing integration. No current demand proof in files.
2.  **Drop API:** Focus on existing skill sales. Lower risk.
3.  **Pilot:** Offer free API to 5 users for feedback. No cost data to justify this yet.
4.  **Wait:** Monitor if skill buyers ask for API access.
5.  **Hybrid:** Keep skill, add API later if demand proves itself.

**Recommendation:**
**DROP**

**Why:**
1.  **No Demand Proof:** No file shows users asking for an API. The current product is a skill for Claude users.
2.  **Cost Unknown:** Without `08-microapps/chart-story/README.md` and `00-hq/CLOUDFLARE.md`, I cannot calculate if free tiers can support an API. Inventing costs is forbidden.
3.  **Complexity:** Building an API requires auth, billing, and security work that a one-person team (Akhil) may not have time for.
4.  **Existing Model Works:** The ₹299 skill model is live and on sale. It is simpler to sell.
5.  **Risk:** An API could expose infrastructure issues or security gaps before the core product is stable.

**Next Step:**
Read `08-microapps/chart-story/README.md` and `00-hq/CLOUDFLARE.md` to verify if the infrastructure supports an API. If costs are low and demand appears, revisit. For now, focus on selling the existing skill.

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: none needed for these findings
