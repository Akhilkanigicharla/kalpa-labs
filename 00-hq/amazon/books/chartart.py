"""Draw sectional-style teaching charts from a JSON spec (original drawings, never copies of FAA charts).

Used by the study-guide books (Part 107 guide, 24-25 Dec 2026). Coordinates are nautical miles on a flat page.
Symbols follow the meanings taught in the book: blue solid = Class B, magenta solid = Class C, blue dashed = Class D,
magenta dashed = Class E to the surface, magenta/blue faded band = Class E floor 700/1,200 ft AGL. Line styles and
labels also differ, so the drawing still reads in grayscale.

    python3 chartart.py spec.json out.png [--gray]
"""
import json
import math
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import patheffects  # noqa: E402
from matplotlib.patches import Circle, Polygon, Wedge  # noqa: E402

BLUE, MAGENTA, INK, LAND = "#24479a", "#a0207a", "#1b1b1b", "#f3f1e6"
HALO = [patheffects.withStroke(linewidth=2.2, foreground="white")]
FONT = {"family": "DejaVu Sans", "path_effects": HALO}


def _ring(ax, f, color, lw, ls):
    """Circle (r) or ring (r, r_in) boundary; returns label anchor."""
    cx, cy = f["center"]
    for r in [f["r"]] + ([f["r_in"]] if f.get("r_in") else []):
        ax.add_patch(Circle((cx, cy), r, fill=False, ec=color, lw=lw, ls=ls, zorder=3))
    return f.get("label_at", (cx + f["r"] * 0.72, cy + f["r"] * 0.72))


def _label(ax, at, text, color, size=8.5, weight="bold", box=False):
    ax.text(at[0], at[1], text, color=color, fontsize=size, ha="center", va="center", weight=weight, zorder=6,
            bbox=dict(boxstyle="square,pad=0.15", fc="white", ec=color if box else "none", lw=0.8), **FONT)


def _band(ax, f, color):
    """Faded vignette just inside a circle or polygon: Class E floor 700 (magenta) or 1,200 (blue)."""
    if "polygon" in f:
        pts = f["polygon"]
        for i, w in enumerate((5.0, 3.2, 1.6)):
            ax.add_patch(Polygon(pts, closed=True, fill=False, ec=color, lw=w * 2.2, alpha=0.10 + 0.08 * i,
                                 joinstyle="round", zorder=1))
        return
    cx, cy = f["center"]
    r = f["r"]
    for i, w in enumerate((1.2, 0.8, 0.4)):
        ax.add_patch(Wedge((cx, cy), r, 0, 360, width=w, fc=color, ec="none", alpha=0.10 + 0.06 * i, zorder=1))


def _area(ax, f, color, hatch, ls="-"):
    ax.add_patch(Polygon(f["polygon"], closed=True, fc="none", ec=color, lw=1.4, ls=ls, hatch=hatch, zorder=2))
    xs, ys = zip(*f["polygon"])
    _label(ax, f.get("label_at", (sum(xs) / len(xs), sum(ys) / len(ys))), f["label"], color, size=7.5)


def _airport(ax, f):
    x, y = f["at"]
    color = BLUE if f.get("towered") else MAGENTA
    if f.get("runways"):
        ax.add_patch(Circle((x, y), f.get("size", 0.9), fill=False, ec=color, lw=1.6, zorder=5))
        for ang, ln in f["runways"]:
            dx, dy = math.sin(math.radians(ang)) * ln / 2, math.cos(math.radians(ang)) * ln / 2
            ax.plot([x - dx, x + dx], [y - dy, y + dy], color=color, lw=2.4, solid_capstyle="butt", zorder=5)
    else:  # soft or small field: filled circle
        ax.add_patch(Circle((x, y), 0.45, fc=color, ec=color, zorder=5))
    lines = [f["name"]] + f.get("data", [])
    off = f.get("data_offset", (0, -1.6))
    ax.text(x + off[0], y + off[1], "\n".join(lines), color=color, fontsize=6.8, ha="center", va="top",
            linespacing=1.15, zorder=6, weight="bold", **FONT)


def _obstacle(ax, f):
    x, y = f["at"]
    tri = [(x - 0.35, y), (x + 0.35, y), (x, y + 0.9)]
    ax.add_patch(Polygon(tri, closed=True, fc=INK if f.get("group") else "none", ec=INK, lw=1.1, zorder=5))
    if f.get("lighted"):
        for a in (35, 90, 145):
            ax.plot([x, x + 0.55 * math.cos(math.radians(a))], [y + 1.0, y + 1.0 + 0.55 * math.sin(math.radians(a))],
                    color=INK, lw=0.7, zorder=5)
    ax.text(x + 0.6, y + 0.55, f'{f["msl"]:,}', fontsize=8, weight="bold", color=INK, va="bottom", **FONT)
    ax.text(x + 0.6, y + 0.45, f'({f["agl"]:,})', fontsize=7, color=INK, va="top", **FONT)


def _mef(ax, f):
    x, y = f["at"]
    big, small = str(f["value"]).split(".")
    ax.text(x, y, big, fontsize=20, color=BLUE, weight="bold", ha="right", va="center", **FONT)
    ax.text(x + 0.1, y + 0.45, small, fontsize=11, color=BLUE, weight="bold", ha="left", va="center", **FONT)


def _waypoint(ax, f):
    x, y = f["at"]
    ax.add_patch(Polygon([(x, y + 0.6), (x + 0.5, y), (x, y - 0.6), (x - 0.5, y)], closed=True, fc="none",
                         ec=MAGENTA, lw=1.2, zorder=5))
    ax.text(x + 0.8, y, f["name"], fontsize=6.8, color=MAGENTA, va="center", weight="bold", **FONT)


def _parachute(ax, f):
    x, y = f["at"]
    ax.add_patch(Wedge((x, y + 0.2), 0.6, 0, 180, fc="none", ec=INK, lw=1.1, zorder=5))
    for dx in (-0.6, 0, 0.6):
        ax.plot([x + dx, x], [y + 0.2, y - 0.5], color=INK, lw=0.7, zorder=5)


def _marker(ax, f):
    x, y = f["at"]
    ax.add_patch(Circle((x, y), 0.55, fc="white", ec=INK, lw=1.2, zorder=8))
    ax.text(x, y, str(f["label"]), fontsize=8, weight="bold", ha="center", va="center", zorder=9, **FONT)


def _line(ax, f, color, ls, lw):
    xs, ys = zip(*f["points"])
    ax.plot(xs, ys, color=color, ls=ls, lw=lw, zorder=2)
    if f.get("label"):
        _label(ax, f.get("label_at", f["points"][len(f["points"]) // 2]), f["label"], color, size=7)


DRAW = {
    "classB": lambda ax, f: _label(ax, _ring(ax, f, BLUE, 2.4, "-"), f["label"], BLUE, box=True),
    "classC": lambda ax, f: _label(ax, _ring(ax, f, MAGENTA, 2.4, "-"), f["label"], MAGENTA, box=True),
    "classD": lambda ax, f: _label(ax, _ring(ax, f, BLUE, 1.5, (0, (5, 3))), f["ceiling"], BLUE, box=True),
    "classE_surface": lambda ax, f: _ring(ax, f, MAGENTA, 1.5, (0, (5, 3))),
    "classE700": lambda ax, f: _band(ax, f, MAGENTA),
    "classE1200": lambda ax, f: _band(ax, f, BLUE),
    "restricted": lambda ax, f: _area(ax, f, BLUE, "////"),
    "prohibited": lambda ax, f: _area(ax, f, BLUE, "xxxx"),
    "warning": lambda ax, f: _area(ax, f, BLUE, "\\\\\\\\"),
    "moa": lambda ax, f: _area(ax, f, MAGENTA, "////"),
    "alert": lambda ax, f: _area(ax, f, MAGENTA, "\\\\\\\\"),
    "tfr": lambda ax, f: _area(ax, f, INK, None, ls=(0, (2, 2))),
    "airport": _airport,
    "obstacle": _obstacle,
    "mef": _mef,
    "vfr_waypoint": _waypoint,
    "parachute": _parachute,
    "marker": _marker,
    "isogonic": lambda ax, f: _line(ax, f, MAGENTA, (0, (8, 4)), 1.0),
    "road": lambda ax, f: _line(ax, f, "#7a7a7a", "-", 1.2),
    "river": lambda ax, f: _line(ax, f, "#5a8fc8", "-", 1.4),
    "text": lambda ax, f: ax.text(*f["at"], f["text"], fontsize=f.get("size", 7), color=f.get("color", INK),
                                  ha="center", va="center", style=f.get("style", "normal"), **FONT),
}


def _latlon(ax, g, x0, x1, y0, y1):
    """Grid every `step` minutes; g = {lat0 (deg N at y0), lon0 (deg W at x0), step_min, nm_per_min_x}."""
    step = g.get("step_min", 15)
    kx = g.get("nm_per_min_x", 0.8)  # longitude minutes shrink with latitude
    for i in range(0, int((y1 - y0) / step) + 1):
        y = y0 + i * step
        tot = round(g["lat0"] * 60 + i * step)
        ax.axhline(y, color=INK, lw=0.4, alpha=0.5, zorder=0)
        ax.text(x0 + 0.3, y + 0.25, f"{tot // 60}°{tot % 60:02d}'N", fontsize=6, color=INK, **FONT)
    for i in range(0, int((x1 - x0) / (step * kx)) + 1):
        x = x0 + i * step * kx
        tot = round(abs(g["lon0"]) * 60 - i * step)  # moving east, west longitude falls
        ax.axvline(x, color=INK, lw=0.4, alpha=0.5, zorder=0)
        ax.text(x + 0.3, y0 + 0.3, f"{tot // 60}°{tot % 60:02d}'W", fontsize=6, color=INK, rotation=90, **FONT)


def render(spec, out, gray=False):
    x0, x1, y0, y1 = spec["extent"]
    w = spec.get("width_in", 5.6)
    fig, ax = plt.subplots(figsize=(w, w * (y1 - y0) / (x1 - x0)), dpi=spec.get("dpi", 300))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_facecolor(LAND)
    ax.set_xticks([])
    ax.set_yticks([])
    if spec.get("grid"):
        _latlon(ax, spec["grid"], x0, x1, y0, y1)
    for f in spec["features"]:
        DRAW[f["type"]](ax, f)
    ax.text(x1 - 0.3, y0 + 0.3, spec.get("note", "Made-up teaching chart. Not for navigation."), fontsize=6,
            ha="right", va="bottom", style="italic", color=INK, **FONT)
    fig.tight_layout(pad=0.2)
    fig.savefig(out, dpi=spec.get("dpi", 300))
    plt.close(fig)
    if gray:
        from PIL import Image
        Image.open(out).convert("L").save(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    render(json.load(open(a[0], encoding="utf-8")), a[1], gray="--gray" in a)
