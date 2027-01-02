# OW-first-qa-e2e · End-to-end test engineer (Quality assurance): The end-to-end test the buying path is missing

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-02T03:30:41Z · status: waits for the free editor (closer.py)_

Assumptions:
- I am comparing the existing tests in `00-hq/site/tests/mapstory.test.mjs` against the buying path requirements (pay, download, order, change, refund) and the product rules in `map-story-facts.md`.
- The `rzp` mock in the test file can simulate a "refunded" status.

Missing test cases for the Map Story buying path:

1. Refund Access Block: Pay for a skill or video, then simulate a Razorpay refund. Verify that the API returns a 402 error when trying to download the file or access the skill.
2. Bundle Unlock: Pay for the "both skills" option. Verify that the unlock key grants access to both the Map Story and Chart Story skill files.
3. Unpaid Brief Expiry: Submit a brief but do not pay. Simulate a 2-day time jump. Verify that the brief is deleted and cannot be claimed.
4. Post-Delivery Expiry: Pay and receive a video. Simulate a 30-day time jump. Verify that the video file and brief are deleted.
5. Change Request Limit: Request one free change for a made-for-you video. Attempt a second change request. Verify that the system identifies the second request as not free.
