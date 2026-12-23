"""Render a big map 'plate' for one scene; frames are cut from it.

Look: printed-atlas paper, waterlined coasts (rings around land, as on old
engraved charts), faint sea hatching, dashed borders, letter-spaced labels.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from . import geo

STYLES = {
    "atlas": {"paper": (239, 230, 210), "land": (247, 241, 226), "ink": (43, 40, 36), "sea_line": (120, 132, 140),
              "border": (128, 116, 98), "river": (96, 128, 150), "label": (70, 64, 56), "sea_label": (88, 104, 116),
              "accent": (200, 69, 47), "accent2": (47, 93, 138), "accent3": (196, 150, 40), "shade": (90, 80, 60)},
    "night": {"paper": (27, 32, 38), "land": (44, 50, 57), "ink": (214, 206, 190), "sea_line": (70, 92, 108),
              "border": (120, 128, 132), "river": (80, 130, 160), "label": (196, 190, 176), "sea_label": (110, 140, 160),
              "accent": (236, 106, 76), "accent2": (98, 160, 220), "accent3": (232, 190, 80), "shade": (10, 12, 14)},
}
SS = 2  # supersampling for smooth edges
MAX_PLATE = 4600  # longest side of a plate in final pixels


def color(style, name):
    if isinstance(name, (list, tuple)):
        return tuple(name[:3])
    if isinstance(name, str) and name.startswith("#") and len(name) == 7:
        return tuple(int(name[i:i + 2], 16) for i in (1, 3, 5))
    return STYLES[style].get(name or "accent", STYLES[style]["accent"])


class Plate:
    """A rendered map covering mercator box `mbox` at `scale` px per mercator unit."""

    def __init__(self, world, mbox, scale, style="atlas", indian_states="auto"):
        self.world, self.mbox, self.scale, self.style = world, mbox, scale, style
        self.w = max(8, int(math.ceil((mbox[2] - mbox[0]) * scale)))
        self.h = max(8, int(math.ceil((mbox[3] - mbox[1]) * scale)))
        self.indian_states = indian_states

    # projection into plate pixels (at supersample factor k)
    def px(self, lon, lat, k=1, shift=0.0):
        x, y = geo.merc(lon + shift, lat)
        return ((x - self.mbox[0]) * self.scale * k, (self.mbox[3] - y) * self.scale * k)

    def _shifts(self):
        s = [0.0]
        if self.mbox[2] > 180:
            s.append(360.0)
        if self.mbox[0] < -180:
            s.append(-360.0)
        return s

    def _ring_px(self, ring, k, shift):
        return [self.px(lon, lat, k, shift) for lon, lat in ring]

    def _visible(self, bbox, shift):
        x0, y0 = geo.merc(bbox[0] + shift, bbox[1])
        x1, y1 = geo.merc(bbox[2] + shift, bbox[3])
        m = self.mbox
        return not (x1 < m[0] or x0 > m[2] or y1 < m[1] or y0 > m[3])

    def render(self):
        st = STYLES[self.style]
        k = SS
        W, H = self.w * k, self.h * k
        img = Image.new("RGB", (W, H), st["paper"])
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        polys = []
        for c in self.world.countries:
            for sh in self._shifts():
                if not self._visible(c["bbox"], sh):
                    continue
                for ring in self.world.rings(c):
                    pts = self._ring_px(ring, k, sh)
                    if len(pts) >= 3:
                        md.polygon(pts, fill=255)
                        polys.append((c, pts))
        self._sea(img, mask, st, k)
        land = Image.new("RGB", (W, H), st["land"])
        img.paste(land, (0, 0), mask)
        self._shade(img, mask, st)
        d = ImageDraw.Draw(img)
        lw = max(1, round(1.1 * k))
        for lake in self.world.lakes:
            for sh in self._shifts():
                for r in lake["rings"]:
                    pts = [self.px(r[i] / self.world.q, r[i + 1] / self.world.q, k, sh) for i in range(0, len(r), 2)]
                    if len(pts) >= 3 and self._on(pts):
                        d.polygon(pts, fill=st["paper"], outline=st["sea_line"], width=lw)
        deg_px = self.scale * k  # px per degree of longitude
        if deg_px > 18:  # rivers only once zoomed in a little
            for rv in self.world.rivers:
                pts = [self.px(rv["line"][i] / self.world.q, rv["line"][i + 1] / self.world.q, k)
                       for i in range(0, len(rv["line"]), 2)]
                if self._on(pts):
                    d.line(pts, fill=st["river"], width=max(1, round(0.9 * k)), joint="curve")
        for c, pts in polys:  # country borders: dashed
            dashed(d, pts + pts[:1], st["border"], max(1, round(1.0 * k)), 7 * k, 5 * k)
        show_states = self.indian_states is True or (self.indian_states == "auto" and deg_px > 60)
        if show_states:
            for s in self.world.states:
                if self._visible(s["bbox"], 0):
                    for ring in self.world.rings(s):
                        pts = self._ring_px(ring, k, 0)
                        dashed(d, pts + pts[:1], st["border"], max(1, round(0.8 * k)), 4 * k, 4 * k)
        pole_y = (self.px(0, -geo.MAX_LAT, k)[1], self.px(0, geo.MAX_LAT, k)[1])
        for c, pts in polys:  # coastline ink on top, skipping the flat edge where the map stops at the poles
            ring = pts + pts[:1]
            run = [ring[0]]
            for a, b in zip(ring, ring[1:]):
                flat = any(abs(a[1] - py) < 0.6 and abs(b[1] - py) < 0.6 for py in pole_y)
                if flat:
                    if len(run) > 1:
                        d.line(run, fill=st["ink"], width=max(1, round(1.6 * k)), joint="curve")
                    run = [b]
                else:
                    run.append(b)
            if len(run) > 1:
                d.line(run, fill=st["ink"], width=max(1, round(1.6 * k)), joint="curve")
        self._graticule(d, st, k)
        return img.resize((self.w, self.h), Image.LANCZOS)

    def _on(self, pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return max(xs) >= 0 and min(xs) <= self.w * SS and max(ys) >= 0 and min(ys) <= self.h * SS

    def _sea(self, img, mask, st, k):
        """Waterlines around coasts + faint horizontal hatching on the open sea."""
        W, H = img.size
        f = 4
        small = mask.resize((max(1, W // f), max(1, H // f)), Image.BILINEAR)
        rad = max(3.0, 26.0 / f * k)
        blur = small.filter(ImageFilter.GaussianBlur(rad))
        levels = (150, 96, 58)
        lut = [0] * 256
        for i, lv in enumerate(levels):
            for v in range(max(1, lv - 2), min(255, lv + 2)):
                lut[v] = int(120 - i * 20)
        rings = blur.point(lut).resize((W, H), Image.BILINEAR)
        ink = Image.new("RGB", (W, H), st["sea_line"])
        img.paste(ink, (0, 0), rings)
        hatch = Image.new("L", (W, H), 0)
        hd = ImageDraw.Draw(hatch)
        gap = max(4, 9 * k)
        for y in range(0, H, gap):
            hd.line([(0, y), (W, y)], fill=46, width=max(1, k // 2 + 1))
        far = blur.point(lambda v: 255 if v < 6 else 0).resize((W, H), Image.BILINEAR)
        hatch = Image.composite(hatch, Image.new("L", (W, H), 0), far)
        img.paste(ink, (0, 0), hatch)

    def _shade(self, img, mask, st):
        """A soft inner edge on land so coasts read as printed relief."""
        W, H = img.size
        small = mask.resize((max(1, W // 4), max(1, H // 4)), Image.BILINEAR)
        edge = small.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(max(0, 255 - v) * 0.22) if v > 0 else 0)
        edge = edge.resize((W, H), Image.BILINEAR)
        edge = Image.composite(edge, Image.new("L", (W, H), 0), mask)
        img.paste(Image.new("RGB", (W, H), st["shade"]), (0, 0), edge)

    def _graticule(self, d, st, k):
        span = (self.mbox[2] - self.mbox[0])
        step = 30 if span > 120 else 10 if span > 30 else 5 if span > 12 else 1
        lon = math.floor(self.mbox[0] / step) * step
        while lon <= self.mbox[2]:
            x = (lon - self.mbox[0]) * self.scale * k
            dashed(d, [(x, 0), (x, self.h * k)], st["sea_line"], max(1, k // 2), 2 * k, 10 * k)
            lon += step
        for lat in range(-80, 81, step):
            _, y = self.px(0, lat, k)
            if 0 <= y <= self.h * k:
                dashed(d, [(0, y), (self.w * k, y)], st["sea_line"], max(1, k // 2), 2 * k, 10 * k)


def dashed(d, pts, fill, width, on, off):
    """Draw a dashed polyline (dash phase carries across vertices)."""
    phase, drawing = 0.0, True  # phase = length already used of the current dash/gap
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-9:
            continue
        pos = 0.0
        while seg - pos > 1e-9:
            left = (on if drawing else off) - phase
            step = min(left, seg - pos)
            if drawing:
                a, b = pos / seg, (pos + step) / seg
                d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
                       fill=fill, width=width)
            pos += step
            phase += step
            if phase >= (on if drawing else off) - 1e-9:
                phase, drawing = 0.0, not drawing


def highlight_layer(plate, region, rgb, k=SS):
    """Region filled in colour + diagonal hatch + ink edge, as (RGBA image, (x, y) offset in plate px)."""
    rings = []
    for sh in plate._shifts():
        for ring in plate.world.rings(region):
            pts = plate._ring_px(ring, k, sh)
            if len(pts) >= 3:
                rings.append(pts)
    if not rings:
        return None, (0, 0)
    pad = 4 * k
    x0 = max(0, int(min(p[0] for r in rings for p in r)) - pad)
    y0 = max(0, int(min(p[1] for r in rings for p in r)) - pad)
    x1 = min(plate.w * k, int(max(p[0] for r in rings for p in r)) + pad)
    y1 = min(plate.h * k, int(max(p[1] for r in rings for p in r)) + pad)
    x0, y0 = x0 - x0 % k, y0 - y0 % k
    if x1 <= x0 or y1 <= y0:
        return None, (0, 0)
    W, H = x1 - x0 + (k - (x1 - x0) % k) % k, y1 - y0 + (k - (y1 - y0) % k) % k
    rings = [[(x - x0, y - y0) for x, y in r] for r in rings]
    m = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m)
    for pts in rings:
        md.polygon(pts, fill=255)
    hatch = Image.new("L", (W, H), 0)
    hd = ImageDraw.Draw(hatch)
    gap = 12 * k
    for x in range(-H, W, gap):
        hd.line([(x, H), (x + H, 0)], fill=255, width=max(1, k))
    layer = Image.new("RGBA", (W, H), rgb + (0,))
    layer.putalpha(m.point(lambda v: v * 150 // 255))
    dark = tuple(int(c * 0.6) for c in rgb)
    hatch_rgba = Image.new("RGBA", (W, H), dark + (0,))
    hatch_rgba.putalpha(Image.composite(hatch.point(lambda v: v * 110 // 255), Image.new("L", (W, H), 0), m))
    layer = Image.alpha_composite(layer, hatch_rgba)
    ld = ImageDraw.Draw(layer)
    for pts in rings:
        ld.line(pts + pts[:1], fill=dark + (255,), width=max(1, round(2.2 * k)), joint="curve")
    return layer.resize((W // k, H // k), Image.LANCZOS), (x0 // k, y0 // k)
