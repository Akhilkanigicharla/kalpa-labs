"""Guard: pages using data-region-only or data-hold-hide must keep [hidden] hidden.

region.js sets element.hidden = true for the wrong region or held markets. If a
stylesheet sets display on that element's class (for example .btn{display:inline-flex})
and none of the page's stylesheets defines [hidden]{display:none!important}, the
author display rule overrides the browser default [hidden]{display:none} and both
checkout buttons show at once.

Plain Python check (no browser needed).
Run: python3 00-hq/site/tests/test_region_hidden_css.py
"""
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
STYLE_COMMENT = re.compile(r"/\*.*?\*/", re.S)
NONE_IMPORTANT = re.compile(r"display\s*:\s*none\s*!important", re.I)
DISPLAY_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)
DISPLAY_DECL = re.compile(r"(?:^|;)\s*display\s*:\s*(?!none\b)([^;}\s]+)", re.I)


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stylesheets = []
        self.region_classes = set()
        self.has_region_attr = False

    def handle_starttag(self, tag, attrs):
        ad = {k.lower(): (v or "") for k, v in attrs}
        if tag.lower() == "link" and "stylesheet" in ad.get("rel", "").lower().split():
            if ad.get("href"):
                self.stylesheets.append(ad["href"])
        if "data-region-only" in ad or "data-hold-hide" in ad:
            self.has_region_attr = True
            for cls in ad.get("class", "").split():
                self.region_classes.add(cls)


def _strip_comments(css):
    return STYLE_COMMENT.sub("", css)


def _resolve_css(page, href):
    clean = href.split("?", 1)[0].split("#", 1)[0]
    if clean.startswith(("http://", "https://", "//")):
        return None
    if clean.startswith("/"):
        return SITE / clean.lstrip("/")
    return (page.parent / clean).resolve()


def _classes_with_display(css_texts):
    found = set()
    for raw in css_texts:
        for sel, body in DISPLAY_RULE.findall(_strip_comments(raw)):
            if not DISPLAY_DECL.search(body):
                continue
            for part in sel.split(","):
                for cls in re.findall(r"\.([A-Za-z0-9_-]+)", part):
                    found.add(cls)
    return found


def _hides(css_texts, cls):
    """True when a rule hides every hidden element of this class: [hidden], *[hidden] or .cls[hidden], nothing narrower."""
    want = {"[hidden]", "*[hidden]", f".{cls}[hidden]".lower()}
    return any(NONE_IMPORTANT.search(body) and want & {p.strip().lower() for p in sel.split(",")}
               for raw in css_texts for sel, body in DISPLAY_RULE.findall(_strip_comments(raw)))


def find_violations(site_root=SITE):
    bad = []
    for page in sorted(site_root.rglob("*.html")):
        text = page.read_text(encoding="utf-8", errors="replace")
        if "data-region-only" not in text and "data-hold-hide" not in text:
            continue
        parser = _PageParser()
        parser.feed(text)
        if not parser.has_region_attr:
            continue
        css_texts = []
        for href in parser.stylesheets:
            path = _resolve_css(page, href)
            if path and path.is_file():
                css_texts.append(path.read_text(encoding="utf-8", errors="replace"))
        override_classes = parser.region_classes & _classes_with_display(css_texts)
        if not override_classes:
            continue
        override_classes = {c for c in override_classes if not _hides(css_texts, c)}
        if override_classes:
            rel = page.relative_to(site_root)
            bad.append(f"{rel}: sets display on {sorted(override_classes)} without [hidden]{{display:none!important}}")
    return bad


class RegionHiddenCssTests(unittest.TestCase):
    def test_all_region_pages_keep_hidden_rule(self):
        violations = find_violations(SITE)
        self.assertEqual(violations, [], "\n".join(violations))

    def test_a_rule_for_another_element_does_not_count(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "p.html").write_text('<link rel="stylesheet" href="a.css"><a class="btn" data-region-only="in">x</a>')
            for css, wrong in ((".btn{display:inline-flex}", 1),
                               (".btn{display:inline-flex} .dialog[hidden]{display:none!important}", 1),
                               (".btn{display:inline-flex} [hidden]{display:none!important}", 0),
                               (".btn{display:inline-flex} .x,.btn[hidden]{display:none!important}", 0)):
                (root / "a.css").write_text(css)
                self.assertEqual(len(find_violations(root)), wrong, css)


if __name__ == "__main__":
    unittest.main()
