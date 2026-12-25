# Run: python3 00-hq/screen-hand/test_judge.py  (offline: what counts as a fault, and that nothing private or odd gets through)
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import judge as J

job = {"name": "Shop", "world": "b3", "sells": True}
ok_step = {"h1": ["Kalpa exam kits"], "title": "Kits", "words": 300, "overflow": 0, "light": 98}
good = {"status": 200, "steps": [ok_step, ok_step], "end": {"kind": "pay", "text": "Buy now ₹199", "ok": True}, "js_errors": [], "bad_requests": [], "broken_links": []}
what = lambda h, e=None, j=job: [w for _, w in J.faults_for(j, h, e or {})[0]]

assert what(good) == [], what(good)
assert J.faults_for(job, good, {})[1]["taps"] == 1
assert "no result" in what({})[0]
assert "did not open" in what({"error": "net::ERR_NAME_NOT_RESOLVED"})[0]
assert "page not found" in what({**good, "status": 404})[0]
gone = what({**good, "status": 404, "bad_requests": ["404 /apps/photo/"]}, {"status": "done", "answer": "It shows a 404 error."})
assert len(gone) == 1 and "page not found" in gone[0], gone   # an error page is one fault, not three
assert "page not found" in what({**good, "steps": [{**ok_step, "netlify404": True}]})[0]
# the model's look is a hint only when it says something IS wrong; "no error" in any wording is not a fault
look = lambda a: what(good, {"status": "done", "answer": a})
for fine in ("This page does not show any error or look broken.", "No errors or brokenness. The main heading is 'Kalpa exam kits'.",
             "No, the page looks fine. The main button says 'Pick your exam'.", "This page isn't broken."):
    assert look(fine) == [], (fine, look(fine))
assert any("says something is wrong" in w for w in look("This page isn't broken. It shows a 404 error."))
assert any("says something is wrong" in w for w in look("Yes, it shows an error: the page is blank."))
# a product closed on purpose is never opened: it is listed with its reason, not as a job
cfg = json.loads((pathlib.Path(__file__).resolve().parent / "jobs.json").read_text(encoding="utf-8"))
assert "Photo Studio" in cfg["no_page"] and not any("/apps/photo" in j["url"] for j in cfg["jobs"].values())
assert any("no main heading" in w for w in what({**good, "steps": [{**ok_step, "h1": []}]}))
assert any("almost empty" in w for w in what({**good, "steps": [{**ok_step, "words": 5}]}))
assert any("sideways" in w for w in what({**good, "steps": [{**ok_step, "overflow": 60}]}))
assert any("dark" in w for w in what({**good, "steps": [{**ok_step, "light": 8}]}))
assert any("no main button" in w for w in what({**good, "end": {"kind": "none"}}))
assert any("does nothing" in w for w in what({**good, "end": {"kind": "stuck", "text": "Start", "why": "the tap changed nothing"}}))
assert any("4 taps" in w for w in what({**good, "end": {"kind": "long"}}))
assert any("missing" in w for w in what({**good, "end": {"kind": "sign-up", "text": "Join", "ok": False, "target": "/join"}}))
assert any("broken link" in w for w in what({**good, "broken_links": ["404 /gone"]}))
assert any("script error" in w for w in what({**good, "js_errors": ["boom"]}))
# a chat as the end of a selling page is only a hint; a clean look adds nothing; a look that reports an error is a hint too
found = J.faults_for(job, {**good, "end": {"kind": "contact", "text": "Chat with our AI"}}, {})[0]
assert found and found[0][0] is False
assert what(good, {"status": "done", "answer": "No errors. Main heading is 'Kalpa exam kits'."}) == []
hint = J.faults_for(job, good, {"status": "done", "answer": "Yes, this page shows an error message at the top."})[0]
assert hint and hint[0][0] is False and "check before fixing" in hint[0][1]
# text from pages is cut and cleaned before it can reach the public list
dirty = what({**good, "js_errors": ["mail me a@b.co or call +91 98765 43210 see https://evil.example/x <script>"]})[0]
assert "@" not in dirty and "evil" not in dirty and "98765" not in dirty and "<" not in dirty, dirty
assert len(J.clean("x" * 999)) == 160
# hands output that is not what we expect never crashes the judge
for odd in [{"steps": "nope"}, {"steps": [None]}, {"end": 5, "status": "200"}, {"js_errors": [1, {}]}]:
    J.faults_for(job, odd, {"answer": 7})

tmp = pathlib.Path(tempfile.mkdtemp())
cfg = json.loads((J.HERE / "jobs.json").read_text(encoding="utf-8"))
(tmp / "home").mkdir(); (tmp / "home" / "hands.json").write_text(json.dumps(good))
(tmp / "kits").mkdir(); (tmp / "kits" / "hands.json").write_text("not json")
res = J.judge(tmp, None, cfg)
assert len(res["pages"]) == len(cfg["jobs"]) and res["pages"][0]["faults"] == [] and res["faults"] == len(cfg["jobs"]) - 1
text = J.summary(res, "https://example.invalid/shots")
assert "Nothing was typed, sent, bought" in text and "No public page to open" in text and "/kits/step0.png" in text
assert J.main(["--hands", str(tmp), "--out", str(tmp / "out")]) == 0 and (tmp / "out" / "faults.json").exists()
print("judge: all checks pass")
