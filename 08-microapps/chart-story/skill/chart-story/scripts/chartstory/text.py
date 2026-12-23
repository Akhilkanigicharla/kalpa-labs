"""Text drawing with per-script font fallback (Latin, Telugu, Devanagari).

Telugu and Devanagari need Pillow built with libraqm for correct letter joining.
`shaping_ok()` reports it; render.py warns when Indian-language text is used without it.
"""
import functools
import os

from PIL import ImageFont, features

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets")

FONTS = os.path.join(ASSETS, "fonts")
FACES = {
    "serif": "NotoSerif-Regular.ttf", "serif-bold": "NotoSerif-Bold.ttf",
    "serif-italic": "NotoSerif-Italic.ttf", "sans-bold": "NotoSans-Bold.ttf",
    "telugu": "NotoSansTelugu-Bold.ttf", "devanagari": "NotoSansDevanagari-Bold.ttf",
}


def shaping_ok():
    return features.check("raqm")


def script_of(ch):
    o = ord(ch)
    if 0x0C00 <= o <= 0x0C7F:
        return "telugu"
    if 0x0900 <= o <= 0x097F or 0xA8E0 <= o <= 0xA8FF:
        return "devanagari"
    return None


def needs_indic(text):
    return any(script_of(c) for c in text or "")


@functools.lru_cache(maxsize=256)
def font(face, size):
    size = max(6, int(round(size)))
    kw = {"layout_engine": ImageFont.Layout.RAQM} if shaping_ok() else {}
    return ImageFont.truetype(os.path.join(FONTS, FACES[face]), size, **kw)


def runs(text, face):
    """Split text into (substring, face) runs; spaces and digits stick to the run before."""
    out = []
    for ch in text:
        sc = script_of(ch)
        f = sc or (out[-1][1] if out and (ch.isspace() or ch.isdigit() or ch in ".,:;!?-'\"()") else face)
        if out and out[-1][1] == f:
            out[-1][0] += ch
        else:
            out.append([ch, f])
    return [(t, f) for t, f in out]


@functools.lru_cache(maxsize=4096)
def measure(text, face, size, spacing=0):
    w = 0
    asc = desc = 0
    for t, f in runs(text, face):
        fnt = font(f, size)
        if spacing:
            w += sum(fnt.getlength(c) + spacing for c in t)
        else:
            w += fnt.getlength(t)
        a, d = fnt.getmetrics()
        asc, desc = max(asc, a), max(desc, d)
    return w, asc + desc, asc


def draw_text(draw, xy, text, face, size, fill, spacing=0, anchor="ls", stroke=0, stroke_fill=None):
    """Draw text at xy. anchor: l/m/r + s (baseline) or m (middle)."""
    w, h, asc = measure(text, face, size, spacing)
    x, y = xy
    if anchor[0] == "m":
        x -= w / 2
    elif anchor[0] == "r":
        x -= w
    if anchor[1] == "m":
        y += asc - h / 2
    for t, f in runs(text, face):
        fnt = font(f, size)
        if spacing:
            for c in t:
                draw.text((x, y), c, font=fnt, fill=fill, anchor="ls", stroke_width=stroke, stroke_fill=stroke_fill)
                x += fnt.getlength(c) + spacing
        else:
            draw.text((x, y), t, font=fnt, fill=fill, anchor="ls", stroke_width=stroke, stroke_fill=stroke_fill)
            x += fnt.getlength(t)
    return w, h


def wrap(text, face, size, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if cur and measure(trial, face, size)[0] > max_w:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines
