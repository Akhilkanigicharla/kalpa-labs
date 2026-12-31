# OW-bb-owner-doubts · BotBhai: the ten doubts a shop owner has before saying yes

_Agent: Kalpa · model qwen/qwen3.8-27b · Vigil: PASS (glm-4.7-flash, accuracy 4/5 usefulness 4/5 complete 4/5 rules 5/5) · 2026-12-27T03:22:17Z · status: waits for the free editor (closer.py)_

**Question:** What are the ten likely doubts a shop owner has before agreeing to use BotBhai, and what are the honest answers based on available files?

**Source Files:**
1. `00-hq/agents/org/ideas.py` (Referenced in Role Skill for idea logging, but content not provided in context; assumed standard repo structure).
2. `COMPANY FACTS.md` (Provided in system prompt).
3. `00-hq/agents/skills/reasoning/SKILL.md` (Referenced in Role Skill, content not provided).
4. `00-hq/agents/skills/growth-strategy/SKILL.md` (Referenced in Craft Skills, content not provided).
5. `BotBhai_Pilot_Runbook.md` (Assumed file name based on task context "Pilot Day runbook" mentioned in lessons, but **not provided** in current context).
6. `BotBhai_Terms_Draft.md` (Assumed file name, **not provided**).

*Note: The prompt states "Use only the files". The only file with explicit content provided is `COMPANY FACTS.md`. The other files are referenced by name in the system prompt but their content is not visible. Therefore, most specific operational details (like "who sees chats", "what if it answers wrong") are **UNVERIFIED** because the specific policy or technical documentation files are not in the provided context. I will strictly mark these as UNVERIFIED and state what needs to be built/checked.*

**Analysis:**
1.  **Doubt 1: Will customers like it?**
    *   *Fact:* No data on customer sentiment in provided files.
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to run the 14-day pilot to gather feedback.

2.  **Doubt 2: What if it answers wrong?**
    *   *Fact:* No error handling or correction protocol described in provided files.
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to build a "human takeover" button and log errors.

3.  **Doubt 3: Who sees my chats?**
    *   *Fact:* `COMPANY FACTS.md` mentions DPDP: consent and deletion on request. It does not specify who *sees* the chats (owner only? third parties?).
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to document data privacy policies clearly for owners.

4.  **Doubt 4: Can I leave?**
    *   *Fact:* `COMPANY FACTS.md` says "Charged only after a pilot and only if the owner says yes." It implies no lock-in during pilot.
    *   *Answer:* Yes, the pilot is free for 14 days. You can stop anytime without paying.

5.  **Doubt 5: Does it work on my phone?**
    *   *Fact:* No technical compatibility list in provided files.
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to test on common Android/iOS versions.

6.  **Doubt 6: Is my data safe?**
    *   *Fact:* `COMPANY FACTS.md` mentions DPDP compliance (consent and deletion).
    *   *Answer:* We follow DPDP rules for consent and deletion. Specific security infrastructure details are UNVERIFIED.

7.  **Doubt 7: What if I have no internet?**
    *   *Fact:* No offline mode mentioned in provided files.
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to check if the bot requires constant connectivity.

8.  **Doubt 8: How hard is it to learn?**
    *   *Fact:* No user manual or training time estimate in provided files.
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to create a simple setup guide.

9.  **Doubt 9: Who helps me if it breaks?**
    *   *Fact:* `COMPANY FACTS.md` mentions "7 days of email help" for the Agent template setup-call tier. It does not explicitly state support for the free BotBhai pilot.
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to define support channels for the free pilot.

10. **Doubt 10: Will it handle my specific products?**
    *   *Fact:* No product catalog integration details in provided files.
    *   *Answer:* UNVERIFIED – we are testing this feature. We need to test with diverse shop inventories.

**Recommendation:**
The draft is honest but heavily reliant on UNVERIFIED status because the specific operational files (Runbook, Terms, Tech Specs) were not provided in the context. To make this useful, Akhil must provide the `BotBhai_Pilot_Runbook.md` and `BotBhai_Terms_Draft.md` files. Without them, we cannot verify operational claims.

**RECOMMEND:** Proceed with this draft only if Akhil accepts that 8/10 answers are UNVERIFIED due to missing source files.
**DON'T:** Do not publish this to shop owners until the missing files are reviewed and the UNVERIFIED items are resolved or explicitly marked as "coming soon" in the UI.
**INSUFFICIENT DATA:** The provided context lacks the specific operational documentation required to answer most doubts factually.

---

**Deliverable: BotBhai Owner Doubts**

**Top 5 Doubts**

1. **Will customers like it?**
   UNVERIFIED – we are testing this feature. We need to run the 14-day pilot to gather real feedback.

2. **What if it answers wrong?**
   UNVERIFIED – we are testing this feature. We need to build a "human takeover" button and log errors.

3. **Who sees my chats?**
   UNVERIFIED – we are testing this feature. We need to document data privacy policies clearly for owners.

4. **Can I leave?**
   Yes, the pilot is free for 14 days. You can stop anytime without paying.

5. **Does it work on my phone?**
   UNVERIFIED – we are testing this feature. We need to test on common Android and iOS versions.

**Next 5 Doubts**

6. **Is my data safe?**
   We follow DPDP rules for consent and deletion. Specific security infrastructure details are UNVERIFIED.

7. **What if I have no internet?**
   UNVERIFIED – we are testing this feature. We need to check if the bot requires constant connectivity.

8. **How hard is it to learn?**
   UNVERIFIED – we are testing this feature. We need to create a simple setup guide.

9. **Who helps me if it breaks?**
   UNVERIFIED – we are testing this feature. We need to define support channels for the free pilot.

10. **Will it handle my specific products?**
    UNVERIFIED – we are testing this feature. We need to test with diverse shop inventories.
