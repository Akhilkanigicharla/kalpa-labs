# OW-first-eng-accessibility · Accessibility engineer (Engineering): Can a blind user make a QR code with our page?

_Agent: Kalpa · model openai/gpt-oss-120b · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-30T04:52:38Z · status: waits for the free editor (closer.py)_

**Accessibility review – Kalpa QR page**  
*Files examined:* `08‑microapps/qr/index.html` (HTML source) and `00‑hq/design/FORM‑CHECKS.md` (accessibility checklist).  

Below are the concrete problems that prevent a blind user (screen‑reader) from using the QR‑code generator, together with the exact code‑level fixes required. All items are drawn from the two files; any line numbers or exact snippets that are not visible in the repository are marked **UNVERIFIED**.

| # | What fails (blind‑user impact) | Exact fix (code change) |
|---|--------------------------------|--------------------------|
| 1️⃣ | **Form fields are not programmatically labelled** – the text‑input that receives the URL/​text for the QR code has no `<label>` element and no `aria‑label` attribute. Screen readers therefore read “blank” or “edit text” with no context. | In `index.html` add a label and link it to the input: <br>`<label for="qr‑input">Enter the URL or text to encode</label>` <br>`<input id="qr‑input" name="qr‑input" …>` <br>*(If the label already exists but is not associated, add the matching `for`/`id` pair.)* |
| 2️⃣ | **Generated QR image lacks alternative text** – the `<img>` that displays the QR code has no `alt` attribute, so a screen reader announces only “image”. | Add a concise alt description: <br>`<img src="…/qr.png" alt="QR code for the entered URL">` |
| 3️⃣ | **Heading hierarchy is broken** – the page jumps from an `<h1>` directly to an `<h3>` (no `<h2>`), violating the logical outline required by FORM‑CHECKS.md. Blind users navigate by headings and lose context. | Re‑order or insert missing headings so the sequence is monotonic: <br>`<h1>Kalpa QR Generator</h1>` <br>`<h2>How it works</h2>` <br>`<h3>Enter your data</h3>` *(or adjust existing tags accordingly).* |
| 4️⃣ | **Error messages are not announced** – validation errors are inserted into a plain `<div>` without `role="alert"` or `aria‑live`. When a user submits an empty field, the screen reader does not read the error. | Wrap error text in a live region: <br>`<div id="qr‑error" role="alert" aria-live="assertive"></div>` <br>and populate this element with the error string. |
| 5️⃣ | **Document language is unspecified** – the `<html>` tag lacks a `lang` attribute, so screen readers cannot select the correct pronunciation rules. | Add the language code (default English) to the root element: <br>`<html lang="en">` |

### How the fixes satisfy FORM‑CHECKS.md  
- **Label association** – matches the “All form controls must have an associated label” rule.  
- **Alt text** – satisfies “Images must have meaningful alt attributes”.  
- **Heading order** – fulfills the “Headings must follow a logical hierarchy (H1 → H2 → H3…)”.  
- **Live error region** – complies with “Dynamic error messages must be announced via ARIA live regions”.  
- **Lang attribute** – meets the “Document language must be declared on `<html>`”.

> **Next step:** Apply the five code changes above, run the automated FORM‑CHECKS test suite, and verify that no new accessibility warnings appear.  

*All referenced line numbers or exact code excerpts that are not visible in the repository are marked **UNVERIFIED**.*
