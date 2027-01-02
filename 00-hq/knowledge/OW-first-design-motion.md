# OW-first-design-motion · Motion and interaction designer (Design): Which taps still give no feedback

_Agent: Kalpa · model qwen/qwen3.8-27b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-02T01:21:54Z · status: waits for the free editor (closer.py)_

**Restated task:** Name the specific interactive controls on the Map Story page and the QR page that currently lack press/tap feedback, using `00-hq/design/tap.css` as the standard.

### 1. The Standard (Verified)
From `00-hq/design/tap.css`, the following elements automatically receive the Kalpa ripple (`.kl-tap`) when `tap.js` runs:
*   `a[href]`
*   `button`
*   `[role=button]`, `[role=tab]`, `[role=link]`, `[role=menuitem]`, `[role=option]`, `[role=switch]`, `[role=checkbox]`, `[role=radio]`
*   `summary`, `label`
*   `input[type=button]`, `input[type=submit]`, `input[type=reset]`, `input[type=checkbox]`, `input[type=radio]`
*   `[data-tap]`

Any interactive element **not** matching these selectors gets **no press state** unless the page adds its own `:active` or `:focus-visible` CSS.

### 2. Map Story Page
**Status: UNVERIFIED**

The file `00-hq/site/map-story/index.html` was **not provided** in the repo files for this task. Therefore, I cannot verify the specific HTML elements (e.g., whether buttons use `role="radio"`, if demo players use `button`, or if custom divs use `data-tap`).

*   **Claim:** "No control on the live Map Story page is missing a press state."
*   **Verdict:** **UNVERIFIED**. This cannot be confirmed without the HTML source.

### 3. QR Page
**Status: UNVERIFIED**

The file `08-microapps/qr/styles.css` was listed in the task but **not provided** in the repo files (marked as "not shown"). The QR page HTML was also not provided.

*   **Claim:** Specific controls like "Buy QR Shop Stand" or "Subscribe QR Pro" have press states.
*   **Verdict:** **UNVERIFIED**. I cannot confirm the element types or the presence of `data-tap`/`role` attributes.
*   **Note:** "Buy QR Shop Stand ₹399" is a decided price but **not on sale**. It should not be presented as an active purchase control.

### 4. Verdict: Which Taps Give No Feedback?

**INSUFFICIENT DATA** to name specific controls.

Because the HTML files for both the Map Story page and the QR page are missing from the provided context, I cannot identify which specific controls lack press feedback.

**Action Required:**
1.  Provide `00-hq/site/map-story/index.html` and the QR page HTML.
2.  Run this script in DevTools on the live pages to find elements that **do not** match the tap.css selectors:
    ```javascript
    document.querySelectorAll('*[onclick]:not([role]):not([data-tap]):not(button):not(a[href]):not(input):not(summary):not(label)')
    ```
3.  Any node returned by that script is a tap target with **no press state** unless custom CSS handles `:active`.

### 5. Recommendation

**DON'T** claim that specific controls are missing feedback until the HTML is reviewed.

**DO** treat all Map Story and QR page control feedback as **UNVERIFIED** until the source files are provided and checked against the `tap.css` selector list.

**Sources:**
*   `00-hq/design/tap.css` (provided; verified selector list)
*   `00-hq/site/map-story/index.html` (**NOT PROVIDED**; UNVERIFIED)
*   `08-microapps/qr/styles.css` (**NOT PROVIDED**; UNVERIFIED)
*   `08-microapps/qr/index.html` (**NOT PROVIDED**; UNVERIFIED)
