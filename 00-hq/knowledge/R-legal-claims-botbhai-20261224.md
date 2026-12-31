# R-legal-claims-botbhai-20261224 · Claims and dark-patterns check: BotBhai add-on pages (Thursday)

_Agent: Satya · model @cf/zai-org/glm-4.7-flash · Vigil: PASS (@cf/openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-23T22:26:03Z · status: waits for the free editor (closer.py)_

**Scope:** 00-hq/site/botbhai/add-ons/index.html · Add-ons listing page for BotBhai  

**Findings (max 10, P0 first)**  

1. **P0 · L1** · `"Questions or help: <a href="mailto:hustlerlobo29@gmail.com"hustlerlobo29@gmail.com. We use your number only to reply to your request"` · **Rule:** Legal name, address, email & phone must appear in the site footer. · **Fix:** Add the company’s legal name, registered address and a contact phone number to the footer.  

2. **P0 · L2** · **MISSING:** grievance‑officer name and contact details in the footer. · **Rule:** Officer name and contact (48 h/1 month response) must be displayed. · **Fix:** Insert “Grievance Officer: [Name], email …, phone …” in the footer.  

3. **P0 · L29** · `"Tell us about your business. Akhil replies personally on WhatsApp."` · **Rule:** WhatsApp claims need an opt‑in log, STOP honoured; the number is parked, so the claim is misleading. · **Fix:** Remove the WhatsApp claim or add a clear opt‑in statement with STOP instructions and note the number is not active.  

4. **P0 · L3** · `"Pay for 10 months, use BotBhai for 12. For Lite, Standard and Pro."` · **Rule:** One final price; billing interval must be clear. · **Fix:** Show the total yearly price (e.g., “₹ X per year”) and state the billing cycle explicitly.  

5. **P0 · L8** · `"Pay for 10 months, use BotBhai for 12. For Lite, Standard and Pro."` · **Rule:** Auto‑renewal must be displayed at the price with an easy‑cancel option. · **Fix:** Add “Auto‑renews yearly at ₹ X; cancel anytime in your account.”  

6. **P0 · L26** · `"We use your number only to reply to your request."` · **Rule:** Must disclose data purpose, retention, delete route and contact. · **Fix:** Add a link to the privacy notice and a brief statement such as “We keep your data for X days; you may request deletion at [contact].”  

7. **P0 · L18** · `"One friendly offer message to past customers who agreed to hear from you, with a result count after 7 days."` · **Rule:** No guaranteed outcomes; an outcome disclaimer is required. · **Fix:** Append “Results may vary; we do not guarantee a specific count.”  

**Claims backed by the files**  
- Win‑back campaign price ₹999 per campaign (Company Facts).  
- Website glow‑up price ₹4,999 one‑time per website (Company Facts).  
- Free 14‑day BotBhai pilot (Company Facts).  

*Not legal advice: checked against Kalpa checks L1‑L30 only.*  

**Lawyer read:** NEEDS LAWYER – missing footer identity, grievance‑officer details, privacy‑notice wording and separate consent for WhatsApp marketing require legal review.
