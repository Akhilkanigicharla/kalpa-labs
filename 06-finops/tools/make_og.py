"""Draws 06-finops/app/og.png (1200x630), the share card for /ledger-peaks/. Run: python3 06-finops/tools/make_og.py
White Kalpa look: near-white ground, deep-green accent, gold peak line, the small tree. Font: Liberation Sans (OFL-like
SIL licence, system font on the build machine); falls back to Pillow's default if it is missing. Numbers on the card
are labels, not claims (no savings figure)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "app" / "og.png"
BG, FG, MUTED, ACCENT, GOLD, RULE = "#FAFAF8", "#0D130F", "#59615B", "#16653A", "#A87C0A", "#E6E7E2"


def font(size, bold=False):
    for p in (f"/usr/share/fonts/truetype/liberation/LiberationSans-{'Bold' if bold else 'Regular'}.ttf",
              f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    im = Image.new("RGB", (1200, 630), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1200, 10], fill=ACCENT)
    d.text((72, 70), "Kalpa Labs · Ledger Peaks", font=font(30, True), fill=ACCENT)
    y = 140
    for line in ("Which customer is your", "AI bill really paying for?"):
        d.text((72, y), line, font=font(64, True), fill=FG)
        y += 78
    d.text((72, y + 20), "Cost per customer, feature and model from your own", font=font(30), fill=MUTED)
    d.text((72, y + 60), "usage exports. Runs in your browser; nothing is uploaded.", font=font(30), fill=MUTED)
    # chips
    x = 72
    for chip in ("OpenAI", "Anthropic", "Azure", "Bedrock", "Vertex AI", "OpenRouter", "LiteLLM"):
        w = d.textlength(chip, font=font(24)) + 32
        d.rounded_rectangle([x, 520, x + w, 566], radius=23, outline=RULE, width=2, fill="#FFFFFF")
        d.text((x + 16, 530), chip, font=font(24), fill=FG)
        x += w + 12
    # peak line + tree
    pts = [(860, 420), (920, 330), (965, 372), (1020, 262), (1070, 330), (1105, 300), (1150, 410)]
    d.line([(820, 440), (1170, 440)], fill=RULE, width=6)
    d.line(pts, fill=GOLD, width=8, joint="curve")
    for cx, cy in pts[1:-1]:
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=GOLD)
    d.line([(1000, 440), (1000, 404)], fill=ACCENT, width=8)
    d.ellipse([976, 356, 1024, 404], outline=ACCENT, width=8)
    im.save(OUT, optimize=True)
    print(f"{OUT.name}: {OUT.stat().st_size // 1000} KB")


if __name__ == "__main__":
    main()
