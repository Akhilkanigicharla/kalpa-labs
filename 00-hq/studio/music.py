"""A free-licence music bed from Openverse (no key) for the promo reel.

CC0 / public domain first; if none, CC BY (free for commercial use with credit: the credit line goes in the post caption).
Never NC or ND licences. Tracks of 30 s or more (checked with ffprobe after download). If nothing fits, the reel is made
without music and the gate scores it down, so a reel without a bed is held back rather than given a made-up sound.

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


LICENCES = (("cc0,pdm", "CC0 / public domain"), ("by", "CC BY 4.0, credit in the caption"))


def pick(results: list[dict], min_ms=30000) -> list[dict]:
    ok = []
    for r in results:
        lic = (r.get("license") or "").lower()
        if lic in ("cc0", "pdm", "by") and r.get("url") and ((r.get("duration") or min_ms) >= min_ms):
            ok.append(r)
    return ok


def seconds(path: str) -> float:
    import subprocess
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 0.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--query", default="acoustic calm")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    for lic, note in LICENCES:
        for q in (a.query, "instrumental acoustic", "piano instrumental", "instrumental", "lofi instrumental", "ambient"):
            try:
                data = json.loads(fetch(API + "?" + urllib.parse.urlencode({"q": q, "license": lic, "category": "music",
                                                                            "page_size": 20})))
            except Exception as e:  # noqa: BLE001
                print(f"{lic} {q!r}: {str(e)[:100]}")
                continue
            # a song with singing fights the voice-over: instrumental tracks first, then the rest
            cands = sorted(pick(data.get("results", [])), key=lambda r: "instrumental" not in json.dumps(
                [r.get("title", ""), r.get("tags", [])]).lower())
            print(f"{lic} {q!r}: {data.get('result_count')} results, {len(cands)} usable")
            for r in cands[:3]:
                try:
                    open(a.out, "wb").write(fetch(r["url"]))
                except Exception:  # noqa: BLE001
                    continue
                if seconds(a.out) < 30:
                    continue
                credit = {"title": r.get("title", ""), "creator": r.get("creator", ""), "licence": note, "licence_code": lic,
                          "caption_credit": f"Music: {r.get('title', '')} by {r.get('creator', '')} ({r.get('license_url') or note})",
                          "source": r.get("foreign_landing_url") or r["url"], "query": q}
                json.dump(credit, open(a.out.rsplit(".", 1)[0] + ".json", "w"), indent=1)
                print(json.dumps(credit))
                return 0
    print("no free-licence music found")
    return 1


if __name__ == "__main__":
    sys.exit(main())
