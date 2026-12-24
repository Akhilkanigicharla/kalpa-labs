"""Download the plan's stock clips (largest of 1080/720/360 that exists) and write credits.txt.

Usage: python3 fetch_clips.py plan.json clips_dir
Every clip here is from Mixkit under its Free License (commercial use incl. YouTube and social
marketing, no attribution needed; items may not be resold or redistributed as they are).
"""
import json
import sys
import urllib.request
from pathlib import Path


def main(plan_path: str, out_dir: str) -> None:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    credits = []
    for s in plan["shots"]:
        dest = out / s["file"]
        if not dest.exists():
            for res in ("1080", "720", "360"):
                url = s["url"].replace("-720.mp4", f"-{res}.mp4")
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "kalpa-shorts/1.0"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        dest.write_bytes(r.read())
                    print(f"{s['file']}: {res}p")
                    break
                except Exception as e:  # noqa: BLE001  try the next size
                    print(f"{s['file']}: {res}p not available ({e})")
        credits.append(f"{s['file']}  Mixkit Free License  {s['page']}")
    (out / "credits.txt").write_text("\n".join(sorted(set(credits))) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
