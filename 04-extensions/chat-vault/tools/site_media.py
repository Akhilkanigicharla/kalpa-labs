"""Makes the SearchMyAIChats page images from the e2e screenshots (branch shots/chat-vault):
og.png (1200x630 share card) and two WebP screenshots. Run with the screenshot folder as the first argument:
  python3 04-extensions/chat-vault/tools/site_media.py /path/to/shots"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

shots = Path(sys.argv[1])
repo = Path(__file__).resolve().parents[3]
out = repo / "00-hq/site/chat-vault/media"
out.mkdir(parents=True, exist_ok=True)
fonts = repo / "00-hq/site/fonts"

desk = Image.open(shots / "query-1280-light.png").convert("RGB")
desk.resize((960, 645), Image.LANCZOS).save(out / "vault-search.webp", quality=82, method=6)
phone = Image.open(shots / "search-390-dark.png").convert("RGB").crop((0, 0, 390, 844))
phone.save(out / "vault-phone-dark.webp", quality=82, method=6)

og = Image.new("RGB", (1200, 630), "#1D3A25")
d = ImageDraw.Draw(og)
title = ImageFont.truetype(str(fonts / "rozha-one-latin-400-normal.woff"), 68)
body = ImageFont.truetype(str(fonts / "anek-latin-latin-600-normal.woff"), 32)
d.text((64, 70), "SearchMyAIChats", font=title, fill="#F4EEDC")
for i, line in enumerate(["Every AI chat you've had,", "searchable in one place.", "Private: it stays on your computer."]):
    d.text((64, 190 + i * 48), line, font=body, fill="#F4EEDC" if i < 2 else "#E8B64A")
shot = desk.crop((220, 66, 1200, 320)).resize((560, 145), Image.LANCZOS)
og.paste(shot, (600, 420))
d.rounded_rectangle([598, 418, 1162, 567], radius=10, outline="#E8B64A", width=3)
d.text((64, 540), "Kalpa Labs", font=body, fill="#8FCB8C")
og.save(out / "og.png", optimize=True)
print("written to", out)
