"""Draws the SearchMyAIChats toolbar icons (16-128 px) from the same shapes as the vault's logo:
a green rounded box (Kalpa accent #2F6A3A), three white text lines and a gold dot (#C38E12).
Run: python3 tools/icons.py  (needs Pillow). Drawn at 8x and scaled down for clean edges."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "public" / "icon"
OUT.mkdir(parents=True, exist_ok=True)
S = 8 * 32  # 32-unit grid, as in the SVG mark

def u(v):
    return round(v * S / 32)

img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([u(3), u(5), u(29), u(27)], radius=u(5), fill="#2F6A3A")
w = u(2.6)
for y, x2 in ((13, 22), (17, 18), (21, 20)):
    d.line([u(10), u(y), u(x2), u(y)], fill="#FFFFFF", width=w)
    for x in (u(10), u(x2)):
        d.ellipse([x - w // 2, u(y) - w // 2, x + w // 2, u(y) + w // 2], fill="#FFFFFF")
d.ellipse([u(21), u(18), u(27), u(24)], fill="#C38E12")
for n in (16, 32, 48, 96, 128):
    img.resize((n, n), Image.LANCZOS).save(OUT / f"{n}.png", optimize=True)
print("icons written to", OUT)
