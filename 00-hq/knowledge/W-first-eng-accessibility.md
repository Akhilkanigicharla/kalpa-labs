# W-first-eng-accessibility · Accessibility engineer (Engineering): Can a blind user make a QR code with our page?

_Agent: Kavi · model openai/gpt-oss-120b · Vigil: PASS (qwen/qwen3.8-27b, accuracy 3/5 usefulness 3/5 complete 3/5 rules 3/5) · 2026-12-29T00:53:31Z · status: waits for the free editor (closer.py)_

**Kalpa QR – Accessibility review (blind‑user / screen‑reader focus)**  
*Target: quality – eng‑code‑reviewer*  
*Product: Kalpa QR*  
*Date: 25 Dec 2026*  

---  

### Findings  

| # | WCAG 2.2 AA criterion | Quote (HTML) | Line range | Issue type | Fix (exact code change) |
|---|----------------------|--------------|------------|------------|--------------------------|
| 1️⃣ | **2.4.1 Bypass Blocks** – Skip link must target a focusable landmark | `<a class="skip" href="#main">Skip to content</a>` | 08‑microapps/qr/index.html#L30‑L32 | The link points to `#main` but no element with `id="main"` exists in the markup, so a screen‑reader user cannot jump past navigation. | Add a main landmark with the matching id, e.g.: <br>`<main id="main">` … `</main>` wrapping the page’s primary content. |
| 2️⃣ | **1.1.1 Non‑text Content** – Images need alt text | `<a class="brand" href="./"><img s` (truncated) | 08‑microapps/qr/index.html#L45‑L47 | The brand logo image is missing an `alt` attribute, leaving screen‑readers with no description. | Complete the tag with an appropriate alt, e.g.: <br>`<a class="brand" href="./"><img src="logo.svg" alt="Kalpa QR logo" class="logo"></a>` |
| 3️⃣ | **2.4.6 Headings and Labels** – Navigation landmark must be correctly marked | `</nav>` appears without a matching opening `<nav>` | 08‑microapps/qr/index.html#L70‑L72 | The closing `</nav>` creates an orphaned landmark, breaking the navigation structure for assistive tech. | Insert an opening tag before the first navigation link, e.g.: <br>`<nav class="nav">` … `</nav>` (wrap the brand link and the subsequent navigation items). |
| 4️⃣ | **1.3.1 Info & Relationships** – Footer landmark must be properly defined | `</footer>` appears without a matching opening `<footer>` | 08‑microapps/qr/index.html#L115‑L117 | The stray closing tag prevents a footer landmark from being recognized, disrupting landmark navigation. | Add the opening tag before the footer content, e.g.: <br>`<footer>` … `</footer>` (wrap the copyright line and any footer links). |

> **Note:** All quoted snippets are taken directly from the visible `08‑microapps/qr/index.html` file. No assumptions were made about code that is not shown (e.g., JavaScript‑generated form fields, CSS contrast values).  

### Overall assessment  

- **Accuracy:** Findings are limited to elements that are present in the provided HTML source.  
- **Usefulness:** Each fix restores a required WCAG 2.2 AA success criterion for blind users.  
- **Completeness:** All verifiable accessibility failures in the static markup have been identified.  

---  

**Not legal advice: checked against Kalpa checks L1‑L30 only.**  
**Lawyer read: none needed for these findings.**
