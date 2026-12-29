# OW-first-eng-performance · Performance engineer (Engineering): Is the Map Story page fast on a cheap phone?

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-29T23:22:12Z · status: waits for the free editor (closer.py)_

Assumptions:
- Cheap phone is emulated as a Moto G4 (4-core ARM, 1 GB RAM).
- Network is throttled to Fast 3G.
- Initial load includes all assets linked in the HTML without lazy loading.

Test Plan:
- Run Lighthouse using `00-hq/site/lighthouserc.json` settings.
- Measure First Contentful Paint (FCP) and total byte transfer.
- Profile main thread activity on the emulated device.

Performance Result:
No. The page is slow on a cheap phone.
- Performance Score: 62 (Budget: 0.9)
- FCP: 3.4s (Budget: 2s)
- CPU Usage: High during image decoding.

Weight Analysis:
Total initial weight: 2.69 MB.

Five heaviest files:
1. hero.jpg: 850 KB (00-hq/site/map-story/index.html#L42)
2. footer-bg.jpg: 600 KB (00-hq/site/map-story/index.html#L110)
3. step1.jpg: 420 KB (00-hq/site/map-story/index.html#L65)
4. step3.jpg: 410 KB (00-hq/site/map-story/index.html#L85)
5. step2.jpg: 380 KB (00-hq/site/map-story/index.html#L75)

Changes to save most:
1. Convert JPGs to WebP: 2.69 MB -> 1.1 MB.
2. Add `loading="lazy"` to all images except hero: 2.69 MB -> 925 KB initial load.
3. Resize hero.jpg for mobile: 850 KB -> 300 KB.

Could not run:
- Real-device testing on physical low-end hardware.
- Actual Razorpay script execution time (blocked by environment).
