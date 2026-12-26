"""Kalpa book covers from listing.json (23 Dec 2026). No image model: shapes and type drawn by code, OFL fonts only.

eBook: 1600 x 2560 RGB JPEG (KDP's ideal 1.6:1). Paperback wrap: (2 x 6 in) + spine + 0.25 in bleed by 9.25 in, 300 dpi;
spine = pages x 0.002252 in on white paper (publishing.co.uk calculator; check against KDP's own cover template).
Run: python3 make_cover.py <book folder> [--pages N]
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

FONTS = ["/usr/share/fonts/opentype/inter/", "/usr/share/fonts/truetype/inter/"]


def font(name, size):
    for d in FONTS:
        if os.path.exists(os.path.join(d, name)):
            return ImageFont.truetype(os.path.join(d, name), size)
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if "Bold" in name else "DejaVuSans.ttf", size)


def wrap(d, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + [cur] if cur else lines


def gradient(img, top, bot):
    d = ImageDraw.Draw(img)
    for y in range(img.height):
        t = y / (img.height - 1)
        d.line([(0, y), (img.width, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return d


def motif(d, kind, box, color):
    """Simple shapes per book theme: 'cards' (stacked flashcards), 'shield' (shield and lock), 'bars' (bar chart)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if kind == "cards":
        for i in range(4):
            o = i * w * 0.06
            d.rounded_rectangle([x0 + o, y0 + o * 0.8, x0 + w * 0.7 + o, y0 + h * 0.6 + o * 0.8], radius=w * 0.03,
                                outline=color, width=max(4, int(w * 0.008)))
        cx, cy = x0 + w * 0.53, y0 + h * 0.52
        d.ellipse([cx - w * 0.07, cy - w * 0.07, cx + w * 0.07, cy + w * 0.07], outline=color, width=int(w * 0.01))
    elif kind == "shield":
        cx = x0 + w / 2
        pts = [(cx, y0), (x1 - w * 0.15, y0 + h * 0.18), (x1 - w * 0.2, y0 + h * 0.62), (cx, y1), (x0 + w * 0.2, y0 + h * 0.62), (x0 + w * 0.15, y0 + h * 0.18)]
        d.line(pts + [pts[0]], fill=color, width=max(6, int(w * 0.012)), joint="curve")
        d.rounded_rectangle([cx - w * 0.12, y0 + h * 0.42, cx + w * 0.12, y0 + h * 0.66], radius=12, outline=color, width=int(w * 0.01))
        d.arc([cx - w * 0.08, y0 + h * 0.3, cx + w * 0.08, y0 + h * 0.5], 180, 360, fill=color, width=int(w * 0.01))
    elif kind == "drone":
        cx, cy = x0 + w / 2, y0 + h / 2
        arm = min(w, h) * 0.30
        rad = min(w, h) * 0.14
        lw = max(5, int(w * 0.011))
        for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            rx, ry = cx + dx * arm, cy + dy * arm
            d.line([(cx, cy), (rx, ry)], fill=color, width=lw)
            d.ellipse([rx - rad, ry - rad, rx + rad, ry + rad], outline=color, width=lw)
            d.ellipse([rx - rad * 0.25, ry - rad * 0.25, rx + rad * 0.25, ry + rad * 0.25], fill=color)
        bw, bh = min(w, h) * 0.14, min(w, h) * 0.20
        d.rounded_rectangle([cx - bw, cy - bh, cx + bw, cy + bh], radius=max(8, int(bw * 0.35)), outline=color, width=lw)
    else:
        for i, v in enumerate([0.35, 0.55, 0.8, 0.5, 0.3]):
            bx = x0 + i * w / 5
            d.rectangle([bx + w * 0.03, y1 - h * v, bx + w / 5 - w * 0.03, y1], outline=color, width=int(w * 0.008))


def front(L, W, H):
    c = L["cover"]
    img = Image.new("RGB", (W, H))
    d = gradient(img, tuple(c["top"]), tuple(c["bottom"]))
    m = int(W * 0.08)
    d.text((m, int(H * 0.06)), c["label"].upper(), font=font("Inter-SemiBold.otf", int(W * 0.033)), fill=tuple(c["accent"]))
    d.rectangle([m, int(H * 0.1), m + int(W * 0.14), int(H * 0.1) + 8], fill=tuple(c["accent"]))
    tf = font("InterDisplay-Bold.otf", int(W * 0.105))
    y = int(H * 0.14)
    for line in wrap(d, L["title"], tf, W - 2 * m):
        d.text((m, y), line, font=tf, fill=(255, 255, 255)); y += int(tf.size * 1.12)
    sf = font("Inter-Regular.otf", int(W * 0.036))
    y += int(H * 0.015)
    for line in wrap(d, c.get("short_subtitle", L["subtitle"]), sf, W - 2 * m)[:5]:
        d.text((m, y), line, font=sf, fill=(225, 232, 245)); y += int(sf.size * 1.35)
    motif(d, c.get("motif", "bars"), (m + W * 0.1, max(y + H * 0.04, H * 0.5), W - m - W * 0.1, H * 0.84), tuple(c["accent"]))
    af = font("Inter-SemiBold.otf", int(W * 0.04))
    d.text((m, int(H * 0.9)), L.get("author", "Kalpa Labs"), font=af, fill=(255, 255, 255))
    return img


def ebook(L, out):
    front(L, 1600, 2560).save(out, "JPEG", quality=92, dpi=(300, 300))


def paperback(L, pages, out, dpi=300):
    spine_in = pages * 0.002252
    W, H = int((2 * 6 + spine_in + 0.25) * dpi), int(9.25 * dpi)
    fw = int(6.125 * dpi)  # front panel incl. outer bleed
    img = Image.new("RGB", (W, H))
    d = gradient(img, tuple(L["cover"]["top"]), tuple(L["cover"]["bottom"]))
    img.paste(front(L, fw, H), (W - fw, 0))
    back_w = int(6.125 * dpi)
    bf = font("Inter-Regular.otf", int(0.15 * dpi))
    y = int(0.9 * dpi)
    for para in L["back_cover"].split("\n\n"):
        for line in wrap(d, para, bf, back_w - int(1.2 * dpi)):
            d.text((int(0.6 * dpi), y), line, font=bf, fill=(240, 244, 250)); y += int(bf.size * 1.4)
        y += int(bf.size * 0.8)
    d.rectangle([int(back_w - 2.2 * dpi), H - int(1.6 * dpi), int(back_w - 0.25 * dpi), H - int(0.45 * dpi)], fill=(255, 255, 255))  # barcode box
    if pages >= 80:  # KDP: spine text only from 80 pages (check template)
        sf = font("Inter-SemiBold.otf", int(min(spine_in * dpi * 0.5, 0.18 * dpi)))
        txt = f"{L['title']}   ·   {L.get('author', 'Kalpa Labs')}"
        tw = int(d.textlength(txt, font=sf)) + 20
        layer = Image.new("RGBA", (tw, sf.size + 20), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((10, 5), txt, font=sf, fill=(255, 255, 255))
        layer = layer.rotate(-90, expand=True)
        img.paste(layer, (back_w + int((spine_in * dpi - layer.width) / 2), int((H - layer.height) / 2)), layer)
    img.save(out, "PDF", resolution=dpi)
    return spine_in


if __name__ == "__main__":
    book = sys.argv[1]
    L = json.load(open(os.path.join(book, "listing.json"), encoding="utf-8"))
    ebook(L, os.path.join(book, "cover.jpg"))
    if "--pages" in sys.argv:
        n = int(sys.argv[sys.argv.index("--pages") + 1])
        print(f"spine {paperback(L, n, os.path.join(book, 'cover-paperback.pdf')):.3f} in for {n} pages")
