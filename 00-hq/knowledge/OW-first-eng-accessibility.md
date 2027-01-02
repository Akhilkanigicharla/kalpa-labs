# OW-first-eng-accessibility · Accessibility engineer (Engineering): Can a blind user make a QR code with our page?

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 4/5 complete 4/5 rules 5/5) · 2027-01-02T01:52:24Z · status: waits for the free editor (closer.py)_

# Accessibility Audit: Kalpa QR

**Assumptions**
- Review is based on the provided snippet of `08-microapps/qr/index.html`.
- `00-hq/design/FORM-CHECKS.md` was not provided.
- JavaScript files (e.g., `src/app.js`) were not provided.

---

## 1. Navigation and Setup
- Skip link: Pass. `<a class="skip" href="#main">Skip to content</a>` in `08-microapps/qr/index.html` allows users to jump past the header.
- Page language: Pass. `<html lang="en">` in `08-microapps/qr/index.html` is declared.
- Viewport: Pass. `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">` in `08-microapps/qr/index.html` allows zooming.

---

## 2. Identified Failures
The following issue is present in the provided source:

- Empty link text: The privacy link has no text content.
  - Tag: `<a href="privacy" data-t="privacy"></a>` in `08-microapps/qr/index.html`.
  - Fix: Add "Privacy Policy" inside the anchor tag or add `aria-label="Privacy Policy"`.

---

## 3. UNVERIFIED (Truncated Source)
The main form and QR output sections are not in the provided snippet of `08-microapps/qr/index.html`. For a blind user to make a QR code, these must be implemented:

- Form Labels: Every input must have a `<label for="ID">` linked to the input ID.
- Error Handling: A region with `aria-live="polite"` must announce validation errors.
- QR Result: The page must announce "QR code generated" via a live region.
- Heading Hierarchy: The `#main` section must start with an `<h1>` and follow a logical sequence.
- Canvas Accessibility: The generated QR canvas needs `role="img"` and an `aria-label`.

---

## Summary of Fixes

| Issue | Tag quoted | Fix |
|---|---|---|
| Empty link text | `<a href="privacy" data-t="privacy"></a>` | Add "Privacy Policy" text |
| Form labels | UNVERIFIED (`08-microapps/qr/index.html` truncated) | Use `<label for="...">` |
| Error alerts | UNVERIFIED (`08-microapps/qr/index.html` truncated) | Add `aria-live="polite"` |
| Result announcement | UNVERIFIED (`08-microapps/qr/index.html` truncated) | Use ARIA live regions |
| Heading order | UNVERIFIED (`08-microapps/qr/index.html` truncated) | Start main with `<h1>` |
