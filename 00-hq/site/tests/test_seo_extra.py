"""Tests for seo_extra.py (SEO rows 22-25). Run: python3 00-hq/site/tests/test_seo_extra.py"""
import sys, tempfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).parent))
import seo_extra as X  # noqa: E402


def page(title, desc, site="Kalpa Labs", ld=()):
    meta = {"description": desc}
    if site:
        meta["og:site_name"] = site
    return NS(title=title, meta=meta, ldjson=list(ld))


def test_robots():
    assert not X.robots_blocks("User-agent: *\nAllow: /\nDisallow: /go/\n", "OAI-SearchBot")
    assert X.robots_blocks("User-agent: *\nDisallow: /\n", "Bingbot")
    # a bot's own group wins over the * group, both ways
    assert not X.robots_blocks("User-agent: *\nDisallow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\n", "OAI-SearchBot")
    assert X.robots_blocks("User-agent: *\nAllow: /\n\nUser-agent: PerplexityBot\nDisallow: /\n", "PerplexityBot")
    # two agents sharing one group; blocking a training bot (GPTBot) is allowed
    two = "User-agent: GPTBot\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
    assert X.robots_blocks(two, "GPTBot") and not X.robots_blocks(two, "Claude-SearchBot")


def test_pages_and_redirects():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "old").mkdir()
        (root / "new.html").write_text("x")
        (root / "robots.txt").write_text("User-agent: *\nAllow: /\n")
        (root / "netlify.toml").write_text('[[redirects]]\n  from = "/a"\n  to = "/new"\n  status = 301\n'
                                           '[[redirects]]\n  from = "/b"\n  to = "/gone"\n  status = 301\n'
                                           '[[redirects]]\n  from = "/go/:code"\n  to = "https://x.example/:code"\n  status = 302\n'
                                           '[[redirects]]\n  from = "/tests/*"\n  to = "/404.html"\n  status = 404\n')
        (root / "_redirects").write_text("/c  /fn/pay  301\n")
        ld = ['{"@type": "WebSite", "name": "Kalpa Labs"}']
        good = {"index.html": page("Home of Kalpa", "d1", ld=ld), "x.html": page("Other page", "d2", site="Tab Lifeboat")}
        out = X.check(root, good, lambda p: p == "/fn/pay")
        assert out == ["FAIL [25] redirect /b -> /gone lands on a page that does not exist"], out
        bad = {"index.html": page("Same", "same d", ld=['{"@type": "WebSite", "name": "Other"}']),
               "y.html": page("same", "Same D", site="")}
        out = " ".join(X.check(root, bad))
        for want in ("[22] y.html: same title", "[22] y.html: same description", "[23] y.html: missing og:site_name",
                     "home WebSite name ['Other']"):
            assert want in out, (want, out)


if __name__ == "__main__":
    test_robots()
    test_pages_and_redirects()
    print("PASS seo_extra tests")
