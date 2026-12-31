"""Checks on the pages themselves: weight, small screens, keyboards and screen readers, and the legal basics (launch20.py)."""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from checks_safe import check
from facts import run

PAGE_KB = 250


@check(112)
def heavy(x):
    out = []
    for p in x.pages:
        t, folder = x.text(p), Path(p).parent
        own = [folder / m[1].split("?")[0] for m in re.finditer(r"<(?:script|link)[^>]+(?:src|href)=\"(?!https?:|data:|/)([^\"]+\.(?:js|mjs|css)[^\"]*)\"", t)]
        size = len(t.encode()) + sum((x.root / f).stat().st_size for f in own if (x.root / f).is_file())
        if size > PAGE_KB * 1024 and "noindex" not in t:
            out.append([p, 1, f"{size // 1024} KB before pictures (the cap is {PAGE_KB} KB)"])
    return out


@check(113)
def small_screen(x):
    if x.p.get("ext"):
        return []
    return [[f, 1, "no line that fits it to a phone (viewport)"] for f in x.pages if "<body" in x.text(f) and 'name="viewport"' not in x.text(f)]


class Doors(HTMLParser):
    """Finds what a keyboard or a screen reader can't use."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bad, self.labels, self.fields, self.button, self.in_label = [], set(), [], None, 0  # button = [line, has words, tag, has a drawing]

    def handle_starttag(self, tag, attrs):
        a, n = dict(attrs), self.getpos()[0]
        named = a.get("aria-label") or a.get("aria-labelledby") or a.get("title")
        if tag == "html" and not a.get("lang"):
            self.bad.append((n, "the page does not say its language"))
        if tag == "img" and "alt" not in a:
            self.bad.append((n, "a picture with no description"))
        if self.button and (a.get("data-t") or a.get("data-i18n") or tag == "img" and a.get("alt")):  # words the page's own script puts in
            self.button[1] = True
        if self.button and tag in ("svg", "img", "i"):
            self.button[3] = True
        if tag == "label":
            self.in_label += 1
            self.labels.add(a.get("for"))
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button", "image") and not named and not self.in_label:
            self.fields.append((n, a.get("id")))
        if tag in ("div", "span") and ("onclick" in a or a.get("role") == "button") and "tabindex" not in a:
            self.bad.append((n, "a button a keyboard can't reach"))
        if tag in ("button", "a") and (tag == "button" or a.get("href")):
            self.button = [n, bool(named or a.get("data-t") or a.get("data-i18n")), tag, False]

    def handle_data(self, data):
        if self.button and data.strip():
            self.button[1] = True

    def handle_endtag(self, tag):
        if tag == "label":
            self.in_label = max(0, self.in_label - 1)
        if self.button and tag == self.button[2]:
            if not self.button[1] and self.button[3]:  # a drawing alone; an empty one is filled by the script
                self.bad.append((self.button[0], "a button or link with no words"))
            self.button = None


@check(114)
def locked_out(x):
    out = []
    for f in x.pages:
        d = Doors()
        d.feed(x.text(f))
        out += [[f, n, why] for n, why in d.bad] + [[f, n, "a field with no label"] for n, i in d.fields if not i or i not in d.labels]
    clicks = x.grep(r"<(div|span|li|tr)[^>]*(onclick|data-(act|action|go)=)(?![^>]*(tabindex|role=))", x.code, note="a tap on something that is not a button")
    return out + clicks


def legal(x, rows):
    if x.p.get("ext"):  # a popup is not a public page; its store page and site carry the legal links
        return []
    pages = [str(x.root / f) for f in x.pages if "<body" in x.text(f) and not f.endswith("404.html")][:60]
    if not pages:
        return []
    r = run([sys.executable, str(x.root / "00-hq/tools/launch20.py"), *pages])
    return [[m[2].split(str(x.root) + "/")[-1].split(": ")[0], 1, m[3][:120]] for m in re.finditer(r"^(FAIL|WARN)\s+\d+\s+(\S+?): (.*)$", r.stdout, re.M) if int(re.match(r"\w+\s+(\d+)", m[0])[1]) in rows]


@check(115)
def legal_basics(x):
    return legal(x, set(range(1, 21)) - {10, 12, 13, 14, 15})
