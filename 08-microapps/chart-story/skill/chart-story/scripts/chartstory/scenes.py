"""Frame drawing for Chart Story: bar race, line, compare and card scenes on a paper or night background."""
import math
import random
import zlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .fmt import fmt, nice_step
from .text import draw_text, measure, wrap

STYLES = {
    "paper": {"bg": (243, 236, 222), "ink": (38, 34, 30), "muted": (122, 112, 98), "grid": (214, 205, 188),
              "accent": (190, 58, 38), "accent2": (40, 74, 132), "accent3": (196, 146, 40), "dim": (196, 188, 174),
              "panel": (252, 248, 240), "sub_bg": (20, 18, 16, 200), "sub_fg": (250, 246, 238)},
    "night": {"bg": (22, 26, 34), "ink": (236, 232, 222), "muted": (150, 156, 168), "grid": (52, 60, 74),
              "accent": (232, 96, 70), "accent2": (102, 156, 232), "accent3": (232, 188, 82), "dim": (74, 82, 96),
              "panel": (34, 40, 52), "sub_bg": (6, 8, 12, 210), "sub_fg": (244, 240, 230)},
}
# Steady, print-like colours (vermilion, indigo, ochre, teal, plum, olive, rust, slate...), readable on both backgrounds.
PALETTE = [(190, 58, 38), (40, 74, 132), (196, 146, 40), (32, 122, 118), (120, 62, 120), (110, 124, 46),
           (168, 92, 44), (72, 98, 118), (176, 70, 100), (58, 128, 74), (142, 110, 70), (88, 76, 150)]
NIGHT_LIFT = 1.28
SS = 2  # supersampling for lines and dots


def ease_io(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = min(1.0, max(0.0, x))
    c = 1.4
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, f):
    return a + (b - a) * f


def texture(W, H, style, seed=11):
    """Paper grain and a soft vignette, applied by multiply. Night gets a lighter grain."""
    random.seed(seed)
    noise = Image.effect_noise((W // 2, H // 2), 22).resize((W, H), Image.BILINEAR)
    k = 0.14 if style == "paper" else 0.08
    grain = noise.point(lambda v: int(240 + (v - 128) * k))
    depth = 60 if style == "paper" else 28
    vig = Image.radial_gradient("L").resize((W, H), Image.BILINEAR).point(lambda v: int(255 - (v / 255) ** 2 * depth))
    return ImageChops.multiply(grain.convert("RGB"), vig.convert("RGB")).filter(ImageFilter.GaussianBlur(0.6))


def series_color(story, style, name, colors=None):
    st = STYLES[style]
    c = (colors or {}).get(name)
    if c:
        if c in ("accent", "accent2", "accent3"):
            return st[c]
        if c == "muted":
            return st["dim"]
        return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    names = story.get("_names") or []
    i = names.index(name) if name in names else zlib.crc32(name.encode()) % len(PALETTE)
    rgb = PALETTE[i % len(PALETTE)]
    if style == "night":
        rgb = tuple(min(255, int(v * NIGHT_LIFT + 18)) for v in rgb)
    return rgb


def luminance(rgb):
    r, g, b = (c / 255 for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def balanced_chunks(words, size, max_w):
    """Fewest even chunks that each fit in two lines (no lonely last word)."""
    n = 1
    while n < len(words):
        per = math.ceil(len(words) / n)
        chunks = [list(range(i, min(i + per, len(words)))) for i in range(0, len(words), per)]
        if all(len(wrap(" ".join(words[j] for j in c), "sans-bold", size, max_w)) <= 2 for c in chunks):
            return chunks
        n += 1
    return [[i] for i in range(len(words))]


def fit_size(text, face, size, max_w, min_size):
    while size > min_size and measure(text, face, size)[0] > max_w:
        size -= 1
    return size


class Scene:
    def __init__(self, story, scene, index, W, H):
        self.story, self.sc, self.idx = story, scene, index
        self.W, self.H = W, H
        self.u = min(W, H) / 1080.0
        self.tall = H > W
        self.style = story["style"]
        self.st = STYLES[self.style]
        self.unit = scene.get("unit") or {}
        top = 0.075 if self.tall else 0.06
        self.head_y = H * top
        self.sub_top = H * (0.78 if self.tall else 0.80)  # subtitles live below this line
        self.chart = (W * 0.07, H * (0.2 if self.tall else 0.22), W * 0.93,
                      self.sub_top - (40 * self.u) if scene.get("subtitle") else H * 0.88)

    # ---- shared parts
    def background(self):
        return Image.new("RGB", (self.W, self.H), self.st["bg"])

    def header(self, d, t):
        title = self.sc.get("title") or (self.story.get("title") if self.idx == 0 else None)
        if not title:
            return
        a = ease_out(t / 0.5)
        u, W = self.u, self.W
        size = fit_size(title, "serif-bold", 64 * u, W * 0.86, 34 * u)
        lines = wrap(title, "serif-bold", size, W * 0.86)[:2]
        y = self.head_y + size
        col = self._fade(self.st["ink"], a)
        for ln in lines:
            draw_text(d, (W / 2, y), ln, "serif-bold", size, col, anchor="ms")
            y += size * 1.18
        if self.sc.get("small") and self.sc["type"] != "card":
            draw_text(d, (W / 2, y + 6 * u), self.sc["small"], "serif-italic", 32 * u, self._fade(self.st["muted"], a),
                      anchor="ms")

    def footer(self, d):
        credit = self.story.get("credit")
        if credit:
            u = self.u
            size = fit_size(credit, "serif-italic", 24 * u, self.W * 0.9, 14 * u)
            draw_text(d, (self.W / 2, self.H - 34 * u), credit, "serif-italic", size, self.st["muted"], anchor="ms")

    def _fade(self, rgb, a):
        bg = self.st["bg"]
        return tuple(int(lerp(bg[i], rgb[i], a)) for i in range(3))

    def subtitle(self, img, t):
        text = self.sc.get("subtitle") or ""
        words = text.split()
        if not words:
            return img
        u, W = self.u, self.W
        size = 46 * u
        dur = self.sc["duration"]
        t0, t1 = 0.2, max(0.5, dur - 0.3)
        weights = [len(w) + 3 for w in words]
        tot, acc, starts = sum(weights), 0, []
        for wt in weights:
            starts.append(t0 + (t1 - t0) * acc / tot)
            acc += wt
        spoken = max([i for i, s in enumerate(starts) if s <= t] or [-1])
        if spoken < 0:
            return img
        chunks = balanced_chunks(words, size, W * 0.82)
        chunk = next((c for c in chunks if spoken in c), chunks[-1])
        lines, line = [], []
        for i in chunk:
            trial = line + [i]
            if line and measure(" ".join(words[j] for j in trial), "sans-bold", size)[0] > W * 0.82:
                lines.append(line)
                line = [i]
            else:
                line = trial
        lines.append(line)
        lh = size * 1.32
        block_h = lh * len(lines) + 28 * u
        base_y = (self.sub_top + self.H - 60 * u) / 2
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov, "RGBA")
        widest = max(measure(" ".join(words[j] for j in ln), "sans-bold", size)[0] for ln in lines)
        bx0, bx1 = (W - widest) / 2 - 26 * u, (W + widest) / 2 + 26 * u
        by0 = base_y - block_h / 2
        d.rounded_rectangle([bx0, by0, bx1, by0 + block_h], radius=18 * u, fill=self.st["sub_bg"])
        space = measure(" ", "sans-bold", size)[0]
        y = by0 + 14 * u + size
        for ln in lines:
            lw = measure(" ".join(words[j] for j in ln), "sans-bold", size)[0]
            x = (W - lw) / 2
            for j in ln:
                col = self.st["accent3"] if j == spoken else (self.st["sub_fg"] if j < spoken else (200, 196, 188))
                w = draw_text(d, (x, y), words[j], "sans-bold", size, col)[0]
                x += w + space
            y += lh
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    def frame(self, t):
        img = self.background()
        d = ImageDraw.Draw(img, "RGBA")
        self.header(d, t)
        img = self.body(img, d, t)
        d = ImageDraw.Draw(img, "RGBA")
        self.footer(d)
        return self.subtitle(img, t)

    def body(self, img, d, t):
        return img

    # timing: a short lead-in, the data move, then a hold on the last value
    def progress(self, t):
        dur = self.sc["duration"]
        lead = min(0.6, dur * 0.08)
        hold = self.sc.get("hold", min(1.6, dur * 0.18))
        return min(1.0, max(0.0, (t - lead) / max(0.3, dur - lead - hold)))


class Race(Scene):
    """Bar chart race: bars slide to their rank as values grow between periods."""
    SWAP = 0.35

    def __init__(self, *a):
        super().__init__(*a)
        sc = self.sc
        self.names = list(sc["series"])
        self.vals = [sc["series"][n] for n in self.names]
        self.P = len(sc["periods"])
        self.top = min(sc["top"], len(self.names))
        hl = set(sc.get("highlight") or [])
        self.colors = [series_color(self.story, self.style, n, sc.get("colors")) if (not hl or n in hl)
                       else self.st["dim"] for n in self.names]
        self.fixed_max = max(max(v) for v in self.vals) if sc.get("fixed_scale") else None

    def values(self, t):
        f = self.progress(t) * (self.P - 1)
        p0 = min(self.P - 2, int(f)) if self.P > 1 else 0
        frac = f - p0
        return [lerp(v[p0], v[min(p0 + 1, self.P - 1)], frac) for v in self.vals], p0, frac

    def ranks_at(self, t):
        vals = self.values(t)[0]
        order = sorted(range(len(vals)), key=lambda i: (-vals[i], i))
        r = [0] * len(vals)
        for k, i in enumerate(order):
            r[i] = k
        return r

    def at(self, t):
        """Values move smoothly between periods; a bar slides to its new rank over SWAP seconds once it passes another."""
        vals, p0, frac = self.values(t)
        k = 8
        samples = [self.ranks_at(t - self.SWAP * j / (k - 1)) for j in range(k)]
        w = [ease_io(1 - j / (k - 1)) + 0.05 for j in range(k)]
        pos = [sum(w[j] * samples[j][i] for j in range(k)) / sum(w) for i in range(len(vals))]
        period = self.sc["periods"][p0 + (1 if frac >= 0.5 else 0)]
        return vals, pos, period

    def body(self, img, d, t):
        u, W = self.u, self.W
        x0, y0, x1, y1 = self.chart
        vals, pos, period = self.at(t)
        n = self.top
        slot = (y1 - y0 - 40 * u) / n
        bar_h = min(slot * 0.74, 96 * u)
        label_w = min((x1 - x0) * (0.28 if self.tall else 0.2),
                      max(measure(nm, "sans-bold", min(34 * u, bar_h * 0.62))[0] for nm in self.names) + 4 * u)
        bx0 = x0 + label_w + 14 * u
        shown = [i for i in range(len(vals)) if pos[i] < n - 0.001]
        vmax = self.fixed_max or max([vals[i] for i in shown] + [1e-9])
        value_w = measure(fmt(vmax, self.unit), "sans-bold", min(32 * u, bar_h * 0.58))[0] + 24 * u
        span_w = x1 - bx0 - value_w
        # an average or median line (its label takes the tick row, so ticks under it step aside)
        mark = None
        mk = self.sc.get("_marker")
        if mk and shown:
            tv = sorted(vals[i] for i in shown)
            h = len(tv) // 2
            mv = sum(tv) / len(tv) if mk["kind"] == "mean" else (tv[h] if len(tv) % 2 else (tv[h - 1] + tv[h]) / 2)
            mx = bx0 + span_w * mv / vmax
            mtxt = f"{mk['label']} {fmt(mv, self.unit)}"
            mw = measure(mtxt, "sans-bold", 22 * u)[0]
            ml = min(max(mx - mw / 2, x0), x1 - mw)
            mark = (mx, mtxt, ml, ml + mw)
        # ticks along the top, scaled smoothly with the biggest bar
        step = nice_step(vmax, 3)
        gy0, gy1 = y0, y0 + n * slot + 20 * u
        v, last_r = step, -1e9
        while v <= vmax * 1.001:
            x = bx0 + span_w * v / vmax
            d.line([(x, gy0 + 34 * u), (x, gy1)], fill=self.st["grid"], width=max(1, int(2 * u)))
            tick = fmt(v, self.unit)
            tw = measure(tick, "sans-bold", 22 * u)[0]
            clear = not mark or x + tw / 2 < mark[2] - 12 * u or x - tw / 2 > mark[3] + 12 * u
            if clear and x - tw / 2 > last_r + 12 * u:
                draw_text(d, (x, gy0 + 22 * u), tick, "sans-bold", 22 * u, self.st["muted"], anchor="ms")
                last_r = x + tw / 2
            v += step
        d.line([(bx0, gy0 + 34 * u), (bx0, gy1)], fill=self.st["ink"], width=max(1, int(3 * u)))
        # big period label in the empty corner
        psize = (150 if self.tall else 130) * u
        draw_text(d, (x1, gy1 - 18 * u), period, "serif-bold", psize, (*self.st["grid"], 255), anchor="rs")
        if self.sc.get("summary"):  # running total of every series, under-stated so the bars stay the story
            ttxt = f"{self.sc['summary']} {fmt(sum(vals), self.unit)}"
            tsize = fit_size(ttxt, "sans-bold", 30 * u, (x1 - x0) * 0.9, 18 * u)
            draw_text(d, (x1, gy1 + 30 * u), ttxt, "sans-bold", tsize, self.st["muted"], anchor="rs")
        top_pad = 44 * u
        for i in sorted(shown, key=lambda i: -pos[i]):
            y = y0 + top_pad + pos[i] * slot
            a = 1.0 if pos[i] <= n - 1 else max(0.0, n - pos[i])
            w = max(2 * u, span_w * vals[i] / vmax)
            col = self.colors[i]
            fill = (*col, int(255 * a))
            d.rounded_rectangle([bx0, y, bx0 + w, y + bar_h], radius=min(10 * u, bar_h / 3), fill=fill)
            name = self.names[i]
            size = fit_size(name, "sans-bold", min(34 * u, bar_h * 0.62), label_w, 16 * u)
            ink = (*self.st["ink"], int(255 * a))
            draw_text(d, (bx0 - 14 * u, y + bar_h / 2), name, "sans-bold", size, ink, anchor="rm")
            vtxt = fmt(vals[i], self.unit)
            vsize = min(32 * u, bar_h * 0.58)
            draw_text(d, (bx0 + w + 12 * u, y + bar_h / 2), vtxt, "sans-bold", vsize, ink, anchor="lm")
        if mark:
            mx, mtxt, ml, mr = mark
            yy, dash = gy0 + 34 * u, 14 * u
            while yy < gy1:
                d.line([(mx, yy), (mx, min(gy1, yy + dash))], fill=(*self.st["ink"], 210), width=max(2, int(3 * u)))
                yy += dash * 1.8
            draw_text(d, ((ml + mr) / 2, gy0 + 22 * u), mtxt, "sans-bold", 22 * u, self.st["ink"], anchor="ms")
        return img



class Line(Scene):
    """Lines draw from left to right; each one carries its latest value at the tip."""

    def body(self, img, d, t):
        u, W = self.u, self.W
        sc = self.sc
        x0, y0, x1, y1 = self.chart
        names = list(sc["series"])
        P = len(sc["periods"])
        f = self.progress(t) * (P - 1)
        sample = fmt(max(v for n in names for v in sc["series"][n]), self.unit)
        lab_w = max(measure(nm, "sans-bold", 30 * u)[0] for nm in names)
        lab_w = max(lab_w, measure(sample, "sans-bold", 28 * u)[0]) + 30 * u
        ylab = measure(sample, "sans-bold", 22 * u)[0] + 20 * u
        px0, px1 = x0 + ylab, x1 - lab_w
        py0, py1 = y0 + 30 * u, y1 - 50 * u
        allv = [v for n in names for v in sc["series"][n]]
        lo = 0.0 if sc.get("zero", True) or min(allv) >= 0 and min(allv) < max(allv) * 0.35 else min(allv)
        hi = max(allv)
        step = nice_step(hi - lo, 4)
        lo = math.floor(lo / step) * step
        hi = math.ceil(hi / step) * step
        if hi <= lo:
            hi = lo + step

        def X(i):
            return px0 + (px1 - px0) * i / (P - 1)

        def Y(v):
            return py1 - (py1 - py0) * (v - lo) / (hi - lo)

        v = lo
        while v <= hi + step * 0.01:
            y = Y(v)
            d.line([(px0, y), (px1, y)], fill=self.st["grid"], width=max(1, int(2 * u)))
            draw_text(d, (px0 - 12 * u, y), fmt(v, self.unit), "sans-bold", 22 * u, self.st["muted"], anchor="rm")
            v += step
        most = 6 if self.tall else 10
        every = next((e for e in (1, 2, 5, 10, 20, 25, 50, 100) if P / e <= most), math.ceil(P / most))
        for i in range(0, P, every):
            draw_text(d, (X(i), py1 + 36 * u), sc["periods"][i], "sans-bold", 24 * u, self.st["muted"], anchor="ms")
        # lines at 2x for smooth edges
        hl = set(sc.get("highlight") or [])
        ov = Image.new("RGBA", (self.W * SS, self.H * SS), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov, "RGBA")
        tips = []
        for name in sorted(names, key=lambda n: n in hl):
            vals = sc["series"][name]
            col = series_color(self.story, self.style, name, sc.get("colors")) if (not hl or name in hl) else self.st["dim"]
            k = int(f)
            pts = [(X(i), Y(vals[i])) for i in range(k + 1)]
            if k < P - 1:
                fr = f - k
                pts.append((lerp(X(k), X(k + 1), fr), Y(lerp(vals[k], vals[k + 1], fr))))
            width = (7 if (not hl or name in hl) else 5) * u * SS
            if len(pts) > 1:
                od.line([(x * SS, y * SS) for x, y in pts], fill=col, width=int(width), joint="curve")
            tx, ty = pts[-1]
            r = 9 * u * SS
            od.ellipse([tx * SS - r, ty * SS - r, tx * SS + r, ty * SS + r], fill=col)
            cur = lerp(vals[min(k, P - 1)], vals[min(k + 1, P - 1)], f - k) if k < P - 1 else vals[-1]
            tips.append([ty, tx, name, fmt(cur, self.unit), col])
        img = Image.alpha_composite(img.convert("RGBA"), ov.resize((self.W, self.H), Image.LANCZOS)).convert("RGB")
        d = ImageDraw.Draw(img, "RGBA")
        # tip labels: keep them apart vertically
        gap = 66 * u
        tips.sort()
        for j in range(1, len(tips)):
            if tips[j][0] - tips[j - 1][0] < gap:
                tips[j][0] = tips[j - 1][0] + gap
        for ty, tx, name, val, col in tips:
            draw_text(d, (tx + 18 * u, ty - 6 * u), name, "sans-bold", 30 * u, col)
            draw_text(d, (tx + 18 * u, ty + 28 * u), val, "sans-bold", 28 * u, self.st["ink"])
        # the current period, faint, top right of the plot
        period = sc["periods"][min(P - 1, int(round(f)))]
        draw_text(d, (px0 + 16 * u, py0 + 70 * u), period, "serif-bold", 90 * u, (*self.st["grid"], 255), anchor="ls")
        return img


class Compare(Scene):
    """2-5 columns rise one after another, numbers counting up."""

    def body(self, img, d, t):
        u = self.u
        sc = self.sc
        items = sc["items"]
        x0, y0, x1, y1 = self.chart
        n = len(items)
        vmax = max(it["value"] for it in items) or 1
        gap = (x1 - x0) * 0.08
        cw = ((x1 - x0) - gap * (n - 1)) / n
        base = y1 - 70 * u
        top = y0 + 110 * u
        hl = set(sc.get("highlight") or [])
        for j, it in enumerate(items):
            start = 0.3 + j * 0.35
            g = ease_back((t - start) / 1.1)
            cnt = ease_out((t - start) / 1.3)
            h = (base - top) * it["value"] / vmax * max(0.0, g)
            cx = x0 + j * (cw + gap)
            col = series_color(self.story, self.style, it["label"], sc.get("colors"))
            if hl and it["label"] not in hl:
                col = self.st["dim"]
            if h > 0:
                d.rounded_rectangle([cx, base - h, cx + cw, base], radius=min(14 * u, cw / 6), fill=col)
            size = fit_size(it["label"], "sans-bold", 34 * u, cw + gap * 0.8, 16 * u)
            draw_text(d, (cx + cw / 2, base + 44 * u), it["label"], "sans-bold", size, self.st["ink"], anchor="ms")
            if cnt > 0:
                val = fmt(it["value"] * cnt, self.unit)
                vs = fit_size(val, "serif-bold", 56 * u, cw + gap * 0.8, 20 * u)
                draw_text(d, (cx + cw / 2, base - h - 20 * u), val, "serif-bold", vs, self.st["ink"], anchor="ms")
        d.line([(x0, base), (x1, base)], fill=self.st["ink"], width=max(1, int(3 * u)))
        return img


class Card(Scene):
    """A paper card with one line of text (and an optional small line): openings, endings, a key fact."""

    def body(self, img, d, t):
        u, W, H = self.u, self.W, self.H
        a = ease_out(t / 0.6)
        text = self.sc["text"]
        size = 70 * u
        lines = wrap(text, "serif-bold", size, W * 0.74)
        while len(lines) > 4 and size > 36 * u:
            size -= 4 * u
            lines = wrap(text, "serif-bold", size, W * 0.74)
        lh = size * 1.22
        bh = lh * len(lines) + 120 * u + (50 * u if self.sc.get("small") else 0)
        cy = (self.chart[1] + self.chart[3]) / 2
        bw = max(measure(ln, "serif-bold", size)[0] for ln in lines) + 120 * u
        dy = (1 - a) * 40 * u
        box = [W / 2 - bw / 2, cy - bh / 2 + dy, W / 2 + bw / 2, cy + bh / 2 + dy]
        d.rounded_rectangle([box[0] + 8 * u, box[1] + 10 * u, box[2] + 8 * u, box[3] + 10 * u], radius=16 * u,
                            fill=(0, 0, 0, int(40 * a)))
        d.rounded_rectangle(box, radius=16 * u, fill=(*self.st["panel"], int(255 * a)))
        d.rectangle([box[0], box[1], box[0] + 10 * u, box[3]], fill=(*self.st["accent"], int(255 * a)))
        y = box[1] + 60 * u + size * 0.8
        for ln in lines:
            draw_text(d, (W / 2, y), ln, "serif-bold", size, (*self.st["ink"], int(255 * a)), anchor="ms")
            y += lh
        if self.sc.get("small"):
            draw_text(d, (W / 2, y + 10 * u), self.sc["small"], "serif-italic", 34 * u, (*self.st["muted"], int(255 * a)),
                      anchor="ms")
        return img

    def header(self, d, t):  # a card carries its own text
        if self.sc.get("title"):
            super().header(d, t)


KINDS = {"race": Race, "line": Line, "compare": Compare, "card": Card}


def make(story, scene, index, W, H):
    return KINDS[scene["type"]](story, scene, index, W, H)
