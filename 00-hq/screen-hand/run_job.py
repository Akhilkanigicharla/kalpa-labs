#!/usr/bin/env python3
"""Brain's eyes: run ONE allowed look with Freefall on a throwaway cloud screen (trial 25 Dec 2026: 00-hq/research/freefall-2026-12-25.md).

The company brain names a job id; this script does the rest. Hard limits, all enforced here:
- only job ids in jobs.json run, with that file's fixed text, site, mode and time limit;
- the browser can resolve only the job's own hosts, starts from an empty profile (no sign-ins) and gets no keys;
- modes are "guide" (look and explain, never act) or "dry-run"; anything else is refused;
- a time limit kills everything; the file 00-hq/screen-hand/OFF switches the whole thing off;
- every step is written to result.json next to Freefall's own action log and one picture of the screen.

Use (inside brain-eyes-hands.yml): python3 00-hq/screen-hand/run_job.py home --out "$RUNNER_TEMP/eyes/home"
"""
import argparse
import json
import os
import pathlib
import re
import signal
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ALLOWED_MODES = ("guide", "dry-run")
MAX_SECONDS_CAP = 600
# Our own public sites. Nothing else is ever opened. (25 Dec 2026: kalpa-qr / pinveil / ledger-peaks .netlify.app, named in
# those apps' own files, were never ours: placeholders nobody holds. They show Netlify's "Site not found" and are not listed.)
OWN_HOSTS = {"kalpalabs.dpdns.org", "kalpa-botbhai.netlify.app"}
HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$")


class Refused(Exception):
    pass


def load_job(job_id: str, path: pathlib.Path = HERE / "jobs.json", off: pathlib.Path = HERE / "OFF") -> dict:
    if off.exists():
        raise Refused("the screen hand is switched off (00-hq/screen-hand/OFF exists)")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    job = cfg.get("jobs", {}).get(job_id) if isinstance(job_id, str) else None
    if not job:
        raise Refused(f"unknown job {job_id!r}: only {sorted(cfg.get('jobs', {}))} may run")
    hosts = job.get("hosts") or []
    if not hosts or not all(isinstance(h, str) and HOST_RE.match(h) for h in hosts):
        raise Refused("the job needs a list of plain host names")
    if not set(hosts) <= OWN_HOSTS:
        raise Refused(f"only our own sites may be opened: {sorted(OWN_HOSTS)}")
    url = job.get("url", "")
    m = re.match(r"^https://([^/:@?#]+)(/[^\s]*)?$", url)
    if not m or m.group(1) not in hosts:
        raise Refused("the job's url must be https on one of its own hosts")
    if job.get("mode") not in ALLOWED_MODES:
        raise Refused(f"mode must be one of {ALLOWED_MODES}: this hand looks, it does not act")
    secs = job.get("max_seconds")
    if not isinstance(secs, int) or not 30 <= secs <= MAX_SECONDS_CAP:
        raise Refused(f"max_seconds must be 30 to {MAX_SECONDS_CAP}")
    job = {**job, "text": job.get("text") or cfg.get("look_text")}  # one fixed question for every page unless a job has its own
    if not isinstance(job.get("text"), str) or not 10 <= len(job["text"]) <= 600:
        raise Refused("the job needs its own fixed text (10 to 600 characters)")
    ff = cfg.get("freefall", {})
    if not re.fullmatch(r"[0-9a-f]{64}", ff.get("sha256", "")) or not re.fullmatch(r"v\d+\.\d+\.\d+", ff.get("version", "")):
        raise Refused("jobs.json must pin Freefall's version and SHA-256")
    # HAND_MODEL / HAND_WIDTH: trial knobs only, to compare models on the runner. Still on-machine models only.
    model = cfg.get("model", "")
    for m in (model, os.environ.get("HAND_MODEL") or model):
        if not re.fullmatch(r"ollama:[a-z0-9.\-]+(:[a-z0-9.\-]+)?", m):
            raise Refused("only a model on this machine (ollama:) is allowed: no key, nothing hosted")
        model = m
    width = int(os.environ.get("HAND_WIDTH") or 1280)
    if not 640 <= width <= 1280:
        raise Refused("HAND_WIDTH must be 640 to 1280")
    return {**job, "id": job_id, "model": model, "freefall": ff, "width": width}


def browser_args(job: dict, profile: str) -> list[str]:
    """Empty profile, and every host except the job's own resolves to nothing."""
    rules = "MAP * ~NOTFOUND, " + ", ".join(f"EXCLUDE {h}" for h in job["hosts"])
    return [f"--user-data-dir={profile}", "--no-first-run", "--no-sandbox", "--force-renderer-accessibility",
            "--disable-extensions", "--disable-sync", "--window-size=1280,800", "--window-position=0,0",
            "--kiosk", "--test-type",  # page only: no address bar or browser warning strips for the model to misread
            f"--host-resolver-rules={rules}", job["url"]]


def clean_env(env: dict) -> dict:
    """Nothing that looks like a key, token or secret reaches Freefall or the browser."""
    bad = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|^GITHUB_|^ACTIONS_", re.I)
    return {k: v for k, v in env.items() if not bad.search(k)}


def run(job: dict, out: pathlib.Path, freefall: str, chrome: str) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    env = clean_env(dict(os.environ)) | {"HOME": str(out / "home"), "APPIMAGE_EXTRACT_AND_RUN": "1"}
    (out / "home").mkdir(exist_ok=True)
    log, procs, t0 = [], [], time.time()

    def note(kind, **kw):
        log.append({"t": round(time.time() - t0, 1), "kind": kind, **kw})

    try:
        procs.append(subprocess.Popen([chrome, *browser_args(job, str(out / "profile"))], env=env, start_new_session=True,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        note("browser", url=job["url"], hosts=job["hosts"])
        brain_log = open(out / "brain.log", "w", encoding="utf-8")
        procs.append(subprocess.Popen([freefall, "brain", "--provider", job["model"], "--decider", "local",
                                       "--runs-dir", str(out / "runs")], stdout=brain_log, stderr=subprocess.STDOUT,
                                      start_new_session=True, env=env | {"FREEFALL_MAX_SECONDS": str(job["max_seconds"] - 30)}))
        for _ in range(90):
            time.sleep(1)
            if "brain listening" in (out / "brain.log").read_text(encoding="utf-8", errors="replace"):
                break
        note("brain", model=job["model"])
        time.sleep(8)
        # The whole throwaway screen is shown: it holds only this browser. Freefall's "only this app" picture was
        # unreadable on a cloud screen (run 51674948605: same model, same page, wrong heading). HAND_VIEW=app compares.
        view = ["--private", "chrome"] if os.environ.get("HAND_VIEW") == "app" else []
        note("view", shows="whole screen" if not view else "browser windows only")
        p = subprocess.run([freefall, "client", "--mode", job["mode"], *view, "--yes", "--seconds", str(job["max_seconds"] - 20),
                            "--max-width", str(job["width"]),
                            "--text", job["text"]], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           timeout=job["max_seconds"] + 10, check=False)
        said = [l[4:].strip() for l in p.stdout.splitlines() if l.startswith("say:")]
        note("client", exit=p.returncode, mode=job["mode"])
        status, answer = ("done" if p.returncode == 0 and said else "no answer"), " ".join(said)[:1200]
        tail = (p.stdout + p.stderr)[-1500:]
    except subprocess.TimeoutExpired:
        subprocess.run([freefall, "stop"], env=env, timeout=20, check=False)
        note("stopped", why=f"time limit of {job['max_seconds']} s")
        status, answer, tail = "stopped at the time limit", "", ""
    finally:
        subprocess.run(["import", "-window", "root", str(out / "screen.png")], env=env, timeout=30, check=False)
        for pr in reversed(procs):
            stop_family(pr)
    res = {"job": job["id"], "what": job["what"], "status": status, "answer": answer, "seconds": round(time.time() - t0),
           "model": job["model"], "width": job["width"], "freefall": job["freefall"]["version"], "log": log, "client_tail": tail}
    (out / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def stop_family(pr) -> None:
    """Kill a program and every helper it started, then wait: a browser's helpers keep writing to its profile otherwise."""
    try:
        os.killpg(pr.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pr.kill()
    try:
        pr.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("job")
    ap.add_argument("--out", required=True)
    ap.add_argument("--freefall", default="freefall")
    ap.add_argument("--chrome", default=os.environ.get("HAND_CHROME", "chromium"))
    a = ap.parse_args(argv)
    try:
        job = load_job(a.job)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    res = run(job, pathlib.Path(a.out), a.freefall, a.chrome)
    print(json.dumps({k: res[k] for k in ("job", "status", "answer", "seconds", "model")}, ensure_ascii=False))
    return 0 if res["status"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
