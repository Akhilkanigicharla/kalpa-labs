# OW-first-sale-gaps · What stops a stranger paying today, product by product

_Agent: Kalpa · model qwen/qwen3.8-27b · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-01T03:52:26Z · status: waits for the free editor (closer.py)_

**Question:** What stops a stranger paying today, product by product?

**Data Sources:**
1. `COMPANY FACTS` (Locked file provided in prompt context)
2. *Note: No other repo files were provided in the prompt. All analysis relies strictly on the "COMPANY FACTS" text provided above. Any detail not explicitly in that text is marked UNVERIFIED.*

**Analysis:**

1.  **Map Story skill**
    *   **Can pay today?** Yes (India only).
    *   **First stuck point:** Needs a paid Claude plan with code execution turned on.
    *   **One change:** Provide a direct link to the Claude paid plan signup or a clear instruction on how to enable code execution.
    *   **Source:** `COMPANY FACTS` ("ON SALE TODAY... Map Story skill ₹299... need a paid Claude plan with code execution turned on").

2.  **Chart Story skill**
    *   **Can pay today?** Yes (India only).
    *   **First stuck point:** Needs a paid Claude plan with code execution turned on.
    *   **One change:** Provide a direct link to the Claude paid plan signup or a clear instruction on how to enable code execution.
    *   **Source:** `COMPANY FACTS` ("ON SALE TODAY... Chart Story skill ₹299... need a paid Claude plan with code execution turned on").

3.  **Both skills together**
    *   **Can pay today?** Yes (India only).
    *   **First stuck point:** Needs a paid Claude plan with code execution turned on.
    *   **One change:** Provide a direct link to the Claude paid plan signup or a clear instruction on how to enable code execution.
    *   **Source:** `COMPANY FACTS` ("ON SALE TODAY... both skills together ₹499... need a paid Claude plan with code execution turned on").

4.  **Made-for-you video**
    *   **Can pay today?** Yes (India only).
    *   **First stuck point:** No technical prerequisite mentioned, but payment method is Razorpay UPI/card. A stranger might not know how to initiate the order if the link is not obvious.
    *   **One change:** Ensure the "Pay in India" / order link is prominently displayed and functional on the live page.
    *   **Source:** `COMPANY FACTS` ("ON SALE TODAY... a made-for-you video ₹499... needs no Claude plan... Paying from outside India 'opens soon'... For the live Map Story / Chart Story items in India you may write the price and a 'Pay in India' / order link.").

5.  **BotBhai 14-day pilot**
    *   **Can pay today?** No (Free pilot, not a paid product yet).
    *   **First stuck point:** It is free, so there is no payment step. However, the task asks about *paying*. Since it is free, a stranger cannot "pay" for it today. If the question implies "start using," the stuck point is accessing the pilot.
    *   **One change:** N/A for payment. For access: Provide a clear sign-up link for the pilot.
    *   **Source:** `COMPANY FACTS` ("Free today: BotBhai 14-day pilot...").

6.  **Exam study tracker**
    *   **Can pay today?** No (Free).
    *   **First stuck point:** It is free, so no payment.
    *   **One change:** N/A for payment.
    *   **Source:** `COMPANY FACTS` ("Free today: ... exam study tracker...").

7.  **Telugu Deals calculators**
    *   **Can pay today?** No (Free).
    *   **First stuck point:** It is free, so no payment.
    *   **One change:** N/A for payment.
    *   **Source:** `COMPANY FACTS` ("Free today: ... Telugu Deals calculators...").

8.  **Tab Lifeboat free plan**
    *   **Can pay today?** No (Free).
    *   **First stuck point:** It is free, so no payment.
    *   **One change:** N/A for payment.
    *   **Source:** `COMPANY FACTS` ("Free today: ... Tab Lifeboat free plan.").

9.  **BotBhai Starter/Lite/Standard/Pro packs**
    *   **Can pay today?** No.
    *   **First stuck point:** "Charged only after a pilot and only if the owner says yes." Not on sale yet.
    *   **One change:** Launch the pilot-to-paid conversion flow.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Charged only after a pilot...").

10. **Exam kits**
    *   **Can pay today?** No.
    *   **First stuck point:** "Not on sale yet" (implied by "Decided prices (not on sale yet)" section and "NOTHING ELSE is on sale yet").
    *   **One change:** Launch the payment page for exam kits.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Exam kits: ₹199 a kit...").

11. **Tab Lifeboat Pro**
    *   **Can pay today?** No.
    *   **First stuck point:** "Not on sale yet; never say Pro can be bought."
    *   **One change:** Launch the payment page for Tab Lifeboat Pro.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Tab Lifeboat Pro... Not on sale yet...").

12. **Agent template**
    *   **Can pay today?** No.
    *   **First stuck point:** "Not on sale yet" (implied by "Decided prices (not on sale yet)" section).
    *   **One change:** Launch the payment page for the agent template.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Agent template: ₹299 / $9...").

13. **Kalpa Photo Studio**
    *   **Can pay today?** No.
    *   **First stuck point:** "Not on sale yet" (implied by "Decided prices (not on sale yet)" section).
    *   **One change:** Launch the payment page for Kalpa Photo Studio.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Kalpa Photo Studio: ₹99...").

14. **Telugu naming kit**
    *   **Can pay today?** No.
    *   **First stuck point:** "Held until the names are reviewed by a Telugu speaker and a priest."
    *   **One change:** Complete the review process.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Telugu naming kit: ₹199 (held until the names are reviewed...").

15. **Bhasha Kids family pack**
    *   **Can pay today?** No.
    *   **First stuck point:** "Held."
    *   **One change:** Release the hold.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Bhasha Kids family pack: $9.99 (held).").

16. **Kalpa QR shop stand**
    *   **Can pay today?** No.
    *   **First stuck point:** "Not on sale yet" (implied by "Decided prices (not on sale yet)" section).
    *   **One change:** Launch the payment page for Kalpa QR shop stand.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Kalpa QR shop stand: ₹399.").

17. **Kalpa QR Pro**
    *   **Can pay today?** No.
    *   **First stuck point:** "Not live yet."
    *   **One change:** Make the product live.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... Kalpa QR Pro... Not live yet.").

18. **SearchMyAIChats Pro**
    *   **Can pay today?** No.
    *   **First stuck point:** "Not live yet."
    *   **One change:** Make the product live.
    *   **Source:** `COMPANY FACTS` ("Decided prices (not on sale yet)... SearchMyAIChats Pro... Not live yet.").

**Ranking by Fewest Steps Left to Pay (for products NOT currently on sale):**

1.  **Agent template, Kalpa Photo Studio, Kalpa QR shop stand, Exam kits, Tab Lifeboat Pro, BotBhai packs:**
    *   *Steps left:* 1 (Launch payment page).
    *   *Reason:* Prices are decided. Only the "live" status is missing.
    *   *Source:* `COMPANY FACTS` ("Decided prices (not on sale yet)").

2.  **Telugu naming kit:**
    *   *Steps left:* 2 (Complete review -> Launch payment page).
    *   *Reason:* Held for review.
    *   *Source:* `COMPANY FACTS` ("held until the names are reviewed...").

3.  **Bhasha Kids family pack:**
    *   *Steps left:* 2 (Release hold -> Launch payment page).
    *   *Reason:* Held.
    *   *Source:* `COMPANY FACTS` ("(held)").

4.  **Kalpa QR Pro, SearchMyAIChats Pro:**
    *   *Steps left:* 2 (Make live -> Launch payment page).
    *   *Reason:* "Not live yet."
    *   *Source:* `COMPANY FACTS` ("Not live yet.").

**RECOMMEND:**
Focus on the 4 products currently on sale (Map Story, Chart Story, Both Skills, Made-for-you video). The only friction is the Claude plan requirement for the skills. Ensure the "Pay in India" link is prominent. For the other products, the primary gap is simply launching the payment infrastructure.

**DON'T:**
Do not attempt to sell any product listed under "Decided prices (not on sale yet)" or "Free today" as a paid item. Do not claim international payment is available for the on-sale items.

**INSUFFICIENT DATA:**
No details on the specific user interface or checkout flow for the on-sale items beyond the price and payment method (Razorpay). The "first stuck point" for the on-sale items is inferred from the requirement of a paid Claude plan, which is a prerequisite, not a payment step itself. The actual payment step is assumed to be the Razorpay link.
