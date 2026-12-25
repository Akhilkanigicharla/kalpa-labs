"""python3 00-hq/brain-watch/test_beat.py — box-side heartbeat, offline."""
import json, os, sys, tempfile, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beat

d = tempfile.mkdtemp()
env = {"BRAIN_WATCH_URL": "https://w.example/", "BEAT_KEY": "k" * 40, "BRAIN_STATE_DIR": d}
fake_run = lambda *a, **k: type("R", (), {"stdout": "active\n"})()
sent = []
def send(url, headers, body, method="POST"):
    sent.append((url, headers, body, method))
    if url.endswith("/private/company-book"):
        return BOOK[0]
    return (204, b"") if url.endswith("/beat") else (200, b'{"plan": 7}')
BOOK = [(404, b"")]

with contextlib.redirect_stdout(io.StringIO()):
    assert beat.main([], {}, send) == 0 and not sent                        # not configured: silent no-op
    h, b = beat.build_beat(env, run=fake_run)
    assert b == b"" and h["X-Brain-State-Age-S"] == ""                       # no state yet
    open(os.path.join(d, "state.json"), "w").write('{"plan": 1}')
    h, b = beat.build_beat(env, run=fake_run)
    assert b == b'{"plan": 1}' and h["X-Brain-Service"] == "active" and h["Authorization"] == "Bearer " + "k" * 40
    open(os.path.join(d, "state.json"), "w").write('{"plan": ')               # half-written file is not copied
    assert beat.build_beat(env, run=fake_run)[1] == b""
    assert beat.main(["beat"], env, send) == 0 and sent[-2][0] == "https://w.example/beat"
    assert beat.main(["restore"], env, send) == 0                             # state.json exists: untouched
    assert open(os.path.join(d, "state.json")).read() == '{"plan": '
    os.remove(os.path.join(d, "state.json"))
    assert beat.main(["restore"], env, send) == 0
    assert json.load(open(os.path.join(d, "state.json"))) == {"plan": 7}
with contextlib.redirect_stdout(io.StringIO()):
    bp = os.path.join(d, "company-book.json")
    assert beat.save_book("https://w", "k" * 40, env, send) == "book: HTTP 404, nothing written" and not os.path.exists(bp)
    BOOK[0] = (200, b'{"version": "1.1"}')                                   # not a whole book: nothing written
    assert "nothing written" in beat.save_book("https://w", "k" * 40, env, send) and not os.path.exists(bp)
    BOOK[0] = (200, json.dumps({"version": "1.1", "money_goal": {"amount_inr": 50000}, "teams": [{"id": "exec"}]}).encode())
    assert beat.save_book("https://w", "k" * 40, env, send) == "book: version 1.1 saved"
    assert oct(os.stat(bp).st_mode)[-3:] == "600" and json.load(open(bp))["money_goal"]["amount_inr"] == 50000
    assert beat.save_book("https://w", "k" * 40, env, send) == "book: fresh"   # once an hour
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    beat.main(["beat"], env, send)
assert "k" * 40 not in buf.getvalue()
print("brain-watch beat: all checks passed")
