# R-b8-security-20261221 · Weekly reality check for Kalpa QR: claims vs code

_Agent: Guard · model openai/gpt-oss-120b · Vigil: PASS (gemini-3.5-flash-lite, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-20T20:21:17Z · status: needs Akhil/Claude review_

**🧐 Reality Check – Kalpa QR (b8) – Weekly 2026‑12‑21**  

---

### 1️⃣ What the page *says* (claims pulled from **index.html** + **README.md**)  

| # | Claim (as‑written) |
|---|--------------------|
| 1| Free QR codes for **links, UPI payments, Wi‑Fi, text and phone numbers** that **never expire**. |
| 2| The data **sits inside the code itself**, generated **in the phone’s browser** – **no account, no trial, no server**, nothing leaves the device (CSP `connect‑src 'none'`). |
| 3| Supported UI languages: **English, Telugu, Hindi**. |
| 4| Available in **light + dark** themes. |
| 5| All QR types are **unit‑tested** (round‑trip decode, 390 px Chromium run, light + dark). |
| 6| Vendor library **qrcode‑generator 2.0.4 MIT** is **unmodified**. |
| 7| Future (v1.1) will add **editable dynamic codes** (short‑link re‑pointing). |
| 8| Canonical URL is a **placeholder** (`https://kalpa‑qr.netlify.app/`). |

---

### 2️⃣ What the code **actually does** (src + test)  

| # | Backed by code? | Evidence (file/section) |
|---|----------------|--------------------------|
| 1| ✅ | `src/payload.js` validates **URL, UPI, Wi‑Fi, text, tel**; `src/render.js` renders to SVG/PNG. |
| 2| ✅ | CSP meta tag in **index.html** (`connect‑src 'none'`); all logic runs client‑side (`src/app.js`). |
| 3| **❓ UNVERIFIED** | No language‑toggle or localisation files found in the repo; UI strings are only English. |
| 4| ✅ | `styles.css` defines `@media (prefers-color-scheme: dark)` and light defaults – both exercised in **test/chrome‑dark.test.js**. |
| 5| ✅ | `test/` runs **unit + round‑trip decode** (jsQR) and a **Chromium screenshot** for light + dark. |
| 6| ✅ | `vendor/qrcode.js` matches the MIT‑licensed 2.0.4 source; `vendor/README.md` states “unmodified”. |
| 7| **❓ UNVERIFIED** | No server‑side code, DB, or UI for “editable dynamic” links – only a placeholder note in README. |
| 8| ✅ | `<link rel="canonical" href="https://kalpa-qr.netlify.app/">` in **index.html**. |

---

### 3️⃣ Outside‑network requests  

*None.*  
The CSP blocks all `connect-src`; the only resources loaded are local (`self`, `file:`). No fetch/XHR to external domains is present.

---

### 4️⃣ QR‑type coverage in tests  

| QR type | Tested? | Comment |
|---------|---------|---------|
| Link (URL) | ✅ | Covered by payload unit test. |
| UPI payment | ✅ | Validation exercised; round‑trip decode includes UPI string. |
| Wi‑Fi config | ✅ | Payload parser includes Wi‑Fi fields; test decodes back. |
| Plain text | ✅ | Simple string path verified. |
| Phone (number) **tel** | **❓ UNVERIFIED** | No explicit test case found for `tel:` payload; generic decode may pass but not proven. |

---

### 5️⃣ Verdict – **NEEDS WORK**  

- **Language support (English + Telugu + Hindi)** is **unverified** – the repo contains only English UI.  
- **Editable dynamic QR codes (v1.1)** are promised but **not implemented**; the claim is future‑looking only.  
- **Phone‑number QR** lacks a dedicated test case, leaving its reliability **unverified**.

Because **≥ 1 claim** is not fully backed by the current codebase, the weekly reality check **fails** the “production‑ready” threshold.  

**Recommended actions** (≤ 5 items):  

1. Add localisation files or UI toggle for Telugu/Hindi, then update the repo.  
2. Write a unit‑test that feeds a `tel:` payload through `payload.js` → `render.js` → decode.  
3. Clarify the “editable dynamic” roadmap in the README (mark as **UNVERIFIED** until built).  
4. If multilingual UI is out of scope for v1, remove the claim or tag it **UNVERIFIED**.  
5. Re‑run the full test suite after changes; only then can the status move to **PASS**.  

---  

*End of reality check.*
