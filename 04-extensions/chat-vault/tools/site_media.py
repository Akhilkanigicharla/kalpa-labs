"""Makes the SearchMyAIChats product-page images (00-hq/site/chat-vault/media/) from light screenshots of the real vault page.
Light only (Akhil, 23 Dec 2026: white, professional, no dark pages). Run with the screenshot folder as the first argument:
  python3 04-extensions/chat-vault/tools/site_media.py /path/to/shots
The folder needs landing-search-960.png (960x640 at 2x), landing-phone-390.png (390x844 at 2x) and import-full-1280.png
(the Import screen, 1280 wide). They come from the built vault page with sample chats (rebuild pass 24 Dec 2026).
Writes: search.webp, phone.webp, sync.webp and og.png (1200x630 share card, under 300 KB)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

shots = Path(sys.argv[1])
repo = Path(__file__).resolve().parents[3]
out = repo / "00-hq/site/chat-vault/media"
out.mkdir(parents=True, exist_ok=True)
plex = repo / "00-hq/site/kui/IBMPlexSans-latin.woff2"
ACCENT, INK, MUTED, RULE = "#1E4FD8", "#0D130F", "#59615B", "#E6E7E2"

desk = Image.open(shots / "landing-search-960.png").convert("RGB")       # 1920x1280
desk.resize((1440, 960), Image.LANCZOS).save(out / "search.webp", quality=80, method=6)
phone = Image.open(shots / "landing-phone-390.png").convert("RGB")       # 780x1688
phone.crop((0, 0, 780, 1120)).resize((585, 840), Image.LANCZOS).save(out / "phone.webp", quality=80, method=6)
imp = Image.open(shots / "import-full-1280.png").convert("RGB")
imp.crop((248, 652, 1192, 1000)).save(out / "sync.webp", quality=82, method=6)  # the "Sync from your account (optional)" card, its three switches (off)


def font(size, weight):
    f = ImageFont.truetype(str(plex), size)
    f.set_variation_by_name(weight)
    return f


og = Image.new("RGB", (1200, 630), "#FFFFFF")
d = ImageDraw.Draw(og)
d.rectangle([0, 0, 1200, 8], fill=ACCENT)
d.text((64, 72), "SearchMyAIChats", font=font(64, b"SemiBold"), fill=INK)
for i, line in enumerate(["Search all your AI chats in one place.", "By words, or by what they meant.", "Free. Your chats stay in your browser."]):
    d.text((64, 176 + i * 50), line, font=font(34, b"Regular"), fill=INK if i < 2 else ACCENT)
card = desk.crop((480, 140, 1890, 830)).resize((564, 276), Image.LANCZOS)
og.paste(card, (580, 318))
d.rounded_rectangle([578, 316, 1146, 596], radius=12, outline=RULE, width=2)
d.text((64, 548), "Kalpa Labs", font=font(28, b"Medium"), fill=MUTED)
og.save(out / "og.png", optimize=True)
for f in ("search.webp", "phone.webp", "sync.webp", "og.png"):
    print(f, (out / f).stat().st_size // 1000, "KB")
