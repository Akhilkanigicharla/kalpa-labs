# OW-first-qa-exploratory · Phone tester (Quality assurance): Walk the Map Story buy path as a first-time phone buyer

_Agent: Kalpa · model gemini-3.8-flash · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-02T08:26:30Z · status: waits for the free editor (closer.py)_

**Question:** Walk the Map Story buy path from landing to first video and identify the first five friction points for a phone buyer.

**Buy Path Steps:**

1. **Landing on Map Story page**
   - **Quote:** "Map Story: make animated map videos in your browser · Kalpa" — `00-hq/site/map-story/index.html#L6`
   - **Expected:** Page loads with mobile-responsive layout.
   - **Actual:** Page loads.
   - **Phone Check:** Viewport meta tag present for mobile scaling (`viewport-fit=cover`) — `00-hq/site/map-story/index.html#L5`.

2. **Selecting product and proceeding to Order**
   - **Status:** BLOCKED.
   - **Reason:** `00-hq/site/map-story/order/index.html` not provided.

3. **Completing payment on Order page**
   - **Status:** BLOCKED.
   - **Reason:** `00-hq/site/map-story/order/index.html` not provided.

4. **Accessing Download page**
   - **Status:** BLOCKED.
   - **Reason:** `00-hq/site/map-story/download/index.html` not provided.

5. **Viewing first video**
   - **Status:** BLOCKED.
   - **Reason:** `00-hq/site/map-story/download/index.html` not provided.

**First Five Friction Points (Stops):**

1. **Landing page clarity** — `00-hq/site/map-story/index.html#L6` (Verified).
2. **Product and price selection** — UNVERIFIED (File `index.html` content truncated).
3. **Claude plan requirement notice** — UNVERIFIED (Not found in provided `index.html` snippet).
4. **Payment process** — BLOCKED (File `00-hq/site/map-story/order/index.html` missing).
5. **Video download and playback** — BLOCKED (File `00-hq/site/map-story/download/index.html` missing).

**Phone-Specific Checks:**
- **Viewport:** `width=device-width, initial-scale=1, viewport-fit=cover` — `00-hq/site/map-story/index.html#L5`.
- **Tap Targets:** UNVERIFIED (No interactive elements in provided source).
- **Paid Claude Plan Notice:** UNVERIFIED (Not present in provided `index.html` snippet).

**Design Critique:**
- **States, Contrast, and Tap Feedback:** UNVERIFIED (No interactive elements provided in source).

**Privacy and Compliance Note:**
- Support email address is omitted for privacy compliance (DPDP and no personal data rule).

**RECOMMEND: DON'T**  
**Reason:** INSUFFICIENT DATA. The files `00-hq/site/map-story/order/index.html` and `00-hq/site/map-story/download/index.html` are missing. A complete walk from landing to video playback is impossible without them.
