"""Social Team videos with HyperFrames (A118): data -> HTML composition in Kalpa tokens -> 9:16 MP4.

Three templates in social/video-templates/: `offer` (business, headline, up to 3 lines, price, WhatsApp),
`explainer` (our own SVG stickman: problem -> solution -> result) and `product` (a Kalpa product's real screen, data in
social/product_video.py, shots in social/shots.py). The property tour already exists as
social/walkthrough.py (A96, photos -> Reel). Rendering uses HyperFrames (heygen-com/hyperframes, Apache-2.0, npm
`hyperframes`, pinned) with CSS animations only: no GSAP, no web fonts from the internet, no paid API. Each
project folder carries its own fonts, so the same data gives the same frames on every run.

    python3 -m social.hfvideo build  --template offer --data social/video-samples/offer-salon.json --out out/offer
    python3 -m social.hfvideo render --project out/offer --out out/offer.mp4      # needs Node 22 + FFmpeg
    python3 -m social.hfvideo check  --video out/offer.mp4                         # frames checked
    python3 -m social.hfvideo sheet  --video out/offer.mp4 --out out/offer.png     # 24 stills on one picture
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

from . import product_video, shots
from .design import FONTS, clean

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATES = HERE / "video-templates"
HF_VERSION = "0.8.169"  # pinned, docs/toolkit/cloud-sessions.md
W, H = 1080, 1920
SECONDS = {"offer": 12, "explainer": 12, "product": 15}
# Where check() looks: inside scene 1 (twice, for motion), scene 2, and the still end of the last scene.
PEEK = {12: (1.0, 3.0, 6.5, 10.5), 15: (.2, 2.6, 8.7, 14.4)}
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
    if template not in SECONDS:
        raise VideoDataError(f"template: one of {sorted(SECONDS)}")
    if not isinstance(data, dict):
        raise VideoDataError("data: must be a JSON object")
    lang = data.get("lang", "en")
    if lang not in LANGS:
        raise VideoDataError(f"lang: one of {sorted(LANGS)}")
    out = {"lang": "te" if lang == "te" else "en"}
    if template == "product":
        return {**out, **product_video.validate(data, _text, VideoDataError)}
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
    return page_from(template, validate(template, data))


def page_from(template: str, v: dict) -> str:
    e = {k: html.escape(x) for k, x in v.items() if isinstance(x, str)}
    if template == "product":
        e = product_video.values(v, _size)
    elif template == "offer":
        e["shots_css"], e["marker"] = shots.CSS, shots.marker(1.4)
        e["lines_html"] = shots.stack(v["lines"], 4.2)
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
    v = validate(template, data)
    page = page_from(template, v)
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    if template == "product":
        product_video.write_screen(v, out / "screen.png")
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
    """Frame checks: 1080x1920, the right length, every scene drawn (not blank), scenes differ, motion inside scene 1."""
    from PIL import ImageChops, ImageStat  # noqa: PLC0415
    problems = []
    p = probe(video)
    if (p["width"], p["height"]) != (W, H):
        problems.append(f"size {p['width']}x{p['height']}, want {W}x{H}")
    peek = next((PEEK[s] for s in set(SECONDS.values()) if abs(p["duration"] - s) <= 0.3), None)
    if not peek:
        return problems + [f"duration {p['duration']:.2f} s, want {sorted(set(SECONDS.values()))}"]
    early, one, two, three = peek
    seen = {t: frame(video, t) for t in peek}
    for t, img in seen.items():
        if max(ImageStat.Stat(img.convert("L")).stddev) < 8:
            problems.append(f"frame at {t}s looks blank")
    def diff(a, b):
        return sum(ImageStat.Stat(ImageChops.difference(seen[a], seen[b]).convert("L")).mean)
    for a, b in ((one, two), (two, three), (one, three)):
        if diff(a, b) < 2:
            problems.append(f"scenes at {a}s and {b}s look the same")
    if (moved := diff(early, one)) < 0.2:
        problems.append(f"no motion inside scene 1 ({early}s to {one}s differ by {moved:.3f}, want 0.2)")
    return problems


def sheet(video: pathlib.Path, out: pathlib.Path, cols: int = 8, rows: int = 3) -> pathlib.Path:
    """Stills at even steps on one picture, so a video can be judged from a phone without downloading it."""
    from PIL import Image  # noqa: PLC0415
    w, h, gap, n = 270, 480, 12, cols * rows
    length = probe(video)["duration"]
    page = Image.new("RGB", (cols * (w + gap) + gap, rows * (h + gap) + gap), "#8A8F86")
    for i in range(n):
        still = frame(video, min(length * i / (n - 1), length - .1)).resize((w, h))
        page.paste(still, (gap + i % cols * (w + gap), gap + i // cols * (h + gap)))
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--template", required=True); b.add_argument("--data", required=True)
    b.add_argument("--out", required=True)
    r = sub.add_parser("render"); r.add_argument("--project", required=True); r.add_argument("--out", required=True)
    c = sub.add_parser("check"); c.add_argument("--video", required=True)
    h = sub.add_parser("sheet"); h.add_argument("--video", required=True); h.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "build":
            data = json.loads(pathlib.Path(a.data).read_text(encoding="utf-8"))
            print(build(a.template, data, pathlib.Path(a.out)))
        elif a.cmd == "render":
            render(pathlib.Path(a.project), pathlib.Path(a.out))
            print(a.out)
        elif a.cmd == "sheet":
            print(sheet(pathlib.Path(a.video), pathlib.Path(a.out)))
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
