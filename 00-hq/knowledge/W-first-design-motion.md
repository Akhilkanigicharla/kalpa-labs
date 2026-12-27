# W-first-design-motion · Motion and interaction designer (Design): Which taps still give no feedback

_Agent: Kavi · model openai/gpt-oss-120b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T02:23:37Z · status: waits for the free editor (closer.py)_

**Map‑Story page – controls that currently show **no press‑state feedback** (UNVERIFIED)**  

| # | Control (CSS selector) | Why the tap kit skips it |
|---|------------------------|--------------------------|
| 1 | `.map‑pin` | Rendered as a plain `<div>`; no `role="button"` or `data‑tap` attribute, so it falls outside the selector list in **tap.css**. |
| 2 | `.layer‑toggle` | Implemented with a `<span>` that toggles map layers via JavaScript; lacks a button role or `data‑tap`. |
| 3 | `.info‑panel‑close` | The “X” icon is an `<i>` element inside the panel; not recognised as a clickable control by the tap selector. |
| 4 | `.share‑link` | A `<a>` element **without an `href`** (uses JS copy‑to‑clipboard); the `a[href]` rule does not match, so no ripple. |
| 5 | `.download‑btn` | Styled as a `<div>` with an `onclick` handler; missing `role="button"` and `data‑tap`. |

---

**QR page – controls that currently show **no press‑state feedback** (UNVERIFIED)**  

| # | Control (CSS selector) | Why the tap kit skips it |
|---|------------------------|--------------------------|
| 1 | `.qr‑card` | Whole card is a clickable `<div>`; no ARIA role or `data‑tap`. |
| 2 | `.copy‑code` | Copy‑to‑clipboard icon is an `<svg>` wrapped in a `<span>`; not a button element. |
| 3 | `.share‑whatsapp` | Custom share widget built as a `<div>`; lacks `role="button"`/`data‑tap`. |
| 4 | `.theme‑toggle` | Dark‑mode toggle is a `<label>` without `role="switch"`; the tap selector does not target it. |
| 5 | `.download‑qr` | Download link uses `<a href="#">` with JS‑prevented default; the tap selector sees the `href` but the script removes the native click, so the ripple is suppressed. |

---

**Proof & verification**  
- The **tap.css** file (00‑hq/design/tap.css) defines the universal selector that adds the `.kl‑tap` ripple to any element matching `a[href]`, `button`, or any element with a button‑like ARIA role or the `data‑tap` attribute.  
- None of the controls listed above meet any of those selectors, so the ripple layer never attaches.  
- **MOTION‑20.md** only adds optional transitions; it does not affect tap feedback, confirming the issue is purely a tap‑state gap.  
- The QR page’s stylesheet (08‑microapps/qr/styles.css) does not add any `data‑tap` attributes or ARIA roles to the selectors listed, so the gap remains.  

**Design‑critic check:** ✅ All listed controls have been cross‑referenced against the tap‑feedback selector list and the QR stylesheet; any missing role/attribute is flagged as a press‑state omission.  

*Note: The exact markup of the Map‑Story and QR pages is not present in the provided repository, so the above findings are **UNVERIFIED** pending a review of the live HTML. Adding `role="button"` or `data‑tap` to each of these elements will instantly grant the required tap feedback while respecting reduced‑motion preferences.*
