"""Draw sectional-style teaching charts from a JSON spec (original drawings, never copies of FAA charts).

Used by the study-guide books (Part 107 guide, 24-25 Dec 2026). Coordinates are nautical miles on a flat page.
Symbols follow the meanings taught in the book: blue solid = Class B, magenta solid = Class C, blue dashed = Class D,
magenta dashed = Class E to the surface, magenta/blue faded band = Class E floor 700/1,200 ft AGL. --gray prints blue
near-black, magenta mid-grey and dots the 1,200 ft band's edge, so style, tone and labels carry the meaning.

    python3 chartart.py spec.json out.png [--gray]
"""
import json
import math
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import patheffects  # noqa: E402
from matplotlib.patches import Arc, Circle, Polygon, Wedge  # noqa: E402

COLOR = {"blue": "#24479a", "magenta": "#a0207a"}
GRAY = {"blue": "#111111", "magenta": "#757575"}
INK, LAND, MTR = "#1b1b1b", "#f3f1e6", "#5f5f5f"
HALO = [patheffects.withStroke(linewidth=2.2, foreground="white")]
FONT = {"family": "DejaVu Sans", "path_effects": HALO}
PAL = dict(COLOR)
STATE = {"gray": False}


def _c(name):
    return PAL[name]


def _ring(ax, f, color, lw, ls):
    """Circle (r) or ring (r, r_in) boundary; returns label anchor."""
    cx, cy = f["center"]
    for r in [f["r"]] + ([f["r_in"]] if f.get("r_in") else []):
        ax.add_patch(Circle((cx, cy), r, fill=False, ec=color, lw=lw, ls=ls, zorder=3))
    return f.get("label_at", (cx + f["r"] * 0.72, cy + f["r"] * 0.72))


def _label(ax, at, text, color, size=8.5, weight="bold", box=False, ls="-"):
    ax.text(at[0], at[1], text, color=color, fontsize=size, ha="center", va="center", weight=weight, zorder=6,
            bbox=dict(boxstyle="square,pad=0.18", fc="white", ec=color if box else "none", lw=0.8, ls=ls), **FONT)


def _fraction(ax, at, text, color, size=8.5):
    """Ceiling over floor, e.g. '48/25', stacked with a bar like a sectional label."""
    top, bot = text.split("/")
    x, y = at
    ax.text(x, y + 0.02, top, color=color, fontsize=size, ha="center", va="bottom", weight="bold", zorder=7, **FONT)
    ax.text(x, y - 0.02, bot, color=color, fontsize=size, ha="center", va="top", weight="bold", zorder=7, **FONT)
    ax.plot([x - 0.45, x + 0.45], [y, y], color=color, lw=1.0, zorder=7)


def _shelf(ax, f, name):
    color = _c(name)
    at = _ring(ax, f, color, 2.4, "-")
    for lab in f.get("labels", [[at, f["label"]]] if f.get("label") else []):
        _fraction(ax, lab[0], lab[1], color)


def _band(ax, f, name):
    """Faded vignette just inside a circle or polygon: Class E floor 700 (magenta) or 1,200 (blue)."""
    color = _c(name)
    dotted = STATE["gray"] and name == "blue"
    if "polygon" in f:
        pts = f["polygon"]
        for i, w in enumerate((5.0, 3.2, 1.6)):
            ax.add_patch(Polygon(pts, closed=True, fill=False, ec=color, lw=w * 2.2, alpha=0.10 + 0.08 * i,
                                 joinstyle="round", zorder=1))
        if dotted:
            ax.add_patch(Polygon(pts, closed=True, fill=False, ec=color, lw=0.8, ls=(0, (1, 2)), zorder=1))
        return
    (cx, cy), r = f["center"], f["r"]
    t1, t2 = f.get("theta", (0, 360))  # a partial arc makes a short sample band for keys
    for i, w in enumerate((1.2, 0.8, 0.4)):
        ax.add_patch(Wedge((cx, cy), r, t1, t2, width=w, fc=color, ec="none", alpha=0.10 + 0.06 * i, zorder=1))
    if dotted:
        ax.add_patch(Arc((cx, cy), 2 * r, 2 * r, theta1=t1, theta2=t2, ec=color, lw=0.8, ls=(0, (1, 2)), zorder=1))


def _area(ax, f, name, hatch, ls="-"):
    color = INK if name == "ink" else _c(name)
    ax.add_patch(Polygon(f["polygon"], closed=True, fc="none", ec=color, lw=1.4, ls=ls, hatch=hatch, zorder=2))
    xs, ys = zip(*f["polygon"])
    _label(ax, f.get("label_at", (sum(xs) / len(xs), sum(ys) / len(ys))), f["label"], color, size=7.5)


def _data_lines(ax, x, y, lines, color, ha="center"):
    """Data block lines; '{C}' draws the solid-circle C that follows the CTAF; '*' is drawn as a star."""
    r = ax.figure.canvas.get_renderer()
    inv = ax.transData.inverted()
    t = ax.text(0, 0, "Ag", fontsize=6.8, weight="bold", family="DejaVu Sans")
    bb = t.get_window_extent(r)
    t.remove()
    (_, ya), (_, yb) = inv.transform([(0, bb.y0), (0, bb.y1)])
    step = abs(yb - ya) * 1.12  # line spacing in data units, whatever the chart scale
    for i, line in enumerate(lines):
        line = line.replace("*L", "\0").replace("*", "\u2605").replace("\0", "*L")  # star = part-time tower
        parts = [p.strip() for p in line.split("{C}")]
        widths = []
        for p in parts:
            t = ax.text(0, 0, p, fontsize=6.8, weight="bold", family="DejaVu Sans")
            bb = t.get_window_extent(r)
            t.remove()
            (x0, _), (x1, _) = inv.transform([(bb.x0, 0), (bb.x1, 0)])
            widths.append(x1 - x0 if p else 0)
        gap = step * 1.16  # room for the circle plus a space each side
        total = sum(widths) + gap * (len(parts) - 1)
        cx = x - total / 2 if ha == "center" else x
        yy = y - i * step
        for j, p in enumerate(parts):
            ax.text(cx, yy, p, color=color, fontsize=6.8, ha="left", va="top", weight="bold", zorder=6,
                    family="DejaVu Sans", path_effects=[patheffects.withStroke(linewidth=3.2, foreground="white")])
            cx += widths[j]
            if j < len(parts) - 1:
                ax.add_patch(Circle((cx + gap / 2, yy - step * 0.36), step * 0.31, fc=color, ec=color, zorder=7))
                ax.text(cx + gap / 2, yy - step * 0.36, "C", color="white", fontsize=4.6, weight="bold", ha="center",
                        va="center", zorder=8)
                cx += gap


def _airport(ax, f):
    x, y = f["at"]
    color = _c("blue") if f.get("towered") else _c("magenta")
    kind = f.get("kind", "hard" if f.get("runways") else "soft")
    size = f.get("size", 0.9)
    if kind in ("hard", "abandoned"):
        ax.add_patch(Circle((x, y), size, fill=False, ec=color, lw=1.6, zorder=5))
    if kind in ("hard", "long", "abandoned"):
        for ang, ln in f.get("runways", [[0, 1.2]]):
            dx, dy = math.sin(math.radians(ang)) * ln / 2, math.cos(math.radians(ang)) * ln / 2
            ax.plot([x - dx, x + dx], [y - dy, y + dy], color=color, lw=2.4 if kind != "long" else 4.5,
                    solid_capstyle="butt", zorder=5)
            if kind == "long":
                ax.plot([x - dx, x + dx], [y - dy, y + dy], color="white", lw=2.2, solid_capstyle="butt", zorder=5)
    if kind == "abandoned":
        for s in (1, -1):
            ax.plot([x - size, x + size], [y - s * size, y + s * size], color=color, lw=1.4, zorder=6)
    if kind == "soft":
        ax.add_patch(Circle((x, y), 0.45, fc=color, ec=color, zorder=5))
    if kind in ("private", "heliport"):
        ax.add_patch(Circle((x, y), 0.55, fc="white", ec=color, lw=1.4, zorder=5))
        ax.text(x, y, "R" if kind == "private" else "H", color=color, fontsize=7, weight="bold", ha="center",
                va="center", zorder=6)
    off = f.get("data_offset", (0, -1.4))
    _data_lines(ax, x + off[0], y + off[1], [f["name"]] + f.get("data", []), color, f.get("data_ha", "center"))


def _obstacle(ax, f):
    """Inverted V with a dot; taller at 1,000 ft AGL+; group = two; lighted = flash marks; uc = 'UC'."""
    x, y = f["at"]
    h = 1.25 if f["agl"] >= 1000 else 0.8
    for dx in ((-0.22, 0.22) if f.get("group") else (0,)):
        ax.plot([x + dx - 0.28, x + dx, x + dx + 0.28], [y, y + h, y], color=INK, lw=1.2, zorder=5)
        ax.add_patch(Circle((x + dx, y + 0.08), 0.07, fc=INK, ec=INK, zorder=5))
    if f.get("lighted"):  # a small zigzag flash each side of the top
        for sx in (-1, 1):
            zx = [x + sx * d for d in (0.18, 0.42, 0.30, 0.58)]
            ax.plot(zx, [y + h + 0.15, y + h + 0.05, y + h - 0.1, y + h - 0.22], color=INK, lw=0.9, zorder=5)
    tx = x + (0.75 if f.get("group") else 0.55)
    up = f'{f["msl"]:,}'.replace(",", "") + (" UC" if f.get("uc") else "")
    ax.text(tx, y + 0.5, up, fontsize=8, weight="bold", color=INK, va="bottom", zorder=6, **FONT)
    ax.text(tx, y + 0.42, f'({f["agl"]:,})'.replace(",", ""), fontsize=7, color=INK, va="top", zorder=6, **FONT)


def _mef(ax, f):
    x, y = f["at"]
    big, small = str(f["value"]).split(".")
    ax.text(x, y, big, fontsize=20, color=_c("blue"), weight="bold", ha="right", va="center", **FONT)
    ax.text(x + 0.1, y + 0.45, small, fontsize=11, color=_c("blue"), weight="bold", ha="left", va="center", **FONT)


def _waypoint(ax, f):
    x, y = f["at"]
    ax.add_patch(Polygon([(x, y + 0.6), (x + 0.5, y), (x, y - 0.6), (x - 0.5, y)], closed=True, fc="none",
                         ec=_c("magenta"), lw=1.2, zorder=5))
    ax.text(x + 0.8, y, f["name"], fontsize=6.8, color=_c("magenta"), va="center", weight="bold", **FONT)


def _parachute(ax, f):
    x, y = f["at"]
    ax.add_patch(Wedge((x, y + 0.2), 0.6, 0, 180, fc="none", ec=INK, lw=1.1, zorder=5))
    for dx in (-0.6, 0, 0.6):
        ax.plot([x + dx, x], [y + 0.2, y - 0.5], color=INK, lw=0.7, zorder=5)


def _marker(ax, f):
    x, y = f["at"]
    ax.add_patch(Circle((x, y), 0.55, fc="white", ec=INK, lw=1.4, zorder=8))
    ax.text(x, y, str(f["label"]), fontsize=8, weight="bold", ha="center", va="center", zorder=9)


def _line(ax, f, color, ls, lw):
    xs, ys = zip(*f["points"])
    ax.plot(xs, ys, color=color, ls=ls, lw=lw, zorder=2)
    if f.get("label"):
        _label(ax, f.get("label_at", f["points"][len(f["points"]) // 2]), f["label"], color, size=7)


def _box(ax, f):
    """Free text box (keys, captions inside the art)."""
    ax.text(*f["at"], f["text"], fontsize=f.get("size", 6.5), color=INK, ha=f.get("ha", "left"), va="top",
            linespacing=1.3, zorder=9, bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=INK, lw=0.6))


DRAW = {
    "classB": lambda ax, f: _shelf(ax, f, "blue"),
    "classC": lambda ax, f: _shelf(ax, f, "magenta"),
    "classD": lambda ax, f: _label(ax, _ring(ax, f, _c("blue"), 1.5, (0, (5, 3))), f["ceiling"], _c("blue"),
                                   box=True, ls="--"),
    "classE_surface": lambda ax, f: _ring(ax, f, _c("magenta"), 1.5, (0, (5, 3))),
    "classE700": lambda ax, f: _band(ax, f, "magenta"),
    "classE1200": lambda ax, f: _band(ax, f, "blue"),
    "modec": lambda ax, f: _ring(ax, f, _c("magenta"), 0.7, "-"),
    "trsa": lambda ax, f: _ring(ax, f, "#8c8c8c", 1.6, "-"),
    "restricted": lambda ax, f: _area(ax, f, "blue", "////"),
    "prohibited": lambda ax, f: _area(ax, f, "blue", "xxxx"),
    "warning": lambda ax, f: _area(ax, f, "blue", "\\\\\\\\"),
    "moa": lambda ax, f: _area(ax, f, "magenta", "////"),
    "alert": lambda ax, f: _area(ax, f, "magenta", "\\\\\\\\"),
    "tfr": lambda ax, f: _area(ax, f, "ink", None, ls=(0, (2, 2))),
    "airport": _airport,
    "obstacle": _obstacle,
    "mef": _mef,
    "vfr_waypoint": _waypoint,
    "parachute": _parachute,
    "marker": _marker,
    "isogonic": lambda ax, f: _line(ax, f, _c("magenta"), (0, (8, 4)), 1.0),
    "mtr": lambda ax, f: _line(ax, f, MTR, "-", 1.0),
    "road": lambda ax, f: _line(ax, f, "#7a7a7a", "-", 1.2),
    "river": lambda ax, f: _line(ax, f, "#5a8fc8", "-", 1.4),
    "box": _box,
    "text": lambda ax, f: ax.text(*f["at"], f["text"], fontsize=f.get("size", 7), color=f.get("color", INK),
                                  ha=f.get("ha", "center"), va="center", style=f.get("style", "normal"),
                                  weight=f.get("weight", "normal"), zorder=7, **FONT),
}


def _latlon(ax, g, x0, x1, y0, y1):
    """Grid lines every `step_min` minutes from (x0+x_off, y0+y_off); g = {lat0, lon0 (deg at the first lines),
    step_min, nm_per_min_x, ticks}. With ticks, a short tick each minute and a longer one every 10."""
    step, kx = g.get("step_min", 15), g.get("nm_per_min_x", 0.8)  # longitude minutes shrink with latitude
    gx, gy = x0 + g.get("x_off", 0), y0 + g.get("y_off", 0)
    ys = [gy + i * step for i in range(int((y1 - gy) / step) + 1)]
    xs = [gx + i * step * kx for i in range(int((x1 - gx) / (step * kx)) + 1)]
    for i, y in enumerate(ys):
        tot = round(g["lat0"] * 60 + i * step)
        ax.axhline(y, color=INK, lw=0.6, alpha=0.7, zorder=0)
        ax.text(x0 + 0.3, y + 0.25, f"{tot // 60}°{tot % 60:02d}'N", fontsize=6, color=INK, zorder=4, **FONT)
    for i, x in enumerate(xs):
        tot = round(abs(g["lon0"]) * 60 - i * step)  # moving east, west longitude falls
        ax.axvline(x, color=INK, lw=0.6, alpha=0.7, zorder=0)
        ax.text(x + 0.3, y0 + 0.3, f"{tot // 60}°{tot % 60:02d}'W", fontsize=6, color=INK, rotation=90, zorder=4,
                **FONT)
    if not g.get("ticks"):
        return
    for m in range(-int(step) * 3, int(step) * 6):
        ln = 0.45 if m % 10 == 0 else 0.22
        xt, yt = gx + m * kx, gy + m
        for y in ys:
            if x0 < xt < x1:
                ax.plot([xt, xt], [y - ln, y + ln], color=INK, lw=0.5, zorder=0)
        for x in xs:
            if y0 < yt < y1:
                ax.plot([x - ln, x + ln], [yt, yt], color=INK, lw=0.5, zorder=0)


def render(spec, out, gray=False):
    PAL.update(GRAY if gray else COLOR)
    STATE["gray"] = gray
    x0, x1, y0, y1 = spec["extent"]
    w = spec.get("width_in", 5.6)
    fig, ax = plt.subplots(figsize=(w, w * (y1 - y0) / (x1 - x0)), dpi=spec.get("dpi", 300))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_facecolor(LAND)
    ax.set_xticks([])
    ax.set_yticks([])
    fig.tight_layout(pad=0.2)  # fix the layout first: data-block widths are measured in data units
    if spec.get("grid"):
        _latlon(ax, spec["grid"], x0, x1, y0, y1)
    for f in spec["features"]:
        DRAW[f["type"]](ax, f)
    ax.text(x1 - 0.3, y0 + 0.3, spec.get("note", "Made-up teaching chart. Not for navigation."), fontsize=6,
            ha="right", va="bottom", style="italic", color=INK, **FONT)
    fig.savefig(out, dpi=spec.get("dpi", 300))
    plt.close(fig)
    PAL.update(COLOR)
    if gray:
        from PIL import Image
        Image.open(out).convert("L").save(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    render(json.load(open(a[0], encoding="utf-8")), a[1], gray="--gray" in a)
