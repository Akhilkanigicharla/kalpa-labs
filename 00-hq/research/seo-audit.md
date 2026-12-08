# SEO audit: kalpalabs.dpdns.org (A126, 8 Dec 2026)

Method: checklists from the vendored MIT `AgriciDaniel/claude-seo` skills (`00-hq/vendor/claude-seo`, commit 6be93f4: `seo-audit`, `seo-technical`, `seo-geo`, `seo-local`) run by hand (its Python scripts are not vendored), plus Lighthouse 12.8.2 (mobile, 390 px) on the 8 public pages, light and dark, and our own `00-hq/site/tests/test_seo.py` (20 checks). Live site read-only; no deploy in this run.

## Scores

| Page | Before (SEO / a11y) | After, local build (SEO / a11y, light + dark) |
|---|---|---|
| `/` | 100 / 97 | 100 / 100 |
| `/privacy` | 100 / 100 | 100 / 100 |
| `/kits/` | 92 / 92 (live 92 / 91) | 100 / 100 |
| 5 kit pages | 92 / 93–94 | 100 / 100 |
| `/404` | 63 (noindex on purpose, correct) | unchanged |

`test_seo.py . https://kalpalabs.dpdns.org`: PASS before and after.

## Findings and the top 5 fixes (all merged in this commit)

1. **Kit pages: Lighthouse could not read robots.txt** (SEO 92). The kit pages' strict CSP was `default-src 'none'`, which also blocks same-origin `fetch`, so Lighthouse (and any in-page check) failed `robots-txt`. Real crawlers were not affected, but the score was below the 95 bar. Fix: `connect-src 'self'` in `03-kits/shop/build_shop.py` (no script runs on those pages, so nothing new is allowed in practice).
2. **Kit hero "One payment, no expiry" badge: contrast 3.87** (needs 4.5). `.hero p` overrode the badge colour. Fix: `.hero .once{color:var(--accent-fg)}`.
3. **Kit hero Telugu line: contrast 1.94** (almost unreadable on the dark green hero). Fix: `.hero .te{color:var(--hero-mute)}`.
4. **Home product status pills: contrast 4.2** (green text on its 14% tint). Fix: text = 75% product colour + 25% ink (`color-mix`), works in both themes.
5. **AI-search access**: `llms.txt` named only the home page; the 6 kit pages were missing. Added. `sitemap.xml` `lastmod` updated to 8 Dec for the changed pages.

Already fine (no change): robots allows all crawlers (AI ones included), canonical + OG + Twitter tags, JSON-LD (Organization, WebSite, ItemList, Product/Offer, BreadcrumbList, WebPage), 404 is `noindex`, HTTPS + security headers.

Not ours / left alone: live console shows a CSP block on Netlify's injected `/.netlify/scripts/hud` and an inline `about:srcdoc` script (both injected by Netlify, not in our files). Performance was not re-measured here; `lighthouse.yml` CI already asserts LCP ≤ 2.5 s and TBT ≤ 200 ms.

Tests: `03-kits/shop/test_shop.py` gained 2 tests (hero contrast ≥ 4.5 light + dark on every kit page; `connect-src 'self'` on every page); both failed before the fix and pass after.

The fixes go live with the next HQ site deploy (CLAUDE.md rule 9 / standing go rules apply).

## Salon local-SEO add-on

Checklist for the n8n agents: `01-botbhai/docs/local-seo-checklist.md`.
