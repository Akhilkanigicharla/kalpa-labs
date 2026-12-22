"""Frame-by-frame rendering of one scene: camera move over a plate + animated overlays."""
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import geo
from .plate import MAX_PLATE, STYLES, Plate, color, highlight_layer
from .text import draw_text, measure, wrap

SS = 2  # supersampling for vector overlays


def ease_io(t):
    t = min(1.0, max(0.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def ease_back(t):
    t = min(1.0, max(0.0, t))
    c = 1.6
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def texture(W, H, style, seed=7):
    """Screen-space paper grain + vignette + two faint folds, applied by multiply."""
    random.seed(seed)
    noise = Image.effect_noise((W // 2, H // 2), 22).resize((W, H), Image.BILINEAR)
    grain = noise.point(lambda v: int(236 + (v - 128) * 0.18))
    vig = Image.radial_gradient("L").resize((W, H), Image.BILINEAR).point(lambda v: int(255 - (v / 255) ** 2 * 70))
    tex = ImageChops.multiply(grain.convert("RGB"), vig.convert("RGB"))
    if style == "atlas":
        d = ImageDraw.Draw(tex)
        for frac in (0.33, 0.67):
            x = int(W * frac)
            d.line([(x, 0), (x, H)], fill=(226, 222, 214), width=2)
        tex = tex.filter(ImageFilter.GaussianBlur(1.2))
    return tex


class SceneRenderer:
    def __init__(self, world, story, scene, index, W, H):
        self.world, self.story, self.sc, self.idx = world, story, scene, index
        self.W, self.H = W, H
        self.u = min(W, H) / 1080.0
        self.style = story["style"]
        self.st = STYLES[self.style]
        aspect = W / H
        self.cam_a = geo.fit_aspect(geo.merc_box(scene["_from"]), aspect)
        self.cam_b = geo.fit_aspect(geo.merc_box(scene["_to"]), aspect)
        if scene["_push"]:  # a still view gets a slow 6% push-in so the frame breathes
            cx, cy = (self.cam_a[0] + self.cam_a[2]) / 2, (self.cam_a[1] + self.cam_a[3]) / 2
            w, h = (self.cam_a[2] - self.cam_a[0]) * 0.94 / 2, (self.cam_a[3] - self.cam_a[1]) * 0.94 / 2
            self.cam_b = [cx - w, cy - h, cx + w, cy + h]
        self.levels = self._build_levels(world, scene)
        rnd = random.Random(index * 97 + 13)
        self.card_tilt = rnd.uniform(-1.6, 1.6)
        self.card_seed = rnd.randint(0, 10 ** 6)
        self.stamp_tilt = rnd.uniform(-14, -6)

    # ---------- plates: a small zoom pyramid so lines stay crisp at every zoom ----------
    STEP = 2.2

    def _build_levels(self, world, scene):
        samples = [geo.lerp_box(self.cam_a, self.cam_b, i / 120) for i in range(121)]
        widths = [b[2] - b[0] for b in samples]
        self.wmin = min(widths)
        n = max(1, int(math.ceil(math.log(max(widths) / self.wmin + 1e-9) / math.log(self.STEP) + 1e-6)))
        levels = []
        for k in range(n):
            lo, hi = k - 0.25, k + 1.25
            boxes = [b for b, w in zip(samples, widths) if lo <= math.log(w / self.wmin) / math.log(self.STEP) < hi]
            if not boxes:
                boxes = samples
            u = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
            mw, mh = u[2] - u[0], u[3] - u[1]
            u = [u[0] - mw * 0.02, u[1] - mh * 0.02, u[2] + mw * 0.02, u[3] + mh * 0.02]
            tight = min(b[2] - b[0] for b in boxes)
            scale = self.W / tight
            longest = max(u[2] - u[0], u[3] - u[1]) * scale
            if longest > MAX_PLATE:
                scale *= MAX_PLATE / longest
            plate = Plate(world, u, scale, self.style)
            layers = []
            for h in scene["_highlight"]:
                layer, off = highlight_layer(plate, h["_region"], color(self.style, h["color"]))
                if layer is not None:
                    layers.append((h, layer, off))
            levels.append((plate, plate.render(), layers))
        return levels

    # ---------- camera ----------
    def cam(self, t):
        return geo.lerp_box(self.cam_a, self.cam_b, ease_io(t / self.sc["duration"]))

    @staticmethod
    def crop_box(p, cam):
        box = [(cam[0] - p.mbox[0]) * p.scale, (p.mbox[3] - cam[3]) * p.scale,
               (cam[2] - p.mbox[0]) * p.scale, (p.mbox[3] - cam[1]) * p.scale]
        return (max(0.0, box[0]), max(0.0, box[1]), min(float(p.w), box[2]), min(float(p.h), box[3]))

    def _map(self, k, cam, t):
        plate, base, layers = self.levels[k]
        box = self.crop_box(plate, cam)
        img = base.resize((self.W, self.H), Image.BILINEAR, box=box, reducing_gap=2.0).convert("RGBA")
        for h, layer, off in layers:
            a = ease_out((t - h["at"]) / 0.6)
            if a > 0:
                self._blit(img, layer, off, box, a)
        return img

    def to_frame(self, cam, lon, lat):
        x, y = geo.merc(lon, lat)
        if cam[2] > 180 and x < cam[0]:
            x += 360
        return ((x - cam[0]) / (cam[2] - cam[0]) * self.W, (cam[3] - y) / (cam[3] - cam[1]) * self.H)

    # ---------- frame ----------
    def frame(self, t):
        W, H = self.W, self.H
        cam = self.cam(t)
        f = math.log(max(1.0, (cam[2] - cam[0]) / self.wmin)) / math.log(self.STEP)
        k = min(int(f), len(self.levels) - 1)
        img = self._map(k, cam, t)
        frac = f - k
        if frac > 0.8 and k + 1 < len(self.levels):  # cross-fade into the next plate, no pop
            img = Image.blend(img, self._map(k + 1, cam, t), (frac - 0.8) / 0.2)
        self._labels(img, cam)
        if self.sc["_routes"] or self.sc["_pins"]:
            ov = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            icons = []
            for r in self.sc["_routes"]:
                self._route(d, cam, r, t, icons)
            for p in self.sc["_pins"]:
                self._pin_dot(d, cam, p, t)
            for icon, x, y in icons:  # vehicles ride on top of pins
                paste_icon(ov, icon, x, y)
            img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
        d = ImageDraw.Draw(img, "RGBA")
        taken = []
        for p in self.sc["_pins"]:  # labels never cover any pin dot
            px, py = self.to_frame(cam, *p["_xy"])
            r = 18 * self.u
            taken.append((px - r, py - r, px + r, py + r))
        for p in self.sc["_pins"]:
            self._pin_label(d, cam, p, t, taken)
        for r in self.sc["_routes"]:
            self._route_label(d, cam, r, t)
            self._route_distance(d, cam, r, t)
        if self.sc.get("_stamp"):
            self._stamp(img, t)
        if self.sc.get("_number"):
            self._number(img, t)
        if self.sc.get("_card"):
            self._card(img, t)
        if self.sc.get("subtitle"):
            self._subtitle(img, t)
        if self.story.get("credit"):
            draw_text(ImageDraw.Draw(img, "RGBA"), (24 * self.u, H - 20 * self.u), self.story["credit"], "serif-italic",
                      20 * self.u, self.st["label"])
        return img.convert("RGB")

    def _labels(self, img, cam):
        """Country, state and sea names in screen space: crisp, never cut at the frame edge."""
        W, H, u = self.W, self.H, self.u
        d = ImageDraw.Draw(img, "RGBA")
        placed = []
        for p in self.sc["_pins"]:  # keep map names clear of pins and their labels
            px, py = self.to_frame(cam, *p["_xy"])
            lw = measure(p.get("label") or "", "serif-bold", 32 * u)[0] + 60 * u
            placed.append((px - lw - 30 * u, py - 34 * u, px + lw + 30 * u, py + 34 * u))
        if self.sc.get("subtitle"):
            y = H * (0.8 if H > W else 0.85)
            placed.append((0, y - 90 * u, W, y + 90 * u))
        if self.sc.get("_number"):
            y = H * {"top": 0.16, "center": 0.44, "bottom": 0.62}.get(self.sc["_number"].get("pos", "center"), 0.44)
            placed.append((W * 0.1, y - 110 * u, W * 0.9, y + 110 * u))
        if self.sc.get("_card"):
            y = H * {"top": 0.1, "center": 0.42, "bottom": 0.6}.get(self.sc["_card"].get("pos", "top"), 0.1)
            placed.append((W * 0.08, y, W * 0.92, y + 200 * u))
        if self.sc.get("_stamp"):
            pos = self.sc["_stamp"].get("pos", "top-right")
            cx = W * (0.8 if "right" in pos else 0.2)
            cy = H * (0.28 if H > W else 0.22) if "top" in pos else H * 0.66
            placed.append((cx - 130 * u, cy - 130 * u, cx + 130 * u, cy + 130 * u))
        span = cam[2] - cam[0]

        def place(text, x, y, face, size, fill, spacing, alpha):
            w, h, _ = measure(text, face, round(size), round(spacing))
            box = (x - w / 2 - 6, y - h / 2 - 4, x + w / 2 + 6, y + h / 2 + 4)
            if box[0] < 8 * u or box[2] > W - 8 * u or box[1] < 8 * u or box[3] > H - 8 * u:
                return
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in placed):
                return
            placed.append(box)
            draw_text(d, (x, y), text, face, round(size), fill + (int(255 * alpha),), spacing=round(spacing), anchor="mm")

        items = []
        india_w = None
        for c in self.world.countries:
            if c.get("lx") is None:
                continue
            lb = c.get("lbox", c["bbox"])  # main landmass, so overseas islands don't inflate a label
            x0, y0 = self.to_frame(cam, lb[0], lb[1])
            x1, y1 = self.to_frame(cam, lb[2], lb[3])
            sw = abs(x1 - x0)
            if c["iso"] == "IND":
                india_w = sw
            items.append((sw * abs(y1 - y0), c.get("label") or c["name"], c["lx"], c["ly"], sw, "serif", self.st["label"]))
        if india_w and india_w > W * 0.75:
            for s in self.world.states:
                x0, y0 = self.to_frame(cam, s["bbox"][0], s["bbox"][1])
                x1, y1 = self.to_frame(cam, s["bbox"][2], s["bbox"][3])
                sw = abs(x1 - x0)
                items.append((sw * abs(y1 - y0) * 4, s["name"], s["lx"], s["ly"], sw, "serif", self.st["label"]))
        items.sort(key=lambda it: -it[0])
        for _, name, lon, lat, sw, face, fill in items:
            if sw < 80 * u:
                continue
            x, y = self.to_frame(cam, lon, lat)
            if not (0 <= x <= W and 0 <= y <= H):
                continue
            name = name.upper()
            size = min(44 * u, sw / max(5, len(name)) * 0.85)
            if size < 13 * u:
                continue
            alpha = min(1.0, (sw - 80 * u) / (70 * u))
            place(name, x, y, face, size, fill, size * 0.18, alpha)
        for name, lon, lat, min_span in geo.SEAS:
            if span < min_span * 0.5 or span > min_span * 14:
                continue
            x, y = self.to_frame(cam, lon, lat)
            if 0 <= x <= W and 0 <= y <= H:
                size = 19 * u if min_span < 50 else 24 * u
                place(name, x, y, "serif-italic", size, self.st["sea_label"], size * 0.3, 1.0)

    def _blit(self, img, layer, off, box, alpha):
        lx0, ly0 = off
        lw, lh = layer.size
        bw, bh = box[2] - box[0], box[3] - box[1]
        vx0, vy0 = max(box[0], lx0), max(box[1], ly0)
        vx1, vy1 = min(box[2], lx0 + lw), min(box[3], ly0 + lh)
        if vx1 <= vx0 or vy1 <= vy0:
            return
        fx0 = int(round((vx0 - box[0]) / bw * self.W))
        fy0 = int(round((vy0 - box[1]) / bh * self.H))
        fx1 = int(round((vx1 - box[0]) / bw * self.W))
        fy1 = int(round((vy1 - box[1]) / bh * self.H))
        if fx1 - fx0 < 1 or fy1 - fy0 < 1:
            return
        part = layer.resize((fx1 - fx0, fy1 - fy0), Image.BILINEAR, box=(vx0 - lx0, vy0 - ly0, vx1 - lx0, vy1 - ly0))
        if alpha < 1:
            part.putalpha(part.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(part, (fx0, fy0))

    # ---------- routes ----------
    def _geo(self, r):
        """Points along the great circle between stops (65 per leg) and the distance in km to each one."""
        if "_geo" not in r:
            pts, km = [], [0.0]
            for (lon0, lat0), (lon1, lat1) in zip(r["_pts"], r["_pts"][1:]):
                for i in range(65):
                    lon, lat = great_circle(lon0, lat0, lon1, lat1, i / 64)
                    if pts:
                        prev = pts[-1][0]
                        while lon - prev > 180:
                            lon -= 360
                        while lon - prev < -180:
                            lon += 360
                        km.append(km[-1] + haversine_km(pts[-1], (lon, lat)))
                    pts.append((lon, lat))
            r["_geo"] = (pts, km)
        return r["_geo"]

    def _path(self, cam, r):
        return [(x * SS, y * SS) for x, y in (self.to_frame(cam, lon, lat) for lon, lat in self._geo(r)[0])]

    def _head(self, cam, r, t):
        """Where the moving head is: drawn points, heading (radians, screen), km so far, total km and progress."""
        p = ease_io((t - r["at"]) / r["dur"])
        if p <= 0:
            return None
        pts = self._path(cam, r)
        gkm = self._geo(r)[1]
        seg = cumulative(pts)
        upto = seg[-1] * p
        drawn, km = [pts[0]], gkm[-1]
        for i in range(1, len(pts)):
            if seg[i] <= upto:
                drawn.append(pts[i])
            else:
                a = (upto - seg[i - 1]) / max(1e-6, seg[i] - seg[i - 1])
                drawn.append((pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * a,
                              pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * a))
                km = gkm[i - 1] + (gkm[i] - gkm[i - 1]) * a
                break
        # heading from a point a little way back, so the icon turns smoothly along curves
        hx, hy = drawn[-1]
        back = next(((x, y) for x, y in reversed(drawn[:-1]) if math.hypot(hx - x, hy - y) >= 18 * self.u * SS), None)
        if back is None:  # just set off: face along the first bit of the route
            (x0, y0), (x1, y1) = pts[0], pts[min(1, len(pts) - 1)]
            ang = math.atan2(y1 - y0, x1 - x0)
        else:
            ang = math.atan2(hy - back[1], hx - back[0])
        return drawn, ang, km, gkm[-1], p

    def _route(self, d, cam, r, t, icons=None):
        head = self._head(cam, r, t)
        if head is None:
            return
        drawn, ang, _, _, _ = head
        c = color(self.style, r["color"])
        w = max(2, round(5 * self.u * SS))
        from .plate import dashed
        dashed(d, drawn, self.st["paper"] + (255,), w + round(4 * self.u * SS), 22 * self.u * SS, 12 * self.u * SS)
        dashed(d, drawn, c + (255,), w, 18 * self.u * SS, 16 * self.u * SS)
        hx, hy = drawn[-1]
        k = t - r["at"] - r["dur"]
        if 0 < k < 1.2:  # arrival pulse at the last stop
            rr = (14 + 56 * ease_out(k / 1.2)) * self.u * SS
            d.ellipse([hx - rr, hy - rr, hx + rr, hy + rr], outline=c + (int(210 * (1 - k / 1.2)),),
                      width=max(1, round(3 * self.u * SS)))
        if r.get("mode") and icons is not None:
            icons.append((vehicle_icon(r["mode"], ang, 30 * self.u * SS, c, self.st["ink"], self.st["paper"]), hx, hy))
            return
        rad = 11 * self.u * SS
        d.ellipse([hx - rad, hy - rad, hx + rad, hy + rad], fill=c + (255,), outline=self.st["ink"] + (255,),
                  width=max(1, round(2.5 * self.u * SS)))

    def _route_distance(self, d, cam, r, t):
        dist = r.get("_distance")
        head = self._head(cam, r, t) if dist else None
        if head is None:
            return
        drawn, _, km, total_km, p = head
        shown = (dist["total"] * km / max(total_km, 1e-9)) if dist["total"] else km * UNIT_FACTOR[dist["unit"]]
        step = 10 if shown >= 1000 else 1
        text = f"{int(round(shown / step) * step):,} {dist['unit']}"
        hx, hy = drawn[-1][0] / SS, drawn[-1][1] / SS
        a = min(1.0, ease_out((t - r["at"]) / 0.3))
        self._chip(d, (hx, hy - 58 * self.u), text, 26 * self.u, a)

    def _route_label(self, d, cam, r, t):
        if not r.get("label"):
            return
        a = ease_out((t - r["at"] - r["dur"] * 0.5) / 0.4)
        if a <= 0:
            return
        pts = self._path(cam, r)
        mx, my = pts[len(pts) // 2]
        self._chip(d, (mx / SS, my / SS - 34 * self.u), r["label"], 30 * self.u, a)

    # ---------- pins ----------
    def _pin_dot(self, d, cam, p, t):
        k = (t - p["at"])
        if k <= 0:
            return
        x, y = self.to_frame(cam, *p["_xy"])
        x, y = x * SS, y * SS
        c = color(self.style, p["color"])
        s = ease_back(k / 0.35)
        rad = 13 * self.u * SS * s
        if k < 1.2:  # pulse ring
            rr = (13 + 50 * ease_out(k / 1.2)) * self.u * SS
            alpha = int(200 * (1 - k / 1.2))
            d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=c + (alpha,), width=max(1, round(3 * self.u * SS)))
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=c + (255,), outline=self.st["ink"] + (255,),
                  width=max(1, round(3 * self.u * SS)))
        ir = rad * 0.35
        d.ellipse([x - ir, y - ir, x + ir, y + ir], fill=self.st["paper"] + (255,))

    def _pin_label(self, d, cam, p, t, taken):
        if not p.get("label"):
            return
        x, y = self.to_frame(cam, *p["_xy"])
        size = 32 * self.u
        w, h, _ = measure(p["label"], "serif-bold", size)
        bw, bh = w + 24 * self.u, h + 16 * self.u
        gap = 26 * self.u
        options = [(x + gap + bw / 2, y), (x - gap - bw / 2, y), (x, y - gap - bh / 2), (x, y + gap + bh / 2)]
        spot = None
        for cx, cy in options:  # right, left, above, below: first free spot inside the frame
            box = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            if box[0] < 4 or box[2] > self.W - 4 or box[1] < 4 or box[3] > self.H - 4:
                continue
            if any(not (box[2] < o[0] or box[0] > o[2] or box[3] < o[1] or box[1] > o[3]) for o in taken):
                continue
            spot = (cx, cy, box)
            break
        if spot is None:
            cx, cy = options[0]
            spot = (cx, cy, (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))
        taken.append(spot[2])
        a = ease_out((t - p["at"] - 0.15) / 0.35)
        if a > 0:
            self._chip(d, (spot[0], spot[1]), p["label"], size, a)

    def _chip(self, d, center, text, size, a):
        w, h, _ = measure(text, "serif-bold", size)
        cx, cy = center
        pad = 12 * self.u
        box = [cx - w / 2 - pad, cy - h / 2 - pad * 0.6, cx + w / 2 + pad, cy + h / 2 + pad * 0.6]
        alpha = int(255 * a)
        d.rectangle(box, fill=self.st["land"] + (int(235 * a),), outline=self.st["ink"] + (alpha,),
                    width=max(1, round(2 * self.u)))
        draw_text(d, (cx, cy), text, "serif-bold", size, self.st["ink"] + (alpha,), anchor="mm")

    # ---------- card ----------
    def _card(self, img, t):
        c = self.sc["_card"]
        k = (t - c["at"]) / 0.45
        if k <= 0:
            return
        a = ease_out(k)
        W, H, u = self.W, self.H, self.u
        size = 50 * u
        lines = wrap(c["text"], "serif-bold", size, W * 0.74)[:4]
        lh = size * 1.3
        tw = max(measure(ln, "serif-bold", size)[0] for ln in lines)
        cw, ch = int(tw + 70 * u), int(lh * len(lines) + 56 * u)
        card = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        rnd = random.Random(self.card_seed)
        edge = []
        x = 20
        while x < cw + 20:  # torn top and bottom edges
            edge.append((x, 20 + rnd.uniform(-5, 5) * u))
            x += 14 * u
        top = edge + [(cw + 20, 20)]
        bottom = [(xx, ch + 20 + rnd.uniform(-5, 5) * u) for xx, _ in reversed(top)]
        poly = top + bottom
        shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).polygon([(px + 6 * u, py + 8 * u) for px, py in poly], fill=(0, 0, 0, 90))
        card.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6 * u)))
        paper = (252, 248, 238) if self.style == "atlas" else (52, 58, 66)
        cd.polygon(poly, fill=paper + (255,))
        cd.rectangle([20, 20, 20 + 10 * u, ch + 20], fill=color(self.style, c.get("color", "accent")) + (255,))
        y = 20 + 28 * u + size
        for ln in lines:
            draw_text(cd, (20 + 38 * u, y), ln, "serif-bold", size, self.st["ink"])
            y += lh
        card = card.rotate(self.card_tilt, resample=Image.BICUBIC, expand=True)
        if a < 1:
            card.putalpha(card.getchannel("A").point(lambda v: int(v * a)))
        pos = c.get("pos", "top")
        cy = {"top": H * 0.1, "center": H * 0.42, "bottom": H * 0.6}.get(pos, H * 0.1)
        x = int((W - card.width) / 2)
        y = int(cy + (1 - ease_back(k)) * 60 * u)
        img.alpha_composite(card, (max(0, x), max(0, y)))

    # ---------- odometer number ----------
    def _number(self, img, t):
        n = self.sc["_number"]
        start = n["at"]
        if t < start:
            return
        u = self.u
        val = str(n["value"])
        size = 118 * u
        tile_w, tile_h = int(size * 0.78), int(size * 1.25)
        gap = int(8 * u)
        widths = [tile_w if ch.isdigit() else int(max(size * 0.32, measure(ch, "serif-bold", size)[0] + 10 * u))
                  for ch in val]
        digits_w = sum(widths) + gap * (len(val) - 1)
        label_w = measure(n["label"].upper(), "serif-bold", round(34 * u), round(6 * u))[0] + 20 if n.get("label") else 0
        total = int(max(digits_w, label_w))
        scale = min(1.0, self.W * 0.9 / total)
        strip = Image.new("RGBA", (total, tile_h + int(60 * u)), (0, 0, 0, 0))
        ink, paper, acc = self.st["ink"], (252, 248, 238), color(self.style, n.get("color", "accent"))
        x = int((total - digits_w) / 2)
        di = 0
        for ch, w in zip(val, widths):
            if ch.isdigit():
                p = ease_out((t - start - di * 0.08) / 0.9)
                target = int(ch)
                spins = 10 + target
                pos = spins * p
                cur, frac = int(pos) % 10, pos - int(pos)
                bg = ink if di % 2 == 0 else acc
                tile = Image.new("RGBA", (w, tile_h), bg + (255,))
                td = ImageDraw.Draw(tile)
                fg = (20, 18, 16) if luminance(bg) > 140 else paper
                for dv, off in ((cur, -frac), ((cur + 1) % 10, 1 - frac)):
                    draw_text(td, (w / 2, tile_h / 2 + off * tile_h), str(dv), "serif-bold", size, fg, anchor="mm")
                td.line([(0, tile_h // 2), (w, tile_h // 2)], fill=(0, 0, 0, 60), width=max(1, round(2 * u)))
                strip.alpha_composite(tile, (x, 0))
                di += 1
            else:
                sd = ImageDraw.Draw(strip, "RGBA")
                draw_text(sd, (x + w / 2, tile_h / 2), ch, "serif-bold", size, (20, 18, 16), anchor="mm",
                          stroke=max(1, round(4 * u)), stroke_fill=paper)
            x += w + gap
        if n.get("label"):
            sd = ImageDraw.Draw(strip)
            draw_text(sd, (total / 2, tile_h + 46 * u), n["label"].upper(), "serif-bold", 34 * u, (20, 18, 16), anchor="mm",
                      spacing=6 * u, stroke=max(1, round(3 * u)), stroke_fill=paper)
        if scale < 1:
            strip = strip.resize((max(1, int(strip.width * scale)), max(1, int(strip.height * scale))), Image.LANCZOS)
        a = ease_out((t - start) / 0.25)
        if a < 1:
            strip.putalpha(strip.getchannel("A").point(lambda v: int(v * a)))
        cy = {"top": 0.16, "center": 0.44, "bottom": 0.62}.get(n.get("pos", "center"), 0.44)
        img.alpha_composite(strip, (int((self.W - strip.width) / 2), int(self.H * cy - strip.height / 2)))

    # ---------- stamp ----------
    def _stamp(self, img, t):
        s = self.sc["_stamp"]
        k = (t - s["at"]) / 0.28
        if k <= 0:
            return
        u = self.u
        R = int(118 * u)
        c = color(self.style, s.get("color", "accent"))
        size = R * 4
        st = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(st)
        cc = size / 2
        r1, r2 = R * 1.9, R * 1.62
        d.ellipse([cc - r1, cc - r1, cc + r1, cc + r1], outline=c + (255,), width=int(12 * u))
        d.ellipse([cc - r2, cc - r2, cc + r2, cc + r2], outline=c + (255,), width=int(5 * u))
        text = str(s["text"])
        fs = min(R * 0.95, R * 3.0 / max(1, len(text) * 0.62))
        draw_text(d, (cc, cc), text, "serif-bold", fs, c + (255,), anchor="mm")
        if s.get("small"):
            draw_text(d, (cc, cc + R * 0.95), s["small"].upper(), "serif-bold", R * 0.34, c + (255,), anchor="mm",
                      spacing=R * 0.05)
        noise = Image.effect_noise(st.size, 90).point(lambda v: 255 if v > 70 else 120)
        st.putalpha(ImageChops.multiply(st.getchannel("A"), noise))
        st = st.resize((R * 2, R * 2), Image.LANCZOS).rotate(self.stamp_tilt, resample=Image.BICUBIC, expand=True)
        sc = 1 + 0.6 * (1 - ease_out(k))
        if sc != 1:
            st = st.resize((int(st.width * sc), int(st.height * sc)), Image.BILINEAR)
        a = ease_out(k)
        st.putalpha(st.getchannel("A").point(lambda v: int(v * 0.92 * a)))
        pos = s.get("pos", "top-right")
        cx = self.W * (0.8 if "right" in pos else 0.2)
        cy = self.H * (0.28 if self.H > self.W else 0.22) if "top" in pos else self.H * 0.66
        img.alpha_composite(st, (int(cx - st.width / 2), int(cy - st.height / 2)))

    # ---------- subtitles (word by word) ----------
    def _subtitle(self, img, t):
        text = self.sc["subtitle"]
        words = text.split()
        if not words:
            return
        u, W, H = self.u, self.W, self.H
        size = 50 * u
        dur = self.sc["duration"]
        t0, t1 = 0.15, max(0.4, dur - 0.25)
        weights = [len(w) + 3 for w in words]
        tot = sum(weights)
        starts, acc = [], 0
        for wt in weights:
            starts.append(t0 + (t1 - t0) * acc / tot)
            acc += wt
        chunks = balanced_chunks(words, size, W * 0.82)
        spoken = max([i for i, s in enumerate(starts) if s <= t] or [-1])
        if spoken < 0:
            return
        chunk = next(c for c in chunks if spoken in c) if any(spoken in c for c in chunks) else chunks[-1]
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
        block_h = lh * len(lines) + 30 * u
        base_y = H * (0.8 if H > W else 0.85)
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov, "RGBA")
        widest = max(measure(" ".join(words[j] for j in ln), "sans-bold", size)[0] for ln in lines)
        bx0, bx1 = (W - widest) / 2 - 26 * u, (W + widest) / 2 + 26 * u
        by0 = base_y - block_h / 2
        d.rounded_rectangle([bx0, by0, bx1, by0 + block_h], radius=18 * u, fill=(20, 18, 16, 190))
        acc_c = color(self.style, "accent3")
        y = by0 + 15 * u + size
        space = measure(" ", "sans-bold", size)[0]
        for ln in lines:
            lw = measure(" ".join(words[j] for j in ln), "sans-bold", size)[0]
            x = (W - lw) / 2
            for j in ln:
                ww = measure(words[j], "sans-bold", size)[0]
                if j == spoken:
                    fill = acc_c + (255,)
                elif j < spoken:
                    fill = (250, 246, 236, 255)
                else:
                    fill = (250, 246, 236, 90)
                draw_text(d, (x, y), words[j], "sans-bold", size, fill)
                x += ww + space
            y += lh
        img.alpha_composite(ov)


def luminance(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def balanced_chunks(words, size, max_w):
    """Split words into the fewest even chunks that each fit in two lines (no lonely last word)."""
    n = 1
    while n < len(words):
        per = math.ceil(len(words) / n)
        chunks = [list(range(i, min(i + per, len(words)))) for i in range(0, len(words), per)]
        if all(len(wrap(" ".join(words[j] for j in c), "sans-bold", size, max_w)) <= 2 for c in chunks):
            return chunks
        n += 1
    return [[i] for i in range(len(words))]


def great_circle(lon0, lat0, lon1, lat1, f):
    p0, l0, p1, l1 = map(math.radians, (lat0, lon0, lat1, lon1))
    d = 2 * math.asin(math.sqrt(math.sin((p1 - p0) / 2) ** 2 + math.cos(p0) * math.cos(p1) * math.sin((l1 - l0) / 2) ** 2))
    if d < 1e-9:
        return lon0, lat0
    a = math.sin((1 - f) * d) / math.sin(d)
    b = math.sin(f * d) / math.sin(d)
    x = a * math.cos(p0) * math.cos(l0) + b * math.cos(p1) * math.cos(l1)
    y = a * math.cos(p0) * math.sin(l0) + b * math.cos(p1) * math.sin(l1)
    z = a * math.sin(p0) + b * math.sin(p1)
    return math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y)))


def cumulative(pts):
    out = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        out.append(out[-1] + math.hypot(x1 - x0, y1 - y0))
    return out


UNIT_FACTOR = {"km": 1.0, "mi": 0.621371}


def haversine_km(a, b):
    (lon0, lat0), (lon1, lat1) = a, b
    p0, p1 = math.radians(lat0), math.radians(lat1)
    h = math.sin((p1 - p0) / 2) ** 2 + math.cos(p0) * math.cos(p1) * math.sin(math.radians(lon1 - lon0) / 2) ** 2
    return 2 * 6371.0088 * math.asin(min(1.0, math.sqrt(h)))


# Top-down vehicle shapes facing +x in a [-1, 1] box (drawn for Map Story; the idea of a travel-mode icon riding the
# route comes from TripTrail and Map My Trip, both MIT; no code or artwork copied).
_SHAPES = {
    "plane": [("body", [(1.0, 0), (0.8, 0.1), (-0.85, 0.1), (-1.0, 0.05), (-1.0, -0.05), (-0.85, -0.1), (0.8, -0.1)]),
              ("body", [(0.3, 0.08), (-0.12, 0.95), (-0.34, 0.95), (-0.18, 0.08)]),
              ("body", [(0.3, -0.08), (-0.12, -0.95), (-0.34, -0.95), (-0.18, -0.08)]),
              ("body", [(-0.68, 0.08), (-0.9, 0.42), (-1.0, 0.42), (-0.92, 0.08)]),
              ("body", [(-0.68, -0.08), (-0.9, -0.42), (-1.0, -0.42), (-0.92, -0.08)])],
    "train": [("body", [(-1.0, -0.36), (0.72, -0.36), (1.0, -0.12), (1.0, 0.12), (0.72, 0.36), (-1.0, 0.36)]),
              ("glass", [(0.7, -0.26), (0.84, -0.26), (0.84, 0.26), (0.7, 0.26)]),
              ("line", [(-0.38, -0.36), (-0.38, 0.36)]), ("line", [(0.16, -0.36), (0.16, 0.36)])],
    "car": [("body", [(-0.92, -0.46), (0.8, -0.46), (0.95, -0.3), (0.95, 0.3), (0.8, 0.46), (-0.92, 0.46)]),
            ("glass", [(0.12, -0.36), (0.42, -0.36), (0.42, 0.36), (0.12, 0.36)]),
            ("glass", [(-0.66, -0.32), (-0.46, -0.32), (-0.46, 0.32), (-0.66, 0.32)])],
    "bus": [("body", [(-1.0, -0.42), (1.0, -0.42), (1.0, 0.42), (-1.0, 0.42)]),
            ("glass", [(0.74, -0.32), (0.9, -0.32), (0.9, 0.32), (0.74, 0.32)]),
            ("line", [(-0.6, -0.18), (0.4, -0.18)]), ("line", [(-0.6, 0.18), (0.4, 0.18)])],
    "boat": [("body", [(1.0, 0), (0.5, -0.44), (-0.95, -0.44), (-0.95, 0.44), (0.5, 0.44)]),
             ("deck", [(-0.62, -0.22), (0.12, -0.22), (0.12, 0.22), (-0.62, 0.22)])],
}


def vehicle_icon(mode, ang, half, col, ink, paper):
    """A small RGBA picture of the vehicle, turned to the route's heading, with a paper halo so it reads on any map."""
    n = int(half * 2.6)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, s, o = math.cos(ang), math.sin(ang), n / 2

    def tr(pts):
        return [(o + (x * c - y * s) * half, o + (x * s + y * c) * half) for x, y in pts]

    for kind, pts in _SHAPES[mode]:
        if kind == "body":
            d.polygon(tr(pts), fill=col + (255,))
        elif kind == "glass":
            d.polygon(tr(pts), fill=ink + (255,))
        elif kind == "deck":
            d.polygon(tr(pts), fill=paper + (255,))
        else:
            d.line(tr(pts), fill=ink + (255,), width=max(1, round(half * 0.07)))
    mask = img.getchannel("A")
    edge = mask.filter(ImageFilter.MaxFilter(3 if half < 30 else 5))
    halo = edge.filter(ImageFilter.MaxFilter(5 if half < 30 else 9))
    out = Image.new("RGBA", (n, n), paper + (0,))
    out.putalpha(halo)
    out.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (n, n), ink).split(), edge)))
    out.alpha_composite(img)
    return out


def paste_icon(ov, icon, x, y):
    """Alpha-composite icon centred on (x, y), clipped to the overlay."""
    bx, by = round(x - icon.width / 2), round(y - icon.height / 2)
    cx0, cy0 = max(0, -bx), max(0, -by)
    cx1, cy1 = min(icon.width, ov.width - bx), min(icon.height, ov.height - by)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    ov.alpha_composite(icon.crop((cx0, cy0, cx1, cy1)), dest=(bx + cx0, by + cy0))
