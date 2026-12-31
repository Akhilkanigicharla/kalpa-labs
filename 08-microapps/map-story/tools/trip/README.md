# Trip video maker: map data

The maker at `/map-story/trip/` runs in the buyer's browser. It needs three sets of static files, built here from open data. No key, no server.

| Files | Built by | From | Licence |
|---|---|---|---|
| `sat/z/x/y.webp`, 512 px, zoom 0 to 10 | `s2_coarse.py` or `s2_fetch.py`, then `sat_build.py`, then `pyramid.py` | ESA WorldCover Sentinel-2 composite 2021 (bucket `esa-worldcover-s2`), sea depth from `elevation-tiles-prod` (ETOPO1) | CC BY 4.0 (tag inside each source file); ETOPO1 is public domain |
| `roads/l, m, r` | `roads_extract.py`, then `roads_build.py` | Overture Maps, release 2026-12-16.0 | ODbL: our tiles are a derived database and must be offered under ODbL |
| `places/*.json` | `places_build.py` | Overture Maps divisions | ODbL |

Credits the video and the page must show: "ESA WorldCover 2021, contains modified Copernicus Sentinel data" and "(c) OpenStreetMap contributors".
EOX Sentinel-2 cloudless is NOT used: selling with it needs a paid licence.

## Try it on this machine
1. `pip install -r requirements.txt`
2. Build a small area (see the first line of each script), then `cd web && npm ci && npm run build && node tools/trip-serve.mjs <data folder>`.

## Built so far (25 Dec 2026)
South India: satellite to zoom 10, roads, rail (6.8 MB). Places: India, Sri Lanka, Nepal, Bhutan, Bangladesh (8 MB). Whole world: satellite to zoom 6.

## The whole world
`.github/workflows/trip-map-data.yml` builds everything on GitHub's machines when `BUILD.txt` changes: `places_fetch.py` + `places_build.py`, `roads_world.py` (1,502 boxes of 4 degrees, closed or unfinished lines left out) and `sat_world.py` (4,279 zoom 7 squares, zoom 7 to 10). Land comes from `land_cells.txt`. The files come out as downloads of that run, about 14 GB, kept 30 days.

## Still to do before it can be sold worldwide
1. Choose where those files live (own Oracle server, Hugging Face or Cloudflare R2), then set `trip-data` and `trip-sat` in the page's meta tags and allow that address in the page's security rules.
