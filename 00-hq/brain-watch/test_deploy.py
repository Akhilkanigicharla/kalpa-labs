"""python3 00-hq/brain-watch/test_deploy.py — deploy steps against a fake Cloudflare API; checks no secret is printed."""
import io, json, os, sys, tempfile, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deploy

ENV = {"CLOUDFLARE_API_TOKEN": "cf-tok-SECRET", "CLOUDFLARE_ACCOUNT_ID": "acc1", "BEAT_KEY": "b" * 40,
       "TELEGRAM_BOT_TOKEN": "tg-SECRET", "CEO_CHAT_ID": "1905524851"}


def fake(sub="kalpalabs", can_create=True):
    calls = []
    def call(method, path, token, body=None, ctype="application/json"):
        calls.append((method, path, body))
        if path.endswith("/workers/subdomain") and method == "GET":
            return (200, {"success": True, "result": {"subdomain": sub}}) if sub else (404, {"success": False, "errors": [{"code": 10007}]})
        if path.endswith("/workers/subdomain") and method == "PUT":
            return (200, {"success": True}) if can_create else (403, {"success": False, "errors": [{"code": 10000}]})
        return 200, {"success": True}
    return call, calls


cfg = deploy.config()
assert cfg["d1"]["id"] == "c1717b85-df7d-47e3-ae18-bf90967aa313" and cfg["crons"] == ["*/15 * * * *"]
assert cfg["modules"] == ["lib.js", "worker.js"], cfg["modules"]          # test.mjs is not .js, so never uploaded
md = deploy.metadata(cfg, ENV)
types = {b["name"]: b["type"] for b in md["bindings"]}
assert types == {"DB": "d1", "AI": "ai", "ENABLED": "plain_text", "GITHUB_REPO": "plain_text", "QUIET_MIN": "plain_text", "SUBDOMAIN": "plain_text", "BEAT_KEY": "secret_text",
                 "TELEGRAM_BOT_TOKEN": "secret_text", "CEO_CHAT_ID": "secret_text"}, types

call, calls = fake()
buf, outf = io.StringIO(), tempfile.NamedTemporaryFile("r", delete=False)
with contextlib.redirect_stdout(buf):
    rc = deploy.main([], ENV, call, out=outf.name)
assert rc == 0
log = buf.getvalue()
assert "SECRET" not in log and "b" * 40 not in log, "a secret was printed"
assert open(outf.name).read().strip() == "url=https://kalpa-brain-watch.kalpalabs.workers.dev"
paths = [c[1] for c in calls]
assert sum("/d1/database/" in p for p in paths) == 6                      # 5 tables + 1 index
assert paths[-1].endswith("/kalpa-brain-watch/subdomain")

call, calls = fake(sub=None)                                                # no subdomain yet: made before the crons
with contextlib.redirect_stdout(io.StringIO()):
    assert deploy.main([], ENV, call, out=tempfile.mktemp()) == 0
order = [(m, p.rsplit("/", 1)[-1]) for m, p, _ in calls]
assert order.index(("PUT", "subdomain")) < order.index(("PUT", "schedules")), order
assert json.loads(next(b for m, p, b in calls if m == "PUT" and p.endswith("/workers/subdomain"))) == {"subdomain": "kalpalabs"}

call, calls = fake(sub=None, can_create=False)                              # cannot make one: stops before uploading
with contextlib.redirect_stdout(io.StringIO()):
    assert deploy.main([], ENV, call) == 1
assert not any(m == "PUT" and p.endswith("/kalpa-brain-watch") for m, p, _ in calls)

with contextlib.redirect_stdout(io.StringIO()):
    assert deploy.main([], {**ENV, "BEAT_KEY": "short"}, fake()[0]) == 1
print("brain-watch deploy: all checks passed")
