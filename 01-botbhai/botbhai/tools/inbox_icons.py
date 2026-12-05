#!/usr/bin/env python3
"""A286: home-screen icons for the BotBhai Inbox PWA. Original shapes only (chat bubble + unread dot) in Kalpavruksha tokens.
  python3 tools/inbox_icons.py   → web/icons/inbox-{192,512}.png + inbox-maskable-512.png + apple-touch-icon (180)
Maskable icon keeps the art inside the central 80% safe zone (W3C manifest spec)."""
import pathlib
from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parent.parent / "web" / "icons"
HERO, CREAM, GOLD, GREEN = (29, 58, 37), (244, 238, 220), (195, 142, 18), (47, 106, 58)


def draw(size, safe):  # safe = share of the square the art may use
    k = 4; S = size * k; im = Image.new("RGB", (S, S), HERO); d = ImageDraw.Draw(im)
    a = S * safe; o = (S - a) / 2
    x0, y0, x1, y1 = o + a * .08, o + a * .14, o + a * .92, o + a * .74  # bubble
    d.rounded_rectangle((x0, y0, x1, y1), radius=a * .16, fill=CREAM)
    d.polygon([(x0 + a * .18, y1 - 2), (x0 + a * .14, o + a * .92), (x0 + a * .40, y1 - 2)], fill=CREAM)  # tail
    for i in range(3):  # three "typing" dots
        cx, cy, r = x0 + a * (.2 + .22 * i), (y0 + y1) / 2, a * .065
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GREEN)
    r = a * .13; cx, cy = x1 - a * .02, y0 + a * .02  # unread dot
    d.ellipse((cx - r - a * .03, cy - r - a * .03, cx + r + a * .03, cy + r + a * .03), fill=HERO)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD)
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, size, safe in (("inbox-192.png", 192, .86), ("inbox-512.png", 512, .86), ("inbox-maskable-512.png", 512, .7), ("apple-touch-icon.png", 180, .8)):
        draw(size, safe).save(OUT / name, optimize=True)
    print("icons →", OUT)
