"""The three steps around the sign-in that belong to a person at a keyboard, not to the timer. See SIGN-IN.md.
`user` is the start of every command: become kalpaagy, with a clean environment. Our code never sees Akhil's code or keeps the link."""
import os, re, subprocess, tempfile


def in_front(user, args):
    return subprocess.run([*user, f"TERM={os.environ.get('TERM', 'xterm-256color')}", *args]).returncode


def signin(user, agy, _done):
    """Akhil's own step, in his own terminal: `agy` shows a link and takes the code he pastes."""
    return in_front(user, [agy, "login", "--no-browser"])


def settings(user, agy, _done):
    return in_front(user, [agy])


def link(user, agy, done, wait=25):
    """Does this version show a sign-in link on a server? Starts the sign-in, gives no code and stops it. The link is a one-time address and
    this may run in a public log, so only its host is printed."""
    version = subprocess.run([*user, agy, "--version"], capture_output=True, text=True, timeout=60).stdout
    with tempfile.TemporaryFile("w+") as out:
        p = subprocess.Popen([*user, agy, "login", "--no-browser"], stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT)
        try:
            p.wait(wait)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        done()
        out.seek(0)
        text = out.read()
    hosts = sorted(set(re.findall(r"https://([\w.-]+)", text)))
    print("version:", re.sub(r"[^\w. -]", "", version)[:40], "| link:", ", ".join(hosts) or "none shown", "| asks for a code:", "yes" if "code" in text.lower() else "no")
    return 0 if hosts else 1
