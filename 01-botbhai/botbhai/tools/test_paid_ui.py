#!/usr/bin/env python3
"""A122 Paid button + Setup (receipts and GST) on the owner dashboard at 390 px, light and dark: every Paid button is a
44 px tap inside the screen, the pay sheet sends cash/UPI + amount to functions/paid with the Bearer key, shows the
receipt and why it wasn't sent, a second booking gets its own request, bad amounts are caught before any request,
Setup saves GST settings and shows the server's reason for bad ones. No JS errors."""
import functools, http.server, json, pathlib, threading  # noqa: E401
ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"


def main():
    from playwright.sync_api import sync_playwright
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DIST)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/dashboard.html"
    today = "2026-12-08"
    api = {"client": {"name": "Live Salon", "niche": "salon"}, "today": today, "waiting": 0, "messages": [], "leads": [],
           "bookings": [{"id": "b1", "contact": "919848012345", "name": "Asha", "service": "Facial", "date_iso": today, "slot": "11:00 AM", "status": "confirmed", "confirmed_at": None, "paid_at": None},
                        {"id": "b2", "contact": "web:abcdef12", "name": "Ravi Teja Venkata Subrahmanyam Sharma", "service": "Haircut 💇 and beard", "date_iso": today, "slot": "12:00 PM", "status": "confirmed", "confirmed_at": None, "paid_at": None},
                        {"id": "b3", "contact": "919848011111", "name": "Old", "service": "Spa", "date_iso": today, "slot": "1:00 PM", "status": "completed", "confirmed_at": None, "paid_at": "2026-12-08T05:00:00Z", "amount_paise": 60000},
                        {"id": "b4", "contact": "919848022222", "name": "Gone", "service": "Spa", "date_iso": today, "slot": "2:00 PM", "status": "cancelled", "confirmed_at": None, "paid_at": None}]}
    key = "a" * 36
    with sync_playwright() as p:
        b = p.chromium.launch(); errs = []
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme); pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            reqs = []

            def leads(route):
                route.fulfill(status=200, content_type="application/json", body=json.dumps(api))

            def paid(route):
                r = route.request; body = json.loads(r.post_data) if r.post_data else None
                reqs.append((r.method, r.headers.get("authorization"), body))
                if r.method == "GET":
                    return route.fulfill(status=200, content_type="application/json", body=json.dumps({"gst": {"mode": "none"}}))
                if body["action"] == "gst":
                    if body["gst"].get("sac") == "12":
                        return route.fulfill(status=400, content_type="application/json", body=json.dumps({"error": "gst", "message": "SAC code: 4 to 8 digits"}))
                    return route.fulfill(status=200, content_type="application/json", body=json.dumps({"gst": body["gst"]}))
                sent = body["booking_id"] == "b1"
                out = {"serial": "KB/2627/000" + ("1" if sent else "2"), "total": 25000, "sent": sent, "reason": None if sent else "web_visitor",
                       "text": "Payment received, thank you!\n\n*Receipt* KB/2627/0001\nTotal paid: ₹250.00"}
                route.fulfill(status=200, content_type="application/json", body=json.dumps(out))
            pg.route("**/.netlify/functions/leads", leads); pg.route("**/.netlify/functions/paid", paid)
            pg.goto(base + "#key=" + key); pg.wait_for_selector(".slot")
            btns = pg.locator(".slot .btn.pay")
            assert btns.count() == 2, btns.count()  # b1, b2; not the paid one, not the cancelled one
            assert "Paid ₹600" in pg.inner_text(".timeline")
            for i in range(btns.count()):
                bb = btns.nth(i).bounding_box(); assert bb["height"] >= 44 and bb["width"] >= 44 and bb["x"] >= 0 and bb["x"] + bb["width"] <= 390, bb
            assert pg.evaluate("document.documentElement.scrollWidth") <= 390
            # bad amount is caught before any request
            btns.nth(0).click(); pg.wait_for_selector("#pay[open]")
            pg.fill("#pay-amt", "12abc"); pg.click("#pay-go")
            assert pg.get_attribute("#pay-amt", "aria-invalid") == "true" and "rupees" in pg.inner_text("#pay-err") and not [r for r in reqs if r[0] == "POST"]
            pg.fill("#pay-amt", "₹ 250"); pg.click("#pay .seg button[data-m=upi]")
            for sel in ("#pay-go", "#pay-cancel", "#pay .seg button[data-m=cash]"):
                bb = pg.locator(sel).bounding_box(); assert bb["height"] >= 44 and bb["x"] >= 0 and bb["x"] + bb["width"] <= 390 and bb["y"] + bb["height"] <= 844, (sel, bb)
            pg.click("#pay-go"); pg.wait_for_selector("#pay-done:not([hidden])")
            post = [r for r in reqs if r[0] == "POST"]
            assert post == [("POST", "Bearer " + key, {"action": "paid", "booking_id": "b1", "method": "upi", "amount": 250})], post
            assert "Receipt sent on WhatsApp" in pg.inner_text("#pay-res") and "Only this customer" in pg.inner_text("#pay-why")
            assert "Total paid" in pg.inner_text("#pay-text")
            pg.click("#pay-close"); pg.wait_for_selector("#pay:not([open])", state="attached")
            assert pg.locator(".slot .btn.pay").count() == 1 and pg.locator(".pill.paid").count() == 2
            # website visitor: receipt ready, reason shown, copy works
            pg.locator(".slot .btn.pay").first.click(); pg.wait_for_selector("#pay[open]")
            assert "Ravi Teja" in pg.inner_text("#pay-who") and pg.input_value("#pay-amt") == ""
            pg.click("#pay-go"); pg.wait_for_selector("#pay-done:not([hidden])")
            assert "Receipt ready" in pg.inner_text("#pay-res") and "website" in pg.inner_text("#pay-why")
            assert [r[2]["booking_id"] for r in reqs if r[0] == "POST"] == ["b1", "b2"] and "amount" not in reqs[-1][2]
            bb = pg.locator("#pay-copy").bounding_box(); assert bb["height"] >= 44 and bb["x"] + bb["width"] <= 390, bb
            pg.click("#pay-close")
            print(f"  ✓ {scheme}: Paid buttons 44 px inside 390 px; sheet sends method + amount with the key; sent / not-sent reasons; bad amount caught")
            # Setup
            with pg.expect_response(lambda r: "/functions/paid" in r.url and r.request.method == "GET"):
                pg.click(".tab[data-tab=report]")
            pg.wait_for_timeout(50)  # let the page fill the form from that reply before we change it
            assert any(r[0] == "GET" for r in reqs) and not pg.is_visible("#g-gstin") and not pg.is_visible("#g-sac")
            pg.select_option("#g-mode", "regular"); assert pg.is_visible("#g-gstin") and pg.is_visible("#g-sac")
            pg.fill("#g-gstin", "bad"); pg.click("#g-save"); assert "15 characters" in pg.inner_text("#g-err")
            pg.fill("#g-gstin", "36abcde1234f1z5"); pg.fill("#g-sac", "12"); pg.click("#g-save"); pg.wait_for_function("document.getElementById('g-err').textContent.includes('SAC')")
            pg.fill("#g-sac", "999722"); pg.fill("#g-prefix", "GS"); pg.click("#g-save"); pg.wait_for_selector("#toast:not([hidden])")
            last = reqs[-1][2]["gst"]
            assert last["gstin"] == "36ABCDE1234F1Z5" and last["rate"] == 18 and last["sac"] == "999722" and last["prefix"] == "GS", last
            for sel in ("#g-mode", "#g-gstin", "#g-sac", "#g-save"):
                bb = pg.locator(sel).bounding_box(); assert bb["height"] >= 44 and bb["x"] >= 0 and bb["x"] + bb["width"] <= 390, (sel, bb)
            assert pg.evaluate("document.documentElement.scrollWidth") <= 390
            pg.screenshot(path=f"/tmp/botbhai-paid-{scheme}.png", full_page=False)
            print(f"  ✓ {scheme}: Setup shows GST fields by type, checks GSTIN on the phone, shows the server's reason, saves")
            ctx.close()
        # demo mode: nothing is sent, Paid still works
        ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "?demo=1"); pg.wait_for_selector(".slot .btn.pay")
        n = pg.locator(".slot .btn.pay").count(); pg.locator(".slot .btn.pay").first.click(); pg.click("#pay-go"); pg.wait_for_selector("#pay-done:not([hidden])")
        assert "nothing is sent" in pg.inner_text("#pay-why"); pg.click("#pay-close"); assert pg.locator(".slot .btn.pay").count() == n - 1
        print("  ✓ demo: Paid works, says nothing is sent")
        b.close()
    srv.shutdown()
    assert not errs, errs
    print("paid UI tests passed")


if __name__ == "__main__":
    main()
