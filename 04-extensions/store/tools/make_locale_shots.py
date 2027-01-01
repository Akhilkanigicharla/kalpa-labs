"""White store screenshots with a caption panel per language (23 Dec 2026).

Each 1280x800 PNG = a white canvas, the brand line, the caption (headline + one line) in that language from
listing-i18n/<date>/<locale>.md, and the REAL extension screen cut from store/screenshot-N-*-light.png (made from the
built extension by `npm run test:store`). Nothing in the app picture is drawn or changed; it is only cropped,
rounded and given a shadow.
Fonts (not committed): Inter (OFL), IPAPGothic (IPA Font License) for Japanese, Noto Sans Devanagari (OFL, npm
@fontsource/noto-sans-devanagari@5) for Hindi. Override paths with FONT_INTER_DIR, FONT_JA, FONT_DEVA.
Run: python3 -I 04-extensions/store/tools/make_locale_shots.py [date]
"""
import os, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_listing_i18n import LOCALES, captions, sections  # noqa: E402

STORE = Path(__file__).resolve().parent.parent
ICON = STORE.parent / "src/public/icon/128.png"
INTER = Path(os.environ.get("FONT_INTER_DIR", "/usr/share/fonts/opentype/inter"))
FONT_JA = os.environ.get("FONT_JA", "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf")
FONT_DEVA = os.environ.get("FONT_DEVA", "/tmp/fontpkg/node_modules/@fontsource/noto-sans-devanagari/files/noto-sans-devanagari-devanagari-{w}-normal.woff")
W, H = 1280, 800
INK, MUTED, PLUM, STAGE = (28, 27, 31), (85, 80, 90), (122, 63, 94), (246, 244, 248)
# (source file, crop box of the real app screen inside it)
SHOTS = [("screenshot-1-save-light.png", (874, 50, 1217, 751)), ("screenshot-2-proof-light.png", (616, 70, 1217, 731)),
         ("screenshot-3-import-light.png", (616, 231, 1217, 568)), ("screenshot-4-notes-light.png", (616, 70, 1217, 731)),
         ("screenshot-5-private-light.png", (616, 70, 1217, 731))]
NAMES = ["save", "auto", "import", "notes", "private"]
DEVA = re.compile(r"[\u0900-\u097F\u200c\u200d]")


def font(loc: str, weight: str, size: int):
    """Main font for a locale + the Devanagari font for Hindi runs (None elsewhere)."""
    if loc == "ja":
        return ImageFont.truetype(FONT_JA, size, layout_engine=ImageFont.Layout.RAQM), None
    main = ImageFont.truetype(str(INTER / f"Inter-{weight}.otf"), size, layout_engine=ImageFont.Layout.RAQM)
    w = {"Bold": 700, "SemiBold": 600}.get(weight, 400)
    deva = ImageFont.truetype(FONT_DEVA.format(w=w), int(size * 1.08), layout_engine=ImageFont.Layout.RAQM) if loc == "hi" else None
    return main, deva


def runs(text: str, deva):
    """Split text into (piece, is_devanagari) runs; spaces stay with the run they sit in."""
    if not deva:
        return [(text, False)]
    out = []
    for ch in text:
        d = bool(DEVA.match(ch)) or (ch == " " and out and out[-1][1])
        if out and out[-1][1] == d:
            out[-1] = (out[-1][0] + ch, d)
        else:
            out.append((ch, d))
    return out


def width(text, fonts) -> float:
    main, deva = fonts
    return sum((deva if d else main).getlength(p) for p, d in runs(text, deva))


def ja_break_ok(a: str, b: str) -> bool:
    kata = lambda c: "\u30a0" <= c <= "\u30ff"
    return b not in "。、）ーァィゥェォッャュョ" and not (kata(a) and kata(b)) and not (a.isascii() and b.isascii())


def wrap(text: str, fonts, maxw: int, loc: str) -> list:
    if loc == "ja":   # no spaces: break between characters, never before 。、ー or small kana, never inside a katakana word
        lines, cur = [], ""
        for ch in text:
            cur += ch
            if width(cur, fonts) > maxw:
                cut = next((i for i in range(len(cur) - 1, 0, -1) if ja_break_ok(cur[i - 1], cur[i])), len(cur) - 1)
                lines.append(cur[:cut]); cur = cur[cut:]
        return lines + [cur]
    lines, cur = [], ""
    for w in text.split(" "):
        test = f"{cur} {w}".strip()
        if cur and width(test, fonts) > maxw:
            lines.append(cur); cur = w
        else:
            cur = test
    return lines + [cur]


def draw_line(draw, x, y, text, fonts, fill, bold=False):
    main, deva = fonts
    for piece, d in runs(text, deva):
        f = deva if d else main
        draw.text((x, y + (-0.12 * f.size if d else 0)), piece, font=f, fill=fill, stroke_width=1 if bold else 0, stroke_fill=fill)
        x += f.getlength(piece)


def text_block(loc: str, head: str, sub: str, maxw: int):
    """Pick the biggest headline size (56 down to 36) that fits in 4 lines."""
    for size in range(56, 34, -2):
        hf = font(loc, "Bold", size)
        hl = wrap(head, hf, maxw, loc)
        if len(hl) <= 4:
            break
    sf = font(loc, "Regular", 24)
    return hf, hl, sf, wrap(sub, sf, maxw, loc)


def app_card(src: Path, box) -> Image.Image:
    shot = Image.open(src).convert("RGB").crop(box)
    scale = min(1.0, 552 / shot.width, 672 / shot.height)
    if scale < 1:
        shot = shot.resize((round(shot.width * scale), round(shot.height * scale)), Image.LANCZOS)
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shot.width - 1, shot.height - 1), 16, fill=255)
    card = Image.new("RGBA", shot.size); card.paste(shot, (0, 0), mask)
    return card


def compose(loc: str, n: int, head: str, sub: str) -> Image.Image:
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    # right: a soft grey stage with the real app screen on it
    d.rounded_rectangle((640, 40, 1240, 760), 28, fill=STAGE)
    card = app_card(STORE / SHOTS[n][0], SHOTS[n][1])
    cx, cy = 640 + (600 - card.width) // 2, 40 + (720 - card.height) // 2
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((cx, cy + 10, cx + card.width, cy + card.height + 10), 16, fill=70)
    img.paste((60, 40, 60), (0, 0), shadow.filter(ImageFilter.GaussianBlur(18)))
    img.paste(card, (cx, cy), card)
    # left: brand line, headline, one sub line, vertically centred
    hf, hl, sf, sl = text_block(loc, head, sub, 500)
    lh, sh = round(hf[0].size * 1.22), round(sf[0].size * 1.45)
    total = 64 + 36 + lh * len(hl) + 24 + sh * len(sl)
    y = (H - total) // 2
    icon = Image.open(ICON).convert("RGBA").resize((56, 56), Image.LANCZOS)
    img.paste(icon, (72, y), icon)
    draw_line(d, 140, y + 12, "Tab Lifeboat", font("en", "SemiBold", 28), PLUM)
    y += 64 + 36
    for line in hl:
        draw_line(d, 72, y, line, hf, INK, bold=(loc == "ja")); y += lh
    y += 24
    for line in sl:
        draw_line(d, 72, y, line, sf, MUTED); y += sh
    return img


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-12-23"
    out = STORE / f"screenshots-{day}"
    for loc in LOCALES:
        caps = captions(sections((STORE / "listing-i18n" / day / f"{loc}.md").read_text(encoding="utf-8"))["Screenshot captions"])
        (out / loc).mkdir(parents=True, exist_ok=True)
        for n, (head, sub) in enumerate(caps):
            compose(loc, n, head, sub).save(out / loc / f"screenshot-{n + 1}-{NAMES[n]}.png", optimize=True)
    print(f"wrote {len(LOCALES) * 5} screenshots to {out}")
