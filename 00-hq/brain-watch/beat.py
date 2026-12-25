#!/usr/bin/env python3
"""Box side of brain-watch (23 Dec 2026). Runs every 5 min from kalpa-brain-beat.timer on the brain's Oracle box.

beat     send one heartbeat to the brain-watch Worker: box name, whether kalpa-brain.service is active, free memory, load,
         and a copy of the brain's state.json (max 256 KB) so a new box can pick up where this one stopped.
         Once an hour it also saves the private company book (Worker /private/company-book, read with the same key) as
         company-book.json in the brain's state folder, owner-only, so the brain can plan by it (25 Dec 2026, Akhil's
         50,000 rupee goal). The book never goes through GitHub.
restore  fetch the newest state copy and write state.json, only when this box has none (never overwrites).
Env (from /etc/kalpa/brain-watch.env, root only): BRAIN_WATCH_URL, BEAT_KEY; optional BRAIN_STATE_DIR.
Standard library only. Never prints the key. It does not read or change anything else on the box.
"""
import json, os, re, socket, subprocess, sys, time, urllib.request, urllib.error

MAX_STATE = 256 * 1024


def host_name():
    return re.sub(r"[^A-Za-z0-9._-]", "-", socket.gethostname())[:64] or "box"


def service_state(run=subprocess.run):
    try:
        return run(["systemctl", "is-active", "kalpa-brain.service"], capture_output=True, text=True, timeout=10).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def mem_free_mb(path="/proc/meminfo"):
    try:
        for line in open(path):
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return ""


def load1(path="/proc/loadavg"):
    try:
        return open(path).read().split()[0]
    except (OSError, IndexError):
        return ""


def state_path(env):
    return os.path.join(env.get("BRAIN_STATE_DIR", "/var/lib/kalpa-brain"), "state.json")


def build_beat(env, now=None, run=subprocess.run):
    now = now or time.time()
    p, body, age = state_path(env), b"", ""
    try:
        age = str(int(now - os.path.getmtime(p)))
        raw = open(p, "rb").read()
        if len(raw) <= MAX_STATE:
            json.loads(raw)            # only a whole, valid file is copied (the brain may be mid-write)
            body = raw
    except (OSError, ValueError):
        pass
    headers = {"Authorization": "Bearer " + env["BEAT_KEY"], "Content-Type": "application/json",
               "X-Brain-Host": host_name(), "X-Brain-Service": service_state(run),
               "X-Brain-Mem-Free-Mb": str(mem_free_mb()), "X-Brain-Load1": load1(), "X-Brain-State-Age-S": age,
               "User-Agent": "kalpa-brain-beat"}
    return headers, body


def save_book(url, key, env, send, now=None):
    """The company book from the Worker into the brain's state folder: whole and valid only, readable by its owner only."""
    now = now or time.time()
    d = env.get("BRAIN_STATE_DIR", "/var/lib/kalpa-brain")
    p = os.path.join(d, "company-book.json")
    if os.path.exists(p) and now - os.path.getmtime(p) < 3600:
        return "book: fresh"
    st, data = send(url + "/private/company-book", {"Authorization": "Bearer " + key, "User-Agent": "kalpa-brain-beat"}, None, "GET")
    if st != 200:
        return f"book: HTTP {st}, nothing written"
    try:
        book = json.loads(data)
        assert book["version"] and book["money_goal"]["amount_inr"] and book["teams"]
    except (ValueError, KeyError, TypeError, AssertionError):
        return "book: not a whole company book, nothing written"
    tmp = p + ".new"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    try:
        own = os.stat(d)
        os.chown(tmp, own.st_uid, own.st_gid)  # the brain's own user, as the folder
    except OSError:
        pass
    os.replace(tmp, p)
    return f"book: version {book['version']} saved"


def send(url, headers, body, method="POST"):
    req = urllib.request.Request(url, data=body if method == "POST" else None, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, OSError) as e:
        return 0, str(e).encode()[:200]


def main(argv, env=os.environ, send=send):
    url, key = env.get("BRAIN_WATCH_URL", "").rstrip("/"), env.get("BEAT_KEY", "")
    if not url.startswith("https://") or len(key) < 24:
        print("brain-watch not configured (BRAIN_WATCH_URL / BEAT_KEY)")
        return 0
    cmd = argv[0] if argv else "beat"
    if cmd == "beat":
        headers, body = build_beat(env)
        st, _ = send(url + "/beat", headers, body)
        print(f"beat: HTTP {st}, state {len(body)} bytes, service {headers['X-Brain-Service']}")
        print(save_book(url, key, env, send))
        return 0 if st == 204 else 1
    if cmd == "restore":
        p = state_path(env)
        if os.path.exists(p):
            print("state.json already here: not touched")
            return 0
        st, data = send(url + "/state", {"Authorization": "Bearer " + key, "User-Agent": "kalpa-brain-beat"}, None, "GET")
        if st != 200:
            print(f"restore: HTTP {st}, nothing written")
            return 1
        json.loads(data)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".restore"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, p)
        print(f"restore: wrote {len(data)} bytes to {p}")
        return 0
    print("usage: beat.py [beat|restore]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
