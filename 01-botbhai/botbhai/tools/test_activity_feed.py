#!/usr/bin/env python3
"""A136 check, end to end: a Social Team draft appears in the owner app's feed and is posted only after the owner taps OK.

Real pieces: social.team.build (the month of drafts), social.feed (agent side), functions/activity.js (on the in-memory
fake DB, via tools/activity_dev_server.js), the built dashboard at 390 px in light + dark, social.publish (dry run).
"""
import datetime as dt, json, pathlib, subprocess, sys, tempfile, urllib.error, urllib.request  # noqa: E401
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from social import feed as F, publish, team  # noqa: E402


def main():
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, capture_output=True)
    srv = subprocess.Popen(["node", str(ROOT / "tools" / "activity_dev_server.js")], stdout=subprocess.PIPE, text=True)
    try:
        info = json.loads(srv.stdout.readline())
        base = f"http://127.0.0.1:{info['port']}"

        def transport(url, key, body):  # same request as feed.http_transport, but to the local test server
            req = urllib.request.Request(base + "/.netlify/functions/activity", data=json.dumps(body).encode(), method="POST",
                                         headers={"Authorization": "Agent " + key, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                return e.code, {}

        # 1. the Social Team makes a month of drafts and asks the owner about the ready ones
        out = pathlib.Path(tempfile.mkdtemp())
        m = team.build("salon", dt.date(2026, 12, 14), 1, out, render=False)
        fd = F.Feed(url="https://unused.invalid/", key=info["agent_key"], transport=transport)
        try:
            F.Feed(url="http://plain.example/", key=info["agent_key"])
            raise AssertionError("http URL accepted")
        except F.FeedError:
            pass
        for it in m["items"]:
            it["status"] = "approved"  # even a manifest that says approved must not post without the owner's tap
        asked = F.ask(fd, m)
        assert asked >= 2, asked
        assert F.title_of({"kind": "reel", "date": "2026-12-20", "time": "19:30"}) == "Reel · Sun 20 Dec, 7:30 PM"
        assert F.title_of({"kind": "x", "date": "bad", "time": "1"}) == "Post"
        assert F.ask(fd, m) == asked  # asking again makes no new cards
        ready = [it for it in m["items"] if F.ready(it)]
        assert all(it["status"] == "held" for it in ready)
        F.sync(fd, m)
        assert not [it for it in m["items"] if it["status"] == "approved"], "approved before any tap"
        print(f"  ✓ {asked} Social Team drafts sent to the feed as 'OK?' cards; retry makes no duplicates; nothing approved yet")

        # 2. the owner opens the dashboard on a phone and taps OK on the first draft, No on the second
        from playwright.sync_api import sync_playwright
        first, second = ready[0], ready[1]
        with sync_playwright() as p:
            b = p.chromium.launch()
            for scheme in ("light", "dark"):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme)
                pg = ctx.new_page(); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"{base}/dashboard.html#key={info['dash_key']}")
                pg.wait_for_selector("#acts .act")
                cards = pg.locator("#acts .act.ask")
                assert cards.count() >= (asked if scheme == "light" else asked - 2), cards.count()
                assert pg.locator("#acts").inner_text().count("Needs your OK") == cards.count()
                assert pg.evaluate("document.documentElement.scrollWidth") <= 390, "sideways scroll"
                for btn in pg.locator("#acts button").all()[:6]:
                    bb = btn.bounding_box()
                    assert bb["height"] >= 44 and bb["width"] >= 44 and bb["x"] >= 0 and bb["x"] + bb["width"] <= 390, bb
                bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
                assert bg in ("rgb(255, 255, 255)",) or sum(map(int, bg[4:-1].split(",")[:3])) > 600, (scheme, bg)  # light only since 23 Dec 2026 (Akhil: no black theme)
                if scheme == "light":
                    t1 = F.title_of(first)
                    card = pg.locator("#acts .act.ask", has_text=t1).first
                    card.locator("button[data-act=ok]").click()
                    pg.wait_for_selector("#acts .act >> text=OK'd · posting soon")
                    t2 = F.title_of(second)
                    pg.locator("#acts .act.ask", has_text=t2).first.locator("button[data-act=no]").click()
                    pg.wait_for_selector("#acts .act >> text=You said no")
                    pg.screenshot(path=str(out / "feed-light.png"))
                else:
                    assert pg.locator("#acts").inner_text().count("OK'd · posting soon") == 1
                    pg.screenshot(path=str(out / "feed-dark.png"))
                assert not errs, errs
                ctx.close()
            b.close()
        print("  ✓ dashboard 390 px light + dark: cards visible, OK/No buttons ≥ 44 px on screen, no sideways scroll; owner tapped OK + No")

        # 3. the publisher pulls the taps: only the OK'd draft is approved and posted; the No one never is
        F.sync(fd, m)
        st = {it["id"]: it["status"] for it in m["items"]}
        assert st[first["id"]] == "approved" and st[second["id"]] == "skipped", (st[first["id"]], st[second["id"]])
        assert [it["id"] for it in m["items"] if it["status"] == "approved"] == [first["id"]]
        cap = first.get("caption", ""); first["caption"] = cap + " Edited after OK!"
        F.sync(fd, m); assert first["status"] == "held", "edited caption kept the old OK"
        first["caption"] = cap; F.sync(fd, m); assert first["status"] == "approved"
        pub = publish.Publisher("1", "https://cdn.example/", dry_run=True)
        posted = []
        for it in publish.due(m["items"], "2099-01-01 00:00"):
            it["files"] = it.get("files") or ["d-1.jpg", "d-2.jpg", "d-3.jpg", "d.mp4"]  # drafts built without render=True
            it.update(pub.publish(it)); posted.append(it["id"])
            assert F.done(fd, m, it, True, "posted dry-run")
        assert posted == [first["id"]], posted
        assert not F.done(fd, m, second, True), "a No'd draft was accepted as posted"
        got = transport("", info["agent_key"], {"action": "status", "refs": [F.ref_of(m, first), F.ref_of(m, second)]})[1]["statuses"]
        assert got == {F.ref_of(m, first): "posted", F.ref_of(m, second): "rejected"}, got
        print("  ✓ publisher posts only the OK'd draft, reports it posted; the No'd draft can't be marked posted; a caption edited after OK is held")
    finally:
        srv.kill()
    print("A136 activity feed end to end: PASS")


if __name__ == "__main__":
    main()
