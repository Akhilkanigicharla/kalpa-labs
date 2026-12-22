"""A CC0 music bed from Openverse (no key, no credit legally needed; we still record one) for the promo reel.

Only CC0 tracks of 30 s or more. If none comes back, the reel is made without music and the gate scores it down, so a
reel without a bed is held back rather than given a made-up sound.

    python3 00-hq/studio/music.py --query "acoustic calm" --out out/music.mp3     -> out/music.mp3 + out/music.json
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1/audio/"


def fetch(url: str, timeout=60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "KalpaLabs-studio/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def pick(results: list[dict], min_ms=30000) -> dict | None:
    for r in results:
        if (r.get("license") or "").lower() == "cc0" and r.get("url") and (r.get("duration") or 0) >= min_ms \
                and (r.get("filetype") or "mp3") in ("mp3", "ogg", "wav", "flac"):
            return r
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--query", default="acoustic calm")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    for q in (a.query, "calm piano", "ambient"):
        data = json.loads(fetch(API + "?" + urllib.parse.urlencode({"q": q, "license": "cc0", "category": "music",
                                                                    "page_size": 20})))
        r = pick(data.get("results", []))
        if r:
            open(a.out, "wb").write(fetch(r["url"]))
            credit = {"title": r.get("title", ""), "creator": r.get("creator", ""), "licence": "CC0 1.0",
                      "source": r.get("foreign_landing_url") or r["url"], "query": q}
            json.dump(credit, open(a.out.rsplit(".", 1)[0] + ".json", "w"), indent=1)
            print(json.dumps(credit))
            return 0
    print("no CC0 music found")
    return 1


if __name__ == "__main__":
    sys.exit(main())
