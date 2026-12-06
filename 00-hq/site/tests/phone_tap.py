#!/usr/bin/env python3
"""A296: the real-phone version of the 390 px tap test.

A free Android emulator in GitHub Actions (phone-tap.yml) opens our own BotBhai preview build in Chrome, taps every
link, button and form field like a customer, and saves a screenshot after every tap. Light and dark. Nothing public:
the site is served on the runner's 127.0.0.1 and reached from the phone through `adb reverse`; no real phone is used.

phone-harness (MIT, github.com/phone-harness/phone-harness, run unmodified from PyPI with DO_NOT_TRACK=1) drives the
phone over adb. This file is executed inside it, so its helpers (ui, tap_node, screenshot, shell, scroll, wait_stable,
current_app) arrive as a dict and tests can pass fakes:

    phone-harness <<'PY'
    import sys; sys.path.insert(0, "00-hq/site/tests"); import phone_tap
    phone_tap.drive(globals(), "http://localhost:8601/", phone_tap.PAGES, "phone-tap", "light")
    PY
    python3 00-hq/site/tests/phone_tap.py judge phone-tap     # report.md + exit 1 on any FAIL

FAIL: a page with no tap targets, a tap that raised, a target under 44 dp tall (inline text links exempt, as in
test_tap_sweep.py). WARN: a tap after which nothing on screen changed (listed for a person to look at).
"""
import html.parser, json, pathlib, re, sys, time

PAGES = ["index.html", "inbox.html", "dashboard.html", "billing.html", "404.html"]
MIN_DP = 44
WIDTH_DP = 390          # same width as the Playwright sweep
CHROME = "com.android.chrome"
DISMISS = ("No thanks", "No, thanks", "Not now", "Dismiss", "Got it", "Don't allow")   # Chrome's own prompts
DIST = pathlib.Path(__file__).resolve().parents[3] / "01-botbhai/botbhai/web/dist"
INLINE_IN = ("p", "li", "small", "figcaption")


class _Inline(html.parser.HTMLParser):
    """Texts of links inside running text (<p>, <li>, <small>, <figcaption>) that are not styled as buttons: the
    same exemption test_tap_sweep.py makes from the DOM, read here from the page source."""

    def __init__(self):
        super().__init__(); self.stack, self.link, self.out = [], None, set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and any(t in self.stack for t in INLINE_IN) and "btn" not in (a.get("class") or "") \
                and a.get("role") != "button":
            self.link = []
        elif tag not in ("br", "img", "input", "meta", "link"):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "a" and self.link is not None:
            self.out.add(" ".join("".join(self.link).split())[:60]); self.link = None
        elif tag in self.stack:
            del self.stack[len(self.stack) - 1 - self.stack[::-1].index(tag):]

    def handle_data(self, data):
        if self.link is not None:
            self.link.append(data)


def inline_labels(source):
    p = _Inline(); p.feed(source); return p.out


def dp(px, density):
    return px * 160 / density


def density_for(width_px):
    """The density that makes the screen WIDTH_DP wide (wm density takes an int)."""
    return round(width_px * 160 / WIDTH_DP)


def web_area(nodes):
    """Bounds (top, bottom, left, right) of the page area: the WebView node, else the whole screen."""
    views = [n for n in nodes if n.get("class") == "android.webkit.WebView" and n["h"] > 0]
    if not views:
        return None
    v = max(views, key=lambda n: n["w"] * n["h"])
    return v["y"] - v["h"] // 2, v["y"] + v["h"] // 2, v["x"] - v["w"] // 2, v["x"] + v["w"] // 2


def label(n):
    return (n.get("text") or n.get("desc") or n.get("id") or n.get("class", "?")).strip()[:60]


def _inline(t, nodes, density):
    """A link sitting in running text: a plain (non-clickable) text node on the same line, right next to it."""
    gap = 8 * density / 160
    t1, t2 = t["y"] - t["h"] / 2, t["y"] + t["h"] / 2
    l1, r1 = t["x"] - t["w"] / 2, t["x"] + t["w"] / 2
    for n in nodes:
        if n is t or n["clickable"] or not n.get("text"):
            continue
        n1, n2 = n["y"] - n["h"] / 2, n["y"] + n["h"] / 2
        nl, nr = n["x"] - n["w"] / 2, n["x"] + n["w"] / 2
        if min(t2, n2) - max(t1, n1) > 0 and (abs(nl - r1) <= gap or abs(l1 - nr) <= gap):
            return True
    return False


def targets(nodes, density):
    """Tap targets fully inside the page area, top to bottom, each with its height in dp and inline flag."""
    area = web_area(nodes)
    if not area:
        return []
    top, bottom, left, right = area
    out = []
    for n in nodes:
        if n.get("class") == "android.webkit.WebView" or n["w"] <= 0 or n["h"] <= 0:
            continue
        if not (n["clickable"] or n.get("class") == "android.widget.EditText"):
            continue
        n1, n2 = n["y"] - n["h"] / 2, n["y"] + n["h"] / 2
        if n1 <= top + 2 or n2 >= bottom - 2 or n["x"] < left or n["x"] > right:
            continue    # cut by the screen edge (the tree clips bounds): met whole after a scroll
        out.append(dict(n, label=label(n), h_dp=round(dp(n["h"], density), 1), inline=_inline(n, nodes, density)))
    return sorted(out, key=lambda n: (n["y"], n["x"]))


def texts(nodes):
    return sorted({(n.get("text") or n.get("desc") or "") for n in nodes} - {""})


def slug(page):
    return re.sub(r"[^a-z0-9]+", "-", page.lower()).strip("-") or "page"


def _density(sh):
    out = sh("wm density")
    m = re.search(r"Override density: (\d+)", out) or re.search(r"Physical density: (\d+)", out)
    return int(m.group(1))


def setup(h):
    """390 dp wide screen, Chrome without its first-run screens."""
    sh = h["shell"]
    m = re.search(r"(\d+)x(\d+)", sh("wm size"))
    sh(f"wm density {density_for(int(m.group(1)))}")
    sh("echo 'chrome --disable-fre --no-default-browser-check --no-first-run' > /data/local/tmp/chrome-command-line")
    sh(f"am set-debug-app --persistent {CHROME}")
    sh(f"pm grant {CHROME} android.permission.POST_NOTIFICATIONS")   # else Android 13+ asks over the first page


def drive(h, base, pages, out, theme, max_taps=30, max_scrolls=8, settle=1.5, dist=DIST, load_wait=20):
    """Open each page, tap every target once (re-opening the page and scrolling back before each tap), screenshot
    after every tap. Writes <out>/<theme>.json."""
    sh, ui = h["shell"], h["ui"]
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    if theme == "light":
        setup(h)
    sh("cmd uimode night " + ("yes" if theme == "dark" else "no"))
    density = _density(sh)
    pause = h.get("sleep", time.sleep)
    results = []

    def open_at(url, scrolls):
        # one application_id: Chrome reuses the same tab instead of opening a new one each time
        sh(f"am start -a android.intent.action.VIEW -d '{url}' -e com.android.browser.application_id phone_tap {CHROME}")
        pause(settle)
        for _ in range(load_wait):      # wait until the page has drawn text inside the WebView
            area = web_area(nodes := ui())
            if area and any(n.get("text") and area[0] < n["y"] < area[1] for n in nodes if n.get("class") != "android.webkit.WebView"):
                break
            prompt = [n for n in nodes if n["clickable"] and n.get("text") in DISMISS]
            if prompt:              # a Chrome prompt covers the page: answer it the way a customer would
                h["tap_node"](prompt[0])
            pause(1)
        h["wait_stable"]()
        for _ in range(scrolls):
            h["scroll"]("down", 0.5); pause(0.4)
        h["wait_stable"]()

    def steady_ui(tries=4):
        # Chrome's address bar can still be sliding in or out after a scroll, moving the page under the finger
        # (A425: a light-mode tap on Excel landed beside the button). Tap only once two reads agree on positions.
        now = ui()
        for _ in range(tries):
            pause(0.5)
            again = ui()
            if [(n.get("text"), n["y"]) for n in again] == [(n.get("text"), n["y"]) for n in now]:
                break
            now = again
        return now

    todo = list(pages)
    retried = set()
    while todo:
        page = todo.pop(0)
        url, name = base + page, slug(page)
        rec = {"page": page, "theme": theme, "taps": [], "error": ""}
        src = pathlib.Path(dist) / page
        inline = inline_labels(src.read_text(encoding="utf-8")) if src.exists() else set()
        try:
            open_at(url, 0)
            h["screenshot"](str(out / f"{theme}-{name}-00-open.png"))
            seen, last_view = set(), None
            for s in range(max_scrolls + 1):
                if s:
                    open_at(url, s)
                nodes = steady_ui()     # a half-drawn tree read gave 'no tap targets' on loaded pages
                view = texts(nodes)
                if view == last_view:
                    break       # scrolling no longer moves: end of page
                last_view = view
                for t in targets(nodes, density):
                    key = (t["label"], t["class"])
                    if key in seen or len(rec["taps"]) >= max_taps:
                        continue
                    seen.add(key)
                    tap = {"label": t["label"], "class": t["class"], "h_dp": t["h_dp"],
                           "inline": t["label"] in inline, "beside_text": t["inline"],   # only the source decides
                           "scroll": s, "changed": False, "error": "", "shot": ""}
                    try:
                        open_at(url, s)
                        now = steady_ui()
                        fresh = [n for n in targets(now, density) if (n["label"], n["class"]) == key]
                        before = texts(now)
                        h["tap_node"](fresh[0] if fresh else t)
                        pause(settle); h["wait_stable"]()
                        after = texts(ui()) if h["current_app"]() == CHROME else ["<left Chrome>"]
                        tap["changed"] = after != before
                        tap["shot"] = f"{theme}-{name}-{len(rec['taps']) + 1:02d}.png"
                        h["screenshot"](str(out / tap["shot"]))
                    except Exception as e:      # recorded, judged as FAIL
                        tap["error"] = f"{type(e).__name__}: {e}"[:200]
                    rec["taps"].append(tap)
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:200]
        if not rec["taps"] and page not in retried:     # one more look: the emulator sometimes hands back a
            retried.add(page)                            # half-built page tree (A425: a loaded 404 page, 0 targets)
            todo.insert(0, page)
            continue
        results.append(rec)
        print(f"{theme} {page}: {len(rec['taps'])} taps {rec['error']}", flush=True)
    (out / f"{theme}.json").write_text(json.dumps(results, indent=1))
    return results


def judge(records):
    """[(level, page, theme, what)] for every FAIL and WARN."""
    rows = []
    for r in records:
        where = (r["page"], r["theme"])
        if r["error"]:
            rows.append(("FAIL", *where, "page error: " + r["error"]))
        if not r["taps"]:
            rows.append(("FAIL", *where, "no tap targets found"))
        for t in r["taps"]:
            if t["error"]:
                rows.append(("FAIL", *where, f"tap '{t['label']}': {t['error']}"))
            elif t["h_dp"] < MIN_DP and not t["inline"]:
                rows.append(("FAIL", *where, f"'{t['label']}' is {t['h_dp']} dp tall (< {MIN_DP})"))
            elif not t["changed"]:
                rows.append(("WARN", *where, f"tap '{t['label']}': nothing on screen changed"))
    return rows


def report(folder):
    folder = pathlib.Path(folder)
    records = [r for f in sorted(folder.glob("*.json")) for r in json.loads(f.read_text())]
    rows = judge(records)
    taps = sum(len(r["taps"]) for r in records)
    shots = len(list(folder.glob("*.png")))
    lines = [f"# Phone tap test (A296): {taps} taps, {shots} screenshots", "",
             "| Page | Theme | Taps | Smallest non-inline target (dp) |", "|---|---|---|---|"]
    for r in records:
        hs = [t["h_dp"] for t in r["taps"] if not t["inline"]]
        lines.append(f"| {r['page']} | {r['theme']} | {len(r['taps'])} | {min(hs) if hs else '-'} |")
    lines += ["", "| Level | Page | Theme | What |", "|---|---|---|---|"]
    lines += [f"| {lv} | {p} | {th} | {w.replace('|', '/')} |" for lv, p, th, w in rows] or ["| OK | - | - | no findings |"]
    (folder / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:4 + len(records) + 2]))
    fails = [r for r in rows if r[0] == "FAIL"]
    print(f"{len(fails)} FAIL, {len(rows) - len(fails)} WARN, {taps} taps, {shots} screenshots")
    return 1 if fails or not records else 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "judge":
        sys.exit(report(sys.argv[2]))
    print(__doc__); sys.exit(2)
