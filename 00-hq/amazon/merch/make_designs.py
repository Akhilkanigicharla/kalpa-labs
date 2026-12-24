"""Merch on Demand artwork (24 Dec 2026): 4500 x 5400 px transparent PNG at 300 dpi, sRGB, text kept inside the
~3600 x 4800 safe zone (sellersprite.com and merchtitans.com guides; Amazon's own Merch page did not load, so check the
upload screen). Type only, OFL fonts (Inter), original phrases. Two colour versions per design: dark text for light shirts,
light text for dark shirts. Run: python3 make_designs.py <out folder>
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

W, H, SAFE_W, SAFE_H = 4500, 5400, 3600, 4800
F = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"


def fit(d, lines, max_w, max_h):
    size = 900
    while size > 120:
        f = ImageFont.truetype(F, size)
        if max(d.textlength(l, font=f) for l in lines) <= max_w and len(lines) * size * 1.05 <= max_h * 0.6:
            return f
        size -= 20
    return ImageFont.truetype(F, size)


def draw(design, base, out):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = fit(d, design["lines"], SAFE_W, SAFE_H)
    y = (H - SAFE_H) // 2 + 200
    for i, line in enumerate(design["lines"]):
        fill = tuple(design["color"]) if i == design["accent"] else base
        x = (W - d.textlength(line, font=f)) / 2
        d.text((x, y), line, font=f, fill=fill + (255,))
        y += int(f.size * 1.08)
    img.save(out, "PNG", dpi=(300, 300))


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    for ds in json.load(open(os.path.join(here, "designs.json"), encoding="utf-8")):
        draw(ds, (20, 24, 32), os.path.join(out, f"{ds['id']}-for-light-shirts.png"))
        draw(ds, (250, 250, 250), os.path.join(out, f"{ds['id']}-for-dark-shirts.png"))
    print("done")
