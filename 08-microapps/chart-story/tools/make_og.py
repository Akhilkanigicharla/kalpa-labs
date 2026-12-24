"""Draws web/media/og.png (1200x630 share image) from the GDP example: the last year as a bar race frame.
Run: python3 08-microapps/chart-story/tools/make_og.py   (Pillow; fonts from the skill's OFL Noto set)."""
import json, pathlib
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parents[1]
F = HERE / "skill/chart-story/assets/fonts"
ex = json.loads((HERE / "web/examples/gdp.json").read_text(encoding="utf-8"))
names, values = ex["names"], ex["values"]
last = [(r[-1] or 0, n) for r, n in zip(values, names)]
top = sorted(last, reverse=True)[:6]
COLS = ["#2F6A3A", "#2F6F78", "#8A4A28", "#4A5590", "#9C700E", "#7A3F5E"]
W, H = 1200, 630
im = Image.new("RGB", (W, H), "#FAFAF8")
d = ImageDraw.Draw(im)
big = ImageFont.truetype(str(F / "NotoSans-Bold.ttf"), 64)
mid = ImageFont.truetype(str(F / "NotoSans-Bold.ttf"), 28)
sm = ImageFont.truetype(str(F / "NotoSans-Bold.ttf"), 22)
d.text((64, 60), "Chart Story", font=big, fill="#0D130F")
d.text((64, 150), "Your numbers as animated", font=mid, fill="#59615B")
d.text((64, 188), "chart videos for reels,", font=mid, fill="#59615B")
d.text((64, 226), "Shorts and YouTube", font=mid, fill="#59615B")
d.rounded_rectangle((64, 520, 380, 572), 12, fill="#16653A")
d.text((84, 530), "Paste · Live data · MP4", font=sm, fill="#FFFFFF")
x0, x1, y = 520, 1130, 70
mx = top[0][0] or 1
d.text((x0, 30), f"GDP, {ex['periods'][-1]} (US$ bn)", font=sm, fill="#59615B")
for i, (v, n) in enumerate(top):
    bx = x0 + 190
    w = max(8, int((x1 - bx - 110) * v / mx))
    d.text((x0, y + 16), ("UK" if n == "United Kingdom" else "USA" if n == "United States" else n)[:15], font=sm, fill="#0D130F")
    d.rounded_rectangle((bx, y, bx + w, y + 62), 10, fill=COLS[i % len(COLS)])
    d.text((bx + w + 10, y + 16), f"{v:,.0f}", font=sm, fill="#0D130F")
    y += 84
d.text((x0, 590), "Source: World Bank, CC BY 4.0", font=ImageFont.truetype(str(F / "NotoSans-Bold.ttf"), 16), fill="#59615B")
im.save(HERE / "web/media/og.png", optimize=True)
print("og.png", (HERE / "web/media/og.png").stat().st_size)
