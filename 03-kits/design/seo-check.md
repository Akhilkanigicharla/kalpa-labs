# SEO check: exam kit pages (/kits/ under kalpalabs.dpdns.org) (11 Dec 2026)

Automated: covered by `python3 00-hq/site/tests/test_seo.py` on `00-hq/site` (**PASS** 11 Dec) and `03-kits/shop/test_shop.py`
(A126 contrast + CSP tests). `/kits/app/` (the tracker) is `noindex` on purpose: it is an app screen.

| # | Manual check | Status |
|---|---|---|
| 14 | Core Web Vitals | Static pages, no third-party scripts; Lighthouse SEO 100 / a11y 100 (A126, 8 Dec). PageSpeed live number after next deploy. |
| 17 | Clean URL slugs | `/kits/tgpsc-group2/`, `/kits/tgpsc-group3/`, `/kits/ssc-cgl/`, `/kits/gate-2027-cs/`. |
| 19 | Search Console | Same property as the site: C66 (Akhil, laptop). |
| — | Target words | Demand counted by applicants, not search volume: TGPSC Group 2 (5,51,943 applicants), APPSC Group 2 (4,83,525), AP DSC (5,77,675 applications), TG TET (exam 3–15 Jan 2027). Words: "TGPSC Group 2 syllabus", "TG TET 2027 syllabus", "APPSC Group 2 preparation", Telugu forms. Missing pages for TG TET and APPSC Group 2: queued for Sutra (`00-hq/marketing/CONTENT-PLAN.md` b3 rows 1, 3). |
