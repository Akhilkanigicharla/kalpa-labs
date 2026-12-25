# W-first-sale-gaps · What stops a stranger paying today, product by product

_Agent: Disha · model qwen/qwen3.8-27b · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-25T11:22:14Z · status: waits for the free editor (closer.py)_

**Task:** Identify what stops a stranger from paying today for each product in the provided files, the first step where they get stuck, and the one change that removes it.

**Data Source:** `00-hq/status/money-loop.json` (provided in context).
**Company Facts:** `COMPANY FACTS` (provided in system prompt).

**Analysis:**

1.  **Map Story / Chart Story Skills**
    *   **Can a stranger pay today?** Yes (India only).
    *   **Source:** `COMPANY FACTS` states "ON SALE TODAY (India only...): Map Story skill ₹299; Chart Story skill ₹299".
    *   **First Stuck Point:** The `money-loop.json` file does not list "Map Story" or "Chart Story" as streams. It lists `kits`, `apps`, `pinveil`, etc. However, `COMPANY FACTS` says they are on sale via Razorpay. The `money-loop.json` notes that `ceo_autopilot.py` opens buy pages. Since `COMPANY FACTS` confirms they are live in India, the "stuck" point for a *stranger* is likely the requirement for a **paid Claude plan with code execution**. `COMPANY FACTS` says: "The two skills need a paid Claude plan... custom skills are not on the free plan". A stranger who buys the skill but doesn't have a paid Claude plan cannot use it. This is a usage barrier, not a payment barrier. The payment barrier is "outside India" (opens soon).
    *   **Correction:** The task asks what stops them *paying*. For India, they can pay. For outside India, they cannot. The "first step where they get stuck" for a global stranger is the geographic restriction.
    *   **One Change:** Enable international payments (currently "opens soon").

2.  **Made-for-you Video**
    *   **Can a stranger pay today?** Yes (India only).
    *   **Source:** `COMPANY FACTS` states "a made-for-you video ₹499" under "ON SALE TODAY (India only)".
    *   **First Stuck Point:** Same as above. Outside India, payment is "opens soon".
    *   **One Change:** Enable international payments.

3.  **Exam Kits**
    *   **Can a stranger pay today?** No.
    *   **Source:** `money-loop.json` stream `kits` has `closed_marker`: "Payments open soon". `COMPANY FACTS` lists them under "Decided prices (not on sale yet)".
    *   **First Stuck Point:** The buy page displays "Payments open soon" instead of a checkout button.
    *   **One Change:** Akhil must approve the kits for sale (Gate: "Akhil wants to see a finished kit worth more than the free tracker before kits go on sale").

4.  **Photo Studio App**
    *   **Can a stranger pay today?** No.
    *   **Source:** `money-loop.json` stream `apps` has `closed_marker`: "Payments open soon". `COMPANY FACTS` lists it under "Decided prices (not on sale yet)".
    *   **First Stuck Point:** The buy page displays "Payments open soon".
    *   **One Change:** Akhil must turn it on (Gate: "Off sale at Akhil's word (24 Dec)").

5.  **PinVeil Secure PIN Pad**
    *   **Can a stranger pay today?** No.
    *   **Source:** `money-loop.json` stream `pinveil` has `buy_url`: "" (empty) and `closed_marker`: "" (empty, but implied not live as it is "planned"). `COMPANY FACTS` does not list it as on sale.
    *   **First Stuck Point:** There is no buy URL.
    *   **One Change:** Build the product and create a buy page.

6.  **BotBhai**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` lists it under "Decided prices (not on sale yet)". `money-loop.json` does not list a `botbhai` stream in the visible portion, but the `COMPANY FACTS` rule is explicit: "NOTHING ELSE is on sale yet... For everything else... write 'opens soon'".
    *   **First Stuck Point:** No live payment link exists.
    *   **One Change:** Akhil must launch the pilot and then the paid tiers (Gate: "Charged only after a pilot and only if the owner says yes").

7.  **Tab Lifeboat Pro**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` states "Not on sale yet; never say Pro can be bought."
    *   **First Stuck Point:** No payment mechanism is active.
    *   **One Change:** Akhil must launch Pro.

8.  **Agent Template**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` lists it under "Decided prices (not on sale yet)".
    *   **First Stuck Point:** No live payment link.
    *   **One Change:** Akhil must launch it.

9.  **Telugu Naming Kit**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` lists it under "Decided prices (not on sale yet)" and notes it is "held until the names are reviewed".
    *   **First Stuck Point:** Product is held for review.
    *   **One Change:** Complete the review by a Telugu speaker and a priest.

10. **Bhasha Kids Family Pack**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` lists it under "Decided prices (not on sale yet)" and notes it is "held".
    *   **First Stuck Point:** Product is held.
    *   **One Change:** Akhil must release it.

11. **Kalpa QR Shop Stand**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` lists it under "Decided prices (not on sale yet)".
    *   **First Stuck Point:** No live payment link.
    *   **One Change:** Akhil must launch it.

12. **Kalpa QR Pro**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` states "Not live yet."
    *   **First Stuck Point:** No live payment link.
    *   **One Change:** Akhil must launch it.

13. **SearchMyAIChats Pro**
    *   **Can a stranger pay today?** No.
    *   **Source:** `COMPANY FACTS` states "Not live yet."
    *   **First Stuck Point:** No live payment link.
    *   **One Change:** Akhil must launch it.

**Ranking by Fewest Steps Left to Pay:**

1.  **Map Story / Chart Story / Made-for-you Video:** 0 steps for India (can pay now). 1 step for Outside India (enable international payments).
2.  **Exam Kits:** 1 step (Akhil approval to open sales).
3.  **Photo Studio App:** 1 step (Akhil approval to open sales).
4.  **BotBhai:** 2 steps (Complete pilot, then Akhil approval for paid tiers).
5.  **Telugu Naming Kit:** 2 steps (Review by speaker/priest, then Akhil approval).
6.  **PinVeil:** 3+ steps (Build product, create page, Akhil approval).
7.  **Tab Lifeboat Pro / Agent Template / Bhasha Kids / QR Shop Stand / QR Pro / SearchMyAIChats Pro:** 1 step (Akhil approval to launch), assuming the product is built. If not built, more steps. `money-loop.json` only details `kits`, `apps`, `pinveil`. The others are not in the `money-loop.json` visible portion, so their "steps" are unknown except for the gate of "Not on sale".

**Refined Ranking (based on "steps left" to enable payment):**

1.  **Map Story / Chart Story / Made-for-you Video:** **0 steps** (for India). **1 step** (for global: enable intl payments).
2.  **Exam Kits:** **1 step** (Akhil opens sales).
3.  **Photo Studio App:** **1 step** (Akhil opens sales).
4.  **BotBhai:** **2 steps** (Pilot completion, Akhil approval).
5.  **Telugu Naming Kit:** **2 steps** (Review, Akhil approval).
6.  **PinVeil:** **3 steps** (Build, Page, Akhil approval).
7.  **Others (Tab Lifeboat Pro, Agent Template, etc.):** **1 step** (Akhil approval) *if* built. But since they are not in `money-loop.json`, we don't know if they are built. `COMPANY FACTS` says "Not on sale yet". The primary blocker is Akhil's launch decision.

**Final Table:**

| Product | Can Pay Today? | First Stuck Point | One Change to Remove It | Source File |
| :--- | :--- | :--- | :--- | :--- |
| Map Story / Chart Story / Made-for-you Video | Yes (India) / No (Abroad) | Geographic restriction for abroad | Enable international payments | `COMPANY FACTS` |
| Exam Kits | No | "Payments open soon" marker | Akhil approves kits for sale | `00-hq/status/money-loop.json` |
| Photo Studio App | No | "Payments open soon" marker | Akhil turns on sales | `00-hq/status/money-loop.json` |
| PinVeil | No | No buy URL | Build product and create buy page | `00-hq/status/money-loop.json` |
| BotBhai | No | No live payment link | Complete pilot and Akhil approves paid tiers | `COMPANY FACTS` |
| Tab Lifeboat Pro | No | No live payment link | Akhil launches Pro | `COMPANY FACTS` |
| Agent Template | No | No live payment link | Akhil launches template | `COMPANY FACTS` |
| Telugu Naming Kit | No | Held for review | Complete review by speaker/priest | `COMPANY FACTS` |
| Bhasha Kids Pack | No | Held | Akhil releases pack | `COMPANY FACTS` |
| Kalpa QR Shop Stand | No | No live payment link | Akhil launches stand | `COMPANY FACTS` |
| Kalpa QR Pro | No | No live payment link | Akhil launches Pro | `COMPANY FACTS` |
| SearchMyAIChats Pro | No | No live payment link | Akhil launches Pro | `COMPANY FACTS` |

**RECOMMEND:**
1.  **Enable international payments** for Map Story/Chart Story/Video. This is the only product group currently taking money, and it is blocked for all non-Indian users. This is the highest-leverage single change.
2.  **Akhil to approve Exam Kits and Photo Studio.** These are the next in line per `money-loop.json`. The gates are purely Akhil's decision ("Akhil wants to see...", "Off sale at Akhil's word").

**DON'T:**
1.  Do not attempt to sell BotBhai or other "not on sale" products. `COMPANY FACTS` explicitly forbids "buy now" language for them.
2.  Do not assume PinVeil is ready. It is marked "planned" with no buy URL.

**INSUFFICIENT DATA:**
1.  The `money-loop.json` file was truncated. We do not have the full details for streams beyond `pinveil` (e.g., if BotBhai or others have specific technical gates like "Netlify values" similar to Kits). However, `COMPANY FACTS` provides the high-level status ("Not on sale yet"), which is sufficient to identify the primary blocker (Akhil's launch decision).
