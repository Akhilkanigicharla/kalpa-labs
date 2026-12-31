# OW-first-qa-e2e · End-to-end test engineer (Quality assurance): The end-to-end test the buying path is missing

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-31T23:53:31Z · status: waits for the free editor (closer.py)_

Assumptions:
1. The buying path follows the flow: Landing Page -> Plan Selection -> Razorpay Gateway -> Success/Delivery.
2. "Delivery" for skills means providing the prompt/code; for videos, it means a custom file.
3. The "Paid Claude plan" notice is a mandatory disclosure for skills.

Missing End-to-End Test Cases (Worst First)

1. Payment Success and Delivery (P0)
- Step: Select Map Story skill (₹299) -> Click "Pay in India" (UNVERIFIED) -> Complete Razorpay UPI payment.
- Expected: User reaches success page and receives skill access.
- Actual: Missing. No test in `08-microapps/map-story/tests/test_service.py` covers the Razorpay callback to delivery.
- Pass/Fail: Pass if skill is delivered upon payment confirmation.

2. Paid Claude Plan Notice (P0)
- Step: Navigate to Map Story skill purchase section on mobile viewport.
- Expected: Text stating "paid Claude plan with code execution turned on" is visible and legible.
- Actual: UNVERIFIED. `00-hq/site/tests/mapstory.test.mjs` does not explicitly assert this specific text visibility.
- Pass/Fail: Pass if notice is present before the payment button.

3. International Access Restriction (P1)
- Step: Access the Map Story page from a non-India IP address.
- Expected: Payment links are replaced with "opens soon".
- Actual: UNVERIFIED. No test case for geo-blocking or regional text switching.
- Pass/Fail: Pass if "opens soon" is shown to non-India users.

4. Refund Window Validation (P2)
- Step: Trigger a refund request for a Map Story skill 6 days after purchase.
- Expected: System accepts request for full refund if it does not work as described.
- Actual: Missing. No logic in `test_service.py` to validate the 7-day window.
- Pass/Fail: Pass if refund is granted within 7 days.

5. Made-for-you Video Path (P2)
- Step: Select "made-for-you video" (₹499) -> Complete payment.
- Expected: Order is recorded; no "Paid Claude plan" notice is shown (as it is not needed for videos).
- Actual: UNVERIFIED. Existing tests focus on the skill, not the video service.
- Pass/Fail: Pass if video order is processed without skill-specific requirements.

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: none needed for these findings.
