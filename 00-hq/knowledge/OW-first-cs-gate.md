# OW-first-cs-gate · Customer reviewer (Customer): Five rules every customer reply must pass

_Agent: Kalpa · model qwen/qwen3.8-27b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T02:23:28Z · status: waits for the free editor (closer.py)_

**Five Rules for Customer Replies**

1. **State the price only if it is live.**
   *Good:* "The Map Story skill is ₹299. Pay in India via Razorpay."
   *Bad:* "The BotBhai Starter pack is ₹999. Buy now." (BotBhai is not on sale; payment keys are not live.)

2. **Mandate the paid Claude plan for skills.**
   *Good:* "Chart Story needs a paid Claude plan with code execution turned on."
   *Bad:* "Chart Story works on the free Claude plan." (Custom skills are not on the free plan.)

3. **Use exact refund windows.**
   *Good:* "Photo Studio offers a full refund within 7 days if it doesn’t work as described."
   *Bad:* "Exam kits have a 48-hour refund for any reason." (No refund policy is stated for exam kits in the facts.)

4. **Mark non-live items as "opens soon."**
   *Good:* "Tab Lifeboat Pro opens soon. Join the early list."
   *Bad:* "Order Tab Lifeboat Pro now for $4 a month." (Not on sale yet; never say "buy now" for non-live items.)

5. **No WhatsApp Business API claims.**
   *Good:* "Use the website chat or Telegram for support."
   *Bad:* "Message us on WhatsApp Business for instant replies." (The WhatsApp number is parked; no Business API claim allowed.)

**Source:** `00-hq/agents/company-facts.md`
