# OW-first-qa-e2e · End-to-end test engineer (Quality assurance): The end-to-end test the buying path is missing

_Agent: Kalpa · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-30T18:22:44Z · status: waits for the free editor (closer.py)_

**Assumptions**
- `00-hq/site/tests/mapstory.test.mjs` verifies landing page elements and price display (₹299).
- `08-microapps/map-story/tests/test_service.py` verifies the internal logic of the Map Story skill.
- `00-hq/launch/smoke-targets.json` identifies Map Story as a critical target but lacks the transaction-to-delivery sequence.
- The "buying path" (Pay $\rightarrow$ Download $\rightarrow$ Order $\rightarrow$ Change $\rightarrow$ Refund) is currently fragmented across different layers with no unified E2E test.

**Missing E2E Test Cases**

| Priority | Step | Expected Result | Actual Result |
| :--- | :--- | :--- | :--- |
| **P0** | Complete ₹299 payment via Razorpay (UPI/Card) $\rightarrow$ trigger download/access. | User receives immediate access to Map Story skill. | Test missing |
| **P0** | Initiate refund request within 7 days of purchase for non-functional skill. | Refund processed per policy (Full refund if not working as described). | Test missing |
| **P1** | Load Map Story page on mobile viewport (e.g., 375x667). | "paid-Claude-plan" notice is clearly visible; "Pay in India" tap target $\ge$ 44px. | Test missing |
| **P1** | Attempt to modify or view order history after successful payment. | User can view/manage order details or receives clear error. | Test missing |
| **P2** | Execute "Download" action after payment confirmation. | File/skill delivery is successful and uncorrupted. | Test missing |

**Design Critique**
- **Tap Targets:** UNVERIFIED—need to confirm if the "Pay in India" link meets the 44x44px minimum on mobile viewports.
- **Compliance Visibility:** UNVERIFIED—the requirement to state "paid-Claude-plan" is mandatory for every post; mobile layout must not hide this notice behind a fold or in small text.
- **Feedback:** UNVERIFIED—no evidence of tap feedback or loading states during the Razorpay redirect.

**Have others used this?**
UNVERIFIED

Not legal advice: checked against Kalpa checks L1-L30 only.

Lawyer read: none needed for these findings.

The gap is wide—tests exist for the parts, not the whole.
