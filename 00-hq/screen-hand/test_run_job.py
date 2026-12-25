# Run: python3 00-hq/screen-hand/test_run_job.py  (offline; the limits of the brain's eyes)
import json, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run_job as R

tmp = pathlib.Path(tempfile.mkdtemp())
base = json.loads((R.HERE / "jobs.json").read_text(encoding="utf-8"))
nooff = tmp / "no-OFF"


def cfg(**change):
    d = json.loads(json.dumps(base))
    d["jobs"]["home"].update(change.pop("job", {}))
    d.update(change)
    p = tmp / "jobs.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    return p


def refused(path, job="home", off=nooff):
    try:
        R.load_job(job, path, off)
    except R.Refused as e:
        return str(e)
    return ""


# every job in the real file is valid, looks only, stays on our own site and is short
for jid in base["jobs"]:
    j = R.load_job(jid, R.HERE / "jobs.json", nooff)
    assert j["mode"] == "guide" and set(j["hosts"]) <= R.OWN_HOSTS and j["url"].split("/")[2] in j["hosts"] and j["max_seconds"] <= R.MAX_SECONDS_CAP
    assert j["model"].startswith("ollama:") and len(j["freefall"]["sha256"]) == 64

# a job that is not on the list never runs, whatever the id looks like
for bad in ["delete-everything", "", "home; rm -rf /", "../jobs", None, "HOME-CHECK"]:
    assert "unknown job" in refused(cfg(), bad), bad
# the off switch wins over everything
off = tmp / "OFF"; off.write_text("")
assert "switched off" in refused(cfg(), off=off)
# acting modes, other sites, plain http, a login in the address, long runs and hosted models are refused
assert "looks, it does not act" in refused(cfg(job={"mode": "background"}))
assert "looks, it does not act" in refused(cfg(job={"mode": "drive"}))
assert "own hosts" in refused(cfg(job={"url": "https://evil.example/"}))
assert "own hosts" in refused(cfg(job={"url": "http://kalpalabs.dpdns.org/"}))
assert "own hosts" in refused(cfg(job={"url": "https://user:pw@kalpalabs.dpdns.org/"}))
assert "host names" in refused(cfg(job={"hosts": ["*"]}))
assert "host names" in refused(cfg(job={"hosts": []}))
assert "max_seconds" in refused(cfg(job={"max_seconds": 99999}))
assert "fixed text" in refused(cfg(job={"text": ""}, look_text=""))
assert "only our own sites" in refused(cfg(job={"url": "https://evil.example/", "hosts": ["evil.example"]}))
assert "no key" in refused(cfg(model="openrouter:some/model"))
os.environ["HAND_MODEL"] = "openrouter:some/model"  # the trial knob cannot bring in a hosted model either
assert "no key" in refused(cfg())
os.environ["HAND_MODEL"] = "ollama:gemma3:4b"
assert "no key" in refused(cfg(model="openrouter:some/model"))
os.environ.pop("HAND_MODEL")
assert "pin" in refused(cfg(freefall={"version": "latest", "sha256": "x"}))

# the browser can reach only the job's hosts, from an empty profile, with no extensions or sync
j = R.load_job("home", R.HERE / "jobs.json", nooff)
args = R.browser_args(j, "/tmp/p")
assert "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE kalpalabs.dpdns.org" in args
assert "--user-data-dir=/tmp/p" in args and "--disable-extensions" in args and args[-1] == j["url"]

# nothing that looks like a secret reaches Freefall or the browser
env = R.clean_env({"PATH": "/usr/bin", "OPENROUTER_API_KEY": "x", "GITHUB_TOKEN": "x", "TELEGRAM_BOT_TOKEN": "x",
                   "RAZORPAY_KEY_SECRET": "x", "ACTIONS_RUNTIME_TOKEN": "x", "DISPLAY": ":99", "my_password": "x"})
assert env == {"PATH": "/usr/bin", "DISPLAY": ":99"}, env

# the command line refuses with exit 2 and never starts anything
assert R.main(["nope", "--out", str(tmp / "o")]) == 2 and not (tmp / "o").exists()
# stopping a program stops the helpers it started too (a browser's helpers keep writing to its profile otherwise)
import subprocess, time as _t
fam = subprocess.Popen(["sh", "-c", "sleep 300 & echo $! ; wait"], stdout=subprocess.PIPE, text=True, start_new_session=True)
child = int(fam.stdout.readline())
R.stop_family(fam)
_t.sleep(0.3)
assert fam.poll() is not None and not pathlib.Path(f"/proc/{child}/cmdline").exists() or \
    pathlib.Path(f"/proc/{child}/stat").read_text().split()[2] == "Z", "a helper outlived its program"
print("screen hand: all limit checks pass")
