"""The `product` video: a hook, the product's real screen with three things pointed out, then what you get (24 Dec 2026).

Data -> the values video-templates/product.html needs. Used by social/hfvideo.py; the shots themselves are in social/shots.py.
Data fields: product, hook, key (one word of the hook to underline), screen (a real screenshot, 760 px wide or more), crop_y
(optional: where the shown part starts), targets (2-3 of {x, y, w, h, label} in screenshot pixels), lines (2-3), cta, url.
"""
from __future__ import annotations

import html
import pathlib
import re

from . import shots

REPO = pathlib.Path(__file__).resolve().parents[3]
LIMITS = {"product": (True, 40), "hook": (True, 60), "key": (False, 20), "cta": (True, 34), "url": (True, 44)}
MIN_W, SHOT_W, SHOT_MAX_H = 760, 900, 1460
TOP, CAPTION = 110, 240  # room above the screen, and under it for the caption
SCAN_AT, SCAN_S = 4.5, 3.4
# Kalpa's own site or a store listing. Never the code repository (Akhil, 22 Dec 2026).
URL_OK = re.compile(r"^(kalpalabs\.dpdns\.org|chromewebstore\.google\.com|t\.me)(/[A-Za-z0-9/_\-]*)?$")


def _num(t: dict, key: str, err) -> float:
    v = t.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise err(f"targets: {key} must be a number")
    return float(v)


def screen_path(data: dict, err) -> pathlib.Path:
    raw = data.get("screen")
    if not isinstance(raw, str) or not raw:
        raise err("screen: missing")
    p = (REPO / raw).resolve()
    if not p.is_relative_to(REPO) or p.suffix.lower() not in (".png", ".webp", ".jpg") or not p.is_file():
        raise err("screen: must be a picture inside this repo")
    return p


def validate(data: dict, text, err) -> dict:
    """`text` is hfvideo's cleaner and `err` its error type, so every template refuses bad words the same way."""
    out = {k: text(data, k, req, limit) for k, (req, limit) in LIMITS.items()}
    if out["key"] and out["key"].casefold() not in out["hook"].casefold():
        raise err("key: must be a word of the hook")
    if not URL_OK.match(out["url"]):
        raise err("url: only our site, our store listing or our Telegram")
    lines = data.get("lines")
    if not isinstance(lines, list) or not 2 <= len(lines) <= 3:
        raise err("lines: 2 or 3 lines")
    out["lines"] = [text({"line": x}, "line", True, 40) for x in lines]
    out["screen"] = screen_path(data, err)
    from PIL import Image  # noqa: PLC0415 (only this template needs it)
    with Image.open(out["screen"]) as im:
        w, h = im.size
    if w < MIN_W:
        raise err(f"screen: {w} px wide, needs {MIN_W} or more to stay sharp")
    top = data.get("crop_y", 0)
    if isinstance(top, bool) or not isinstance(top, int) or not 0 <= top <= h - 600:
        raise err("crop_y: must leave at least 600 px of the picture")
    out["scale"] = SHOT_W / w
    out["view_h"] = min(SHOT_MAX_H, round((h - top) * out["scale"]))
    out["crop_y"] = top
    raw = data.get("targets")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 3 or not all(isinstance(t, dict) for t in raw):
        raise err("targets: 2 or 3 places on the screen")
    out["targets"] = []
    for t in raw:
        box = {k: _num(t, k, err) for k in ("x", "y", "w", "h")}
        box["y"] -= top
        if box["x"] < 0 or box["y"] < 0 or box["w"] < 40 or box["h"] < 24 or box["x"] + box["w"] > w \
                or (box["y"] + box["h"]) * out["scale"] > out["view_h"]:
            raise err("targets: a box is outside the part of the screen we show")
        out["targets"].append({**box, "label": text(t, "label", True, 26)})
    return out


def values(v: dict, size) -> dict:
    """Every placeholder in product.html, already escaped. `size` is hfvideo's shrink-to-fit helper."""
    e = {k: html.escape(v[k]) for k in ("product", "cta", "url")}
    h = v["view_h"]
    brackets, says = shots.focus(v["targets"], v["scale"], h, SCAN_AT, SCAN_S)
    return {
        **e, "lang": v["lang"], "shots_css": shots.CSS,
        "hook_html": shots.underline(v["hook"], v["key"], 1.3), "hook_size": str(size(v["hook"], 170, 116)),
        "shot_x": str((1080 - SHOT_W) // 2), "shot_y": str(max(TOP, (1920 - CAPTION - h) // 2)), "shot_w": str(SHOT_W), "shot_h": str(h),
        "edge_w": str(SHOT_W), "edge_h": str(h), "scan_at": str(SCAN_AT), "scan_s": str(SCAN_S),
        "focus_html": brackets, "says_html": says,
        "stack_html": shots.stack(v["lines"], 9.6),
        "line_size": str(size(max(v["lines"], key=len), 72, 58, 20, 40)), "cta_size": str(size(v["cta"], 130, 96, 14, 34)),
        "url_size": str(size(v["url"], 60, 40, 24, 44)),
    }


def write_screen(v: dict, out: pathlib.Path) -> None:
    from PIL import Image  # noqa: PLC0415
    with Image.open(v["screen"]) as im:
        im = im.convert("RGB")
        im.crop((0, v["crop_y"], im.width, min(im.height, v["crop_y"] + round(v["view_h"] / v["scale"])))).save(out)
