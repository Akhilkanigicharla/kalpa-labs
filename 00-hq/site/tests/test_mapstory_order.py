"""A paid Map Story video order, walked by a buyer on a phone (Chromium, 390 px). Real pages and real server code; only
Razorpay and the storage are faked (mapstory_order_server.mjs), so no money moves and nothing leaves this computer.

Walks: empty and odd input, a refused payment, a closed payment window, a double press, a tab closed after paying, two
tabs, the change, a refund, a second video in the same browser, an order opened on another phone, a busy server.

Run:  python3 00-hq/site/tests/test_mapstory_order.py [--shots DIR]
"""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
SHOTS = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
FAILS = []
# Razorpay's window: window.say is what the buyer does in it ("refuse", "close" or "pay").
RAZORPAY = """window.opened=0;window.Razorpay=function(o){const on={};this.on=(n,f)=>{on[n]=f};this.open=()=>{window.opened++;setTimeout(async()=>{
if(window.say==='refuse')return on['payment.failed']({error:{description:'Your bank declined the payment'}});
if(window.say==='close')return o.modal.ondismiss();
o.handler(await(await fetch('/test/pay',{method:'POST',body:JSON.stringify({order_id:o.order_id})})).json())},50)}}"""


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


class Buyer:
    """One phone (its own browser storage)."""
    def __init__(self, browser, base):
        self.base, self.errors = base, []
        self.ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, reduced_motion="reduce")
        self.ctx.route("https://checkout.razorpay.com/**", lambda r: r.fulfill(content_type="text/javascript", body=RAZORPAY))
        self.page = self.tab()

    def tab(self):
        page = self.ctx.new_page()
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("console", lambda m: self.errors.append(m.text) if "Content Security Policy" in m.text else None)
        return page

    def open(self, path="/map-story/order/", page=None):
        (page or self.page).goto(self.base + path)

    def brief(self, topic):
        p = self.page
        p.fill("#topic", topic)
        p.check("#agree")
        p.evaluate("() => { const now = Date.now; Date.now = () => now() + 5000 }")   # the form refuses what no person can type so fast
        p.tap("#save")

    def pay(self, say="pay"):
        p = self.page
        p.wait_for_url("**/apps/pay/**")
        p.evaluate("s => { window.say = s }", say)
        if not p.is_checked("#age"):
            p.check("#age")
        p.tap("#pay")

    def pid(self):
        return re.search(r"[?&]p=(\w+)", self.page.url).group(1)

    def shot(self, name):
        if SHOTS:
            SHOTS.mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=SHOTS / f"{name}.png", full_page=True)
        wide = self.page.evaluate("document.scrollingElement.scrollWidth - innerWidth")
        check(f"{name}: nothing is wider than the phone", wide <= 1, f"{wide}px")


def walk(browser, base):
    def server(what, **body):
        req = urllib.request.Request(f"{base}/test/{what}", json.dumps(body).encode(), method="POST")
        return json.loads(urllib.request.urlopen(req, timeout=10).read())
    a = Buyer(browser, base)
    p = a.page

    a.open()
    p.tap("#save")
    check("an empty brief is not sent, and says why", "at least a few words" in p.inner_text("#bmsg"))
    p.fill("#topic", "     ")
    p.tap("#save")
    check("a brief of spaces is not sent", "at least a few words" in p.inner_text("#bmsg"))
    p.fill("#topic", "Rivers <b>of</b> India")
    p.tap("#save")
    check("the box must be ticked", "tick the box" in p.inner_text("#bmsg"))
    p.reload()
    check("the draft is still there after a reload", p.input_value("#topic") == "Rivers <b>of</b> India")
    a.shot("1-brief")
    a.brief("గోదావరి <img src=x onerror=alert(1)> 🌊 1,465 km")
    expect(p.locator("#pay")).to_be_visible()
    p.wait_for_timeout(300)
    hidden = p.evaluate("document.querySelector('header.top').getBoundingClientRect().bottom - document.querySelector('#pay .okmsg').getBoundingClientRect().top")
    check("'Brief saved' is not hidden under the top bar", hidden <= 0, f"{hidden}px")
    a.shot("2-brief-saved")

    p.get_by_role("link", name="Pay ₹499").tap()
    a.pay("refuse")
    expect(p.locator("#msg")).to_contain_text("Your bank declined the payment")
    check("a refused payment says nothing was charged", "Nothing was charged" in p.inner_text("#msg"))
    a.shot("3-payment-refused")
    a.pay("close")
    expect(p.locator("#msg")).to_contain_text("Payment cancelled")
    p.evaluate("() => { window.opened = 0; window.say = 'pay'; const b = document.getElementById('pay'); b.click(); b.click(); b.click() }")
    expect(p.locator("#done")).to_be_visible()
    check("three quick presses open one payment window", p.evaluate("window.opened") == 1, str(p.evaluate("window.opened")))
    a.shot("4-paid")

    p.close()   # the tab is closed right after paying
    p = a.page = a.tab()
    a.open()
    p.wait_for_url("**/order/?p=*")
    expect(p.locator("#topicline")).to_contain_text("1,465 km")
    first, pid = p.url, a.pid()
    check("coming back after closing the tab opens the paid order", server("order", pid=pid)["state"] == "queued")
    check("odd text is shown as text, never run", p.locator("#status img").count() == 0)
    a.shot("5-order-waiting")

    server("worker", pid=pid, state="ready", video_key=f"video:{pid}", script=["Line one"], ready_at="2026-12-31T06:00:00Z", expires_at="2027-01-30T06:00:00Z")
    p.reload()
    expect(p.locator("#words")).to_have_text("Your video is ready.")
    check("the finished video downloads", p.request.get(base + p.get_attribute("#get", "href")).body() == b"MP4DATA")
    a.shot("6-ready")
    p.locator("#cf button").tap()
    check("an empty change is not sent", "say what to change" in p.inner_text("#chmsg"))
    p.fill("#change", "Use 1,465 km please")
    p.evaluate("() => { const b = document.querySelector('#cf button'); b.click(); b.click() }")
    expect(p.locator("#words")).to_contain_text("Making your change")
    check("a double press asks for one change", server("order", pid=pid)["revisions"] == 1)
    check("the first video can still be downloaded while the change is made", p.locator("#getrow").is_visible())

    a.open()
    expect(p.locator("#last")).to_be_visible()
    check("a second visit offers a new brief and the last order", p.locator("#bf").is_visible() and p.get_attribute("#lastlink", "href") in first)
    a.shot("7-second-visit")
    a.brief("A second video, about Hampi")
    p.get_by_role("link", name="Pay ₹499").tap()
    a.pay()
    expect(p.locator("#done")).to_be_visible()
    server("busy", times=1)
    p.tap("#next")
    expect(p.locator("#cmsg")).to_contain_text("wait a minute")
    server("busy", times=1)
    twin = a.tab()   # the same paid brief, open in two tabs
    a.open(page=twin)
    expect(twin.locator("#cmsg")).to_contain_text("wait a minute")
    p.reload()
    p.wait_for_url("**/order/?p=*")
    expect(p.locator("#topicline")).to_contain_text("Hampi")
    check("a second video can be ordered in the same browser", a.pid() != pid)
    twin.reload()
    expect(twin.locator("#last")).to_be_visible()
    check("the other tab leads to the same order", twin.get_attribute("#lastlink", "href") in p.url)
    twin.close()
    second = a.pid()

    server("busy", times=1)
    p.clock.install()
    p.reload()
    expect(p.locator("#words")).to_contain_text("Retrying")
    p.clock.run_for(31000)
    expect(p.locator("#words")).not_to_contain_text("Retrying")
    check("the order page goes on by itself after a busy answer", "Hampi" in p.inner_text("#topicline"))
    server("refund", pid=second)
    p.reload()
    expect(p.locator("#words")).to_contain_text("went back to you")
    a.shot("8-refunded")

    b = Buyer(browser, base)   # another phone, with the payment ID
    b.open("/apps/pay/mapstory-video-in/")
    b.page.tap("#rs summary")
    b.page.fill("#rpid", "hello")
    b.page.tap("#rbtn")
    check("a wrong payment ID is explained", "starts with pay_" in b.page.inner_text("#rmsg"))
    b.page.fill("#rpid", pid)
    b.page.tap("#rbtn")
    expect(b.page.locator("#done")).to_be_visible()
    b.page.tap("#next")
    b.page.wait_for_url("**/order/?p=*")
    check("another phone reaches the same order with the payment ID", b.pid() == pid)
    b.open()
    b.brief("One more, not paid for")
    expect(b.page.locator("#pay")).to_be_visible()
    check("one payment is never used for two videos", b.page.locator("#pay a").count() == 2)
    check("no page errors on either phone", not a.errors + b.errors, "; ".join((a.errors + b.errors)[:3]))


def main():
    srv = subprocess.Popen(["node", str(HERE / "mapstory_order_server.mjs")], stdout=subprocess.PIPE, text=True)
    try:
        base = f"http://127.0.0.1:{int(srv.stdout.readline())}"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            walk(browser, base)
            browser.close()
    finally:
        srv.kill()
    print(f"\n{'FAIL' if FAILS else 'PASS'}: Map Story order on a phone ({len(FAILS)} failed)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
