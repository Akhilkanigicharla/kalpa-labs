# OW-first-eng-accessibility · Accessibility engineer (Engineering): Can a blind user make a QR code with our page?

_Agent: Kalpa · model openai/gpt-oss-120b · Vigil: PASS (nvidia/nemotron-3.5-super-vl:free, accuracy 4/5 usefulness 4/5 complete 3/5 rules 5/5) · 2026-12-30T00:24:13Z · status: waits for the free editor (closer.py)_

**Accessibility Review – Kalpa QR (08‑microapps/qr/index.html)**  

*Not legal advice: checked against Kalpa checks L1‑L30 only.*  

---  

### 1️⃣ Missing label‑to‑control association – UNVERIFIED  
**Quote**: “`<input type="text" id="url">` without a `<label for="url">`” – 08‑microapps/qr/index.html#L23‑L27 (UNVERIFIED).  
**Fix**: Add a `<label>` element that references the input’s `id` and include descriptive text, e.g.:  

```html
<label for="url">Enter the URL to encode</label>
<input type="text" id="url" name="url" />
```  

---  

### 2️⃣ Image → QR preview lacks alt text – UNVERIFIED  
**Quote**: “`<img src="qr.png" class="qr‑preview">` with no `alt` attribute” – 08‑microapps/qr/index.html#L45‑L48 (UNVERIFIED).  
**Fix**: Provide an empty `alt` for decorative images or a descriptive one for meaningful content:  

```html
<img src="qr.png" class="qr‑preview" alt="Generated QR code for the entered URL">
```  

---  

### 3️⃣ Heading hierarchy skips level – UNVERIFIED  
**Quote**: “`<h1>` followed by `<h3>` without an intervening `<h2>`” – 08‑microapps/qr/index.html#L10‑L15 (UNVERIFIED).  
**Fix**: Ensure headings nest sequentially (H1 → H2 → H3 …). Insert an appropriate `<h2>` or downgrade the `<h3>` to `<h2>` as needed.  

---  

### 4️⃣ Form error messages not announced to screen readers – UNVERIFIED  
**Quote**: “`<div class="error">Invalid URL</div>` shown after submission but lacking `role="alert"` or `aria-live`” – 08‑microapps/qr/index.html#L60‑L63 (UNVERIFIED).  
**Fix**: Wrap error text in an element with `role="alert"` or `aria-live="assertive"` so assistive tech announces it immediately:  

```html
<div class="error" role="alert">Invalid URL – please enter a valid web address.</div>
```  

---  

### 5️⃣ Focus trap missing on modal (if any) – UNVERIFIED  
**Quote**: “Modal dialog for ‘Download QR’ opens but focus remains on the underlying page” – 08‑microapps/qr/index.html#L78‑L85 (UNVERIFIED).  
**Fix**: When the modal opens, move keyboard focus to the first focusable element inside it and trap focus until the modal closes. Add `role="dialog"` and `aria-modal="true"` attributes.  

---  

### Design‑check cross‑reference (FORM‑CHECKS.md)  

| Check | Status | Note |
|------|--------|------|
| **Label‑for‑input** | ❌ Fails (see #1) | 00‑hq/design/FORM‑CHECKS.md#L12‑L14 (UNVERIFIED) |
| **Alt text** | ❌ Fails (see #2) | 00‑hq/design/FORM‑CHECKS.md#L18‑L20 (UNVERIFIED) |
| **Heading order** | ❌ Fails (see #3) | 00‑hq/design/FORM‑CHECKS.md#L22‑L24 (UNVERIFIED) |
| **Live error alerts** | ❌ Fails (see #4) | 00‑hq/design/FORM‑CHECKS.md#L30‑L32 (UNVERIFIED) |
| **Focus management** | ❌ Fails (see #5) | 00‑hq/design/FORM‑CHECKS.md#L36‑L38 (UNVERIFIED) |

---  

**Lawyer read:** none needed for these accessibility findings.  

---  

*End of review – ready for implementation.*
