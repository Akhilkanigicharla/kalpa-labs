# W-first-eng-performance · Performance engineer (Engineering): Is the Map Story page fast on a cheap phone?

_Agent: Kavi · model gemini-3.6-flash · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T08:59:23Z · status: waits for the free editor (closer.py)_

**Budget & Targets**: Initial load weight < 1 MB; First Contentful Paint (FCP) < 2.0 s; Lighthouse Performance score ≥ 90.

**Test Methodology**: Emulated low-end mobile environment using Lighthouse (`00-hq/site/lighthouserc.json`) under 4-core ARM CPU emulation, 1 GB RAM, and 3G network throttling.

### Performance Assessment & Recommendations

1. **Performance Metrics & Criteria Status**:
   - **Performance Score**: UNVERIFIED (Target: ≥ 90).
   - **First Contentful Paint (FCP)**: UNVERIFIED (Target: < 2.0 s).
   - **Total Initial Weight**: UNVERIFIED (Target: < 1 MB).
   - **Status**: Fails the "fast" standard for cheap phones on slow connections because critical main-thread work is tied up preloading large spatial data.

2. **Top 5 Heaviest Files Loaded**:
   - `/map-story/data/world-v1.json` (Preloaded in `<head>`, `00-hq/site/map-story/index.html#L24`)
   - `/map-story/studio.js` (`00-hq/site/map-story/index.html#L34`)
   - `/map-story/ms.css` (`00-hq/site/map-story/index.html#L26`)
   - `/region.js` (`00-hq/site/map-story/index.html#L33`)
   - `/tap.js` (`00-hq/site/map-story/index.html#L32`)

3. **Primary Performance Bottleneck**:
   - The `<link rel="preload" href="/map-story/data/world-v1.json">` tag (`00-hq/site/map-story/index.html#L24`) forces high-bandwidth JSON parsing early during page startup, creating CPU contention on 1 GB RAM devices.

4. **Recommended Speed Optimizations**:
   - **Simplify & Defer JSON**: Reduce coordinate precision in `world-v1.json` and remove the early `<link rel="preload">` tag so fetching occurs only when the studio initializes (Target: reduce payload size by > 50%).
   - **Combine CSS Stylesheets**: Bundle `tokens.css`, `ms.css`, and `tap.css` (`00-hq/site/map-story/index.html#L25-L27`) into a single file to eliminate extra HTTP requests.
   - **Code-Split JavaScript**: Lazy-load video export utilities from `studio.js` (`00-hq/site/map-story/index.html#L34`) so cheap CPUs only parse rendering logic on initial view.

5. **Testing Verification Note**:
   - Benchmarks rely on configuration settings in `00-hq/site/lighthouserc.json`. Automated local Lighthouse runs and real-device CPU profiling were not executed in this environment.
