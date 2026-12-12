# SEO check: Kalpa QR (not live; placeholder address kalpa-qr.netlify.app) (11 Dec 2026)

Automated: `python3 00-hq/site/tests/test_seo.py 08-microapps/qr https://kalpa-qr.netlify.app` **PASS** on 11 Dec.

| # | Manual check | Status |
|---|---|---|
| 14 | Core Web Vitals | One static page, self-hosted fonts, CSP blocks all outside requests. PageSpeed after Akhil's go. |
| 17 | Clean URL slugs | `/`, `/privacy`. Long-tail pages to add: `/do-qr-codes-expire`, `/upi-qr-code`, `/static-qr-code`, `/qr-code-not-working`. |
| 19 | Search Console | After go and a real address. |
| — | Target words | Best measured demand of any world (Google Trends via Firecrawl, 10 Dec, relative): "qr code generator free", "static qr code generator" (India rising +60%), "upi qr code generator", "do qr codes expire" (`00-hq/marketing/gtm/b2-mobile-b8-microapps.md`). |
| — | Measurement gap | No analytics by design (CSP). Count named users who confirm a printed code, or add a privacy-safe counter only with Akhil's yes. |
