"""Social Team videos with HyperFrames (A118): data -> HTML composition in Kalpa tokens -> 9:16 MP4.

Two templates in social/video-templates/: `offer` (business, headline, up to 3 lines, price, WhatsApp) and
`explainer` (our own SVG stickman: problem -> solution -> result). The property tour already exists as
social/walkthrough.py (A96, photos -> Reel). Rendering uses HyperFrames (heygen-com/hyperframes, Apache-2.0, npm
`hyperframes`, pinned) with CSS animations only: no GSAP, no web fonts from the internet, no paid API. Each
project folder carries its own fonts, so the same data gives the same frames on every run.

    python3 -m social.hfvideo build  --template offer --data social/video-samples/offer-salon.json --out out/offer
    python3 -m social.hfvideo render --project out/offer --out out/offer.mp4      # needs Node 22 + FFmpeg
    python3 -m social.hfvideo check  --video out/offer.mp4                         # frames checked
"""
from __future__ import annotations

import argparse
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

from .design import FONTS, clean

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATES = HERE / "video-templates"
HF_VERSION = "0.8.169"  # pinned, docs/toolkit/cloud-sessions.md
W, H, SECONDS = 1080, 1920, 12
FONT_FILES = ("anton-latin-400-normal.woff", "baloo-2-latin-800-normal.woff", "noto-sans-telugu-telugu-700-normal.woff")
LANGS = {"en", "te", "tg", "hg"}  # our fonts cover Latin + Telugu; Hindi script needs a Devanagari font first
# Latin, Latin-1 punctuation, general punctuation, Telugu block
ALLOWED = re.compile(r"^[ -~ -ÿ‐-‧ఀ-౿]*$")
LIMITS = {  # field: (required, max chars)
    "offer": {"business": (True, 40), "headline": (True, 60), "cta": (True, 40), "whatsapp": (True, 16),
              "price": (False, 14)},
    "explainer": {"business": (True, 40), "problem": (True, 60), "problem_sub": (True, 70), "solution": (True, 60),
                  "solution_sub": (True, 70), "result": (True, 60), "cta": (True, 40), "whatsapp": (True, 16)},
}
MAX_LINES, MAX_LINE = 3, 48


class VideoDataError(ValueError):
    pass


def _text(data: dict, key: str, required: bool, limit: int) -> str:
    raw = data.get(key, "")
    if not isinstance(raw, str):
        raise VideoDataError(f"{key}: must be text")
    t = clean(raw)  # drops emoji (no emoji font), ₹ -> Rs (Anton/Baloo have no ₹)
    if required and not t:
        raise VideoDataError(f"{key}: missing")
    if len(t) > limit:
        raise VideoDataError(f"{key}: {len(t)} characters, max {limit}")
    if not ALLOWED.match(t):
        raise VideoDataError(f"{key}: has letters our video fonts can't draw (English and Telugu only)")
    return t


def _whatsapp(raw: str) -> str:
    digits = re.sub(r"[\s\-]", "", raw)
    m = re.fullmatch(r"(?:\+?91)?([6-9]\d{9})", digits)
    if not m:
        raise VideoDataError("whatsapp: needs a 10-digit Indian mobile number")
    n = m.group(1)
    return f"+91 {n[:5]} {n[5:]}"


def _size(text: str, big: int, small: int, short: int = 14, long: int = 50) -> int:
    """Font size that shrinks with length so long names still fit (worst case tested)."""
    n = len(text)
    if n <= short:
        return big
    if n >= long:
        return small
    return round(big - (big - small) * (n - short) / (long - short))


def validate(template: str, data: dict) -> dict:
    if template not in LIMITS:
        raise VideoDataError(f"template: one of {sorted(LIMITS)}")
    if not isinstance(data, dict):
        raise VideoDataError("data: must be a JSON object")
    lang = data.get("lang", "en")
    if lang not in LANGS:
        raise VideoDataError(f"lang: one of {sorted(LANGS)}")
    out = {"lang": "te" if lang == "te" else "en"}
    for key, (req, limit) in LIMITS[template].items():
        out[key] = _text(data, key, req, limit)
    out["whatsapp"] = _whatsapp(out["whatsapp"])
    if template == "offer":
        lines = data.get("lines", [])
        if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_LINES:
            raise VideoDataError(f"lines: 1 to {MAX_LINES} lines")
        out["lines"] = [_text({"line": x}, "line", True, MAX_LINE) for x in lines]
    return out


def fill(template: str, data: dict) -> str:
    v = validate(template, data)
    e = {k: html.escape(x) for k, x in v.items() if isinstance(x, str)}
    if template == "offer":
        e["lines_html"] = "\n    ".join(f'<div class="line l{i}">{html.escape(t)}</div>' for i, t in enumerate(v["lines"]))
        e["price_html"] = f'<div class="price">{e["price"]}</div>' if v["price"] else ""
        e["biz_size"] = str(_size(v["business"], 76, 52))
        e["head_size"] = str(_size(v["headline"], 150, 96))
        e["line_size"] = str(_size(max(v["lines"], key=len), 64, 48, 20, 48))
        e["cta_size"] = str(_size(v["cta"], 130, 90))
    else:
        e["cap_size"] = str(_size(max(v["problem"], v["solution"], v["result"], key=len), 120, 80))
        e["sub_size"] = str(_size(max(v["problem_sub"], v["solution_sub"], key=len), 56, 42, 30, 70))
    page = (TEMPLATES / f"{template}.html").read_text(encoding="utf-8")
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: e[m.group(1)], page)  # KeyError = template/field mismatch (bug)
    return page


def build(template: str, data: dict, out: pathlib.Path) -> pathlib.Path:
    page = fill(template, data)
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    for f in FONT_FILES:
        shutil.copyfile(FONTS / f, out / "fonts" / f)
    (out / "index.html").write_text(page, encoding="utf-8")
    return out / "index.html"


def render(project: pathlib.Path, video: pathlib.Path, timeout: int = 600) -> None:
    env = {**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1"}
    video.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["npx", "-y", f"hyperframes@{HF_VERSION}", "render", "-o", str(video.resolve())]
    r = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True, timeout=timeout)
    if r.returncode or not video.exists():
        raise RuntimeError("hyperframes render failed: " + (r.stderr or r.stdout)[-800:])


def probe(video: pathlib.Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(video)],
                       capture_output=True, text=True, timeout=60, check=True)
    j = json.loads(r.stdout)
    return {"width": j["streams"][0]["width"], "height": j["streams"][0]["height"],
            "duration": float(j["format"]["duration"])}


def frame(video: pathlib.Path, t: float):
    from PIL import Image  # noqa: PLC0415 (only for checks)
    import io  # noqa: PLC0415
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t}", "-i", str(video), "-frames:v", "1",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, timeout=60, check=True)
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


def check(video: pathlib.Path) -> list[str]:
    """Frame checks: 1080x1920, 12 s, every scene drawn (not blank), scenes differ, motion inside a scene."""
    from PIL import ImageChops, ImageStat  # noqa: PLC0415
    problems = []
    p = probe(video)
    if (p["width"], p["height"]) != (W, H):
        problems.append(f"size {p['width']}x{p['height']}, want {W}x{H}")
    if abs(p["duration"] - SECONDS) > 0.3:
        problems.append(f"duration {p['duration']:.2f} s, want {SECONDS}")
    shots = {t: frame(video, t) for t in (1.0, 3.0, 6.5, 10.5)}
    for t, img in shots.items():
        if max(ImageStat.Stat(img.convert("L")).stddev) < 8:
            problems.append(f"frame at {t}s looks blank")
    def diff(a, b):
        return sum(ImageStat.Stat(ImageChops.difference(shots[a], shots[b]).convert("L")).mean)
    for a, b in ((3.0, 6.5), (6.5, 10.5), (3.0, 10.5)):
        if diff(a, b) < 2:
            problems.append(f"scenes at {a}s and {b}s look the same")
    if diff(1.0, 3.0) < 0.2:
        problems.append("no motion inside scene 1")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--template", required=True); b.add_argument("--data", required=True)
    b.add_argument("--out", required=True)
    r = sub.add_parser("render"); r.add_argument("--project", required=True); r.add_argument("--out", required=True)
    c = sub.add_parser("check"); c.add_argument("--video", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "build":
            data = json.loads(pathlib.Path(a.data).read_text(encoding="utf-8"))
            print(build(a.template, data, pathlib.Path(a.out)))
        elif a.cmd == "render":
            render(pathlib.Path(a.project), pathlib.Path(a.out))
            print(a.out)
        else:
            problems = check(pathlib.Path(a.video))
            print("\n".join(problems) or f"OK {a.video}")
            return 1 if problems else 0
    except (VideoDataError, OSError, RuntimeError, json.JSONDecodeError, subprocess.SubprocessError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
