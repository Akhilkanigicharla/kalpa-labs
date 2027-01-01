#!/usr/bin/env python3
"""Creates the free Oracle server kalpa-brain once, whenever Hyderabad has room (25 Dec 2026, Akhil: "whenever it is
available it will create, after that share the IP address to the brain"). Runs every 10 minutes from kalpa-a1.timer on
the brain's server, signed in as that server (oci_sign.py): no key or password anywhere.

Rules, in order, on every run:
  * done before: switch the timer off and stop;
  * a pause is set (30 minutes after Oracle says "too many requests"): stop;
  * list the servers in the tenancy and in this server's compartment; a list that fails means no try;
  * any VM.Standard.A1.Flex in any state but TERMINATED means never create another: if it is running, take its address;
  * otherwise ask for exactly one: kalpa-brain, AD-1, 2 OCPU, 12 GB, 50 GB boot volume, public IP, the n8n subnet,
    Ubuntu 24.04 aarch64, this server's own SSH key. Sized to Oracle's Always Free A1 allowance as its docs give it since June 2026 (2 OCPU, 12 GB);
    the job cannot read whether that allowance is still unused (the policy does not cover it), so it never makes a
    second A1 and relies on the account being Always Free.
When the server exists: its IP goes to /etc/kalpa/brain.env as A1_HOST (owner-only, never the repo), port 22 is
checked, Sir gets one Telegram line, and the timer switches itself off for good. Logs never show an IP or an OCID."""
import json, os, re, shutil, socket, subprocess, sys, time, urllib.parse

import oci_sign

STATE = os.environ.get("A1_STATE", "/var/lib/kalpa-a1/state.json")
ENV = os.environ.get("BRAIN_ENV", "/etc/kalpa/brain.env")
SHAPE = "VM.Standard.A1.Flex"
AD = "InEH:AP-HYDERABAD-1-AD-1"
SUBNET = "ocid1.subnet.oc1.ap-hyderabad-1.aaaaaaaajc3hn7eyzyxcn37imbc4bbb3n3cefoiv5uckmh7wcht6flsxiosa"
IMAGE = "ocid1.image.oc1.ap-hyderabad-1.aaaaaaaacx5cw6qxwnemznb2wojrfdbkuepvgwzlwzqa2snxqslops3nmlua"  # Canonical-Ubuntu-24.04-aarch64-2026.09.18-0,
# from Oracle's image page (docs.oracle.com/iaas/images/ubuntu-2404), read twice on 1 Jan 2027. The 2026.11.05 image read on
# 23 Dec got "not allowed or not found" on the first real try; the permission does not cover listing images.
PAUSE_429 = 30 * 60


def say(msg):
    msg = re.sub(r"ocid1\.[\w.-]+", "ocid1.…", msg)
    print(re.sub(r"\b\d{1,3}(\.\d{1,3}){3}\b", "x.x.x.x", msg), flush=True)


def load():
    """The saved state; {} when there is none yet, None when it exists but cannot be read (then no try: a pause may be lost)."""
    if not os.path.exists(STATE):
        return {}
    try:
        with open(STATE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".new"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(st, f)
    os.replace(tmp, STATE)


def ssh_keys(http=oci_sign.http):
    """The key Oracle itself holds for this server (its instance metadata, set when the server was made: the same pair
    GitHub uses), first key only. Not authorized_keys, where any key added later would also reach the new server
    (second free review, 31 Dec 2026)."""
    st, _, text = http("GET", oci_sign.META + "/instance/metadata/ssh_authorized_keys", {"Authorization": "Bearer Oracle"}, timeout=10)
    for ln in (text or "").splitlines() if st == 200 else ():
        m = re.search(r"(?:^|\s)((?:ssh-(?:rsa|ed25519)|ecdsa-sha2-\S+) [A-Za-z0-9+/=]{60,})", ln.strip())
        if m:
            return m.group(1)
    raise RuntimeError(f"no SSH key in this server's Oracle metadata (HTTP {st})")


def api(o, method, path, body=None):
    url = f"https://iaas.{o['region']}.oraclecloud.com/20160918{path}"
    data = json.dumps(body).encode() if body is not None else b""
    st, h, text = o["http"](method, url, o["signer"].headers(method, url, data), data or None)
    try:
        return st, h, json.loads(text) if text else {}
    except ValueError:
        return st, h, {"message": text[:200]}


def list_a1(o):
    """Every A1 server that is not terminated, or None when a list could not be read. A list that does not hold this
    server itself is not trusted either: it would be the wrong place, and an empty answer must never mean "no server"."""
    found, me = [], False
    for comp in dict.fromkeys([o["tenancy"], o["comp"]]):
        page = ""
        for _ in range(20):
            q = urllib.parse.urlencode({"compartmentId": comp, "limit": 100, **({"page": page} if page else {})})
            st, h, d = api(o, "GET", f"/instances?{q}")
            if st != 200 or not isinstance(d, list):
                return None, st, d
            found += [i for i in d if i.get("shape") == SHAPE and i.get("lifecycleState") != "TERMINATED"]
            me = me or any(i.get("id") == o["me"] for i in d)
            page = (h.get("opc-next-page") or h.get("Opc-Next-Page") or "")
            if not page:
                break
        else:  # 2,000 servers and still more pages: the list is not whole, so it is not trusted
            return None, 200, {"code": "ListTooLong"}
    if not me:
        return None, 200, {"code": "ThisServerNotListed"}
    return found, 200, None


def public_ip(o, inst):
    st, _, att = api(o, "GET", f"/vnicAttachments?compartmentId={inst['compartmentId']}&instanceId={inst['id']}")
    if st != 200 or not att:
        return ""
    for a in att:  # the server may have more than one network card; take the one with a public address
        st, _, vnic = api(o, "GET", f"/vnics/{a['vnicId']}")
        if st == 200 and vnic.get("publicIp"):
            return vnic["publicIp"]
    return ""


def ssh_answers(ip, connect=socket.create_connection):
    for _ in range(18):  # the new server needs a minute or two to boot
        try:
            with connect((ip, 22), timeout=10) as s:
                if s.recv(64).startswith(b"SSH-"):
                    return True
        except OSError:
            pass
        time.sleep(10)
    return False


def set_env(key, value):
    lines = []
    if os.path.exists(ENV):
        with open(ENV) as f:
            lines = [ln if ln.endswith("\n") else ln + "\n" for ln in f if not ln.startswith(key + "=")]
    lines.append(f"{key}={value}\n")
    if os.path.islink(ENV):
        raise RuntimeError("brain.env is a link; not written")
    old = os.stat(ENV) if os.path.exists(ENV) else None
    if os.path.lexists(ENV + ".new"):  # a leftover keeps its old mode through O_TRUNC
        os.remove(ENV + ".new")
    with open(os.open(ENV + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.writelines(lines)
    if old:  # keep the brain's own owner and mode: this job runs as root and the brain must still read its file
        os.chown(ENV + ".new", old.st_uid, old.st_gid)
        os.chmod(ENV + ".new", old.st_mode & 0o777)
    os.replace(ENV + ".new", ENV)


def telegram(text, http=oci_sign.http):
    env = {}
    if os.path.exists(ENV):
        with open(ENV) as f:
            env = dict(ln.rstrip("\n").split("=", 1) for ln in f if "=" in ln)
    tok, chat = env.get("TELEGRAM_BOT_TOKEN", ""), env.get("CEO_CHAT_ID", "")
    if not (tok and chat):
        return False
    body = json.dumps({"chat_id": chat, "text": text}).encode()
    return http("POST", f"https://api.telegram.org/bot{tok}/sendMessage", {"Content-Type": "application/json"}, body)[0] == 200


def refused(st, no, http):
    """Count refusals in a row (not allowed, not found, or this server missing from the list); tell Sir once at six."""
    st["refused"] = st.get("refused", 0) + 1 if no else 0
    if st["refused"] == 6:  # an hour of refusals
        telegram("Sir, Oracle has refused the server creator for an hour (not allowed or not found). It keeps trying "
                 "every 10 minutes; the permission or the Ubuntu image may need a look.", http=http)


def finish(st, o, inst, run):
    st["finish_runs"] = st.get("finish_runs", 0) + 1
    ip = public_ip(o, inst)
    if not ip and st["finish_runs"] < 36:
        save(st)
        say("the server exists but has no public address yet; looking again next run")
        return 0
    if ip:
        set_env("A1_HOST", ip)
    ok = bool(ip) and ssh_answers(ip)
    sent = st.get("told") or telegram("Sir, the free Oracle server kalpa-brain is ready: 2 cores, 12 GB, 50 GB disk. "
                    + ("It answers on SSH. " if ok else "It does not answer on SSH yet. ")
                    + "Next the brain installs its own model there. The permission you gave the launcher can now be removed.", http=o["http"])
    st.update(told=bool(sent), ssh=ok, at=int(time.time()))
    # an hour of checks once Sir is told; six hours at most if Telegram cannot reach him, then it stops for good
    st["done"] = bool(ok and sent) or (st["finish_runs"] >= 6 and bool(sent)) or st["finish_runs"] >= 36
    save(st)
    say(f"server saved for the brain, ssh {'answers' if ok else 'not yet'}, Telegram {'sent' if sent else 'not sent'}"
        + ("; done, timer off" if st["done"] else "; checking again next run"))
    if st["done"]:
        run(["systemctl", "disable", "--now", "kalpa-a1.timer"], capture_output=True)
    return 0


def main(http=oci_sign.http, run=subprocess.run, now=None, auth=oci_sign.instance_principal):
    now = now or time.time()
    st = load()
    if st is None:
        say("the saved state cannot be read; no try until it is fixed")
        return 1
    if st.get("done"):
        run(["systemctl", "disable", "--now", "kalpa-a1.timer"], capture_output=True)
        say("already done; timer off")
        return 0
    if now < st.get("pause_until", 0):
        say(f"paused after 'too many requests' for {int(st['pause_until'] - now)} more seconds")
        return 0
    work = oci_sign.private_folder()
    try:
        signer, tenancy, region, comp, me = auth(work, http=http, run=run)
        o = {"http": http, "signer": signer, "tenancy": tenancy, "region": region, "comp": comp, "me": me}
        st["tries"] = st.get("tries", 0) + 1
        a1, code, d = list_a1(o)
        if a1 is None:
            if code == 429:
                st["pause_until"] = now + PAUSE_429
            refused(st, code in (401, 403, 404) or (d or {}).get("code") == "ThisServerNotListed", http)
            save(st)
            say(f"no try: the server list answered HTTP {code} {(d or {}).get('code', '')}"
                + (" (waiting for the permission)" if code in (401, 403, 404) else ""))
            return 0
        if a1:
            ours = [i for i in a1 if i.get("displayName") == "kalpa-brain" and i.get("lifecycleState") == "RUNNING"]
            if ours:
                return finish(st, o, ours[0], run)
            other = a1[0]
            if other.get("displayName") == "kalpa-brain":
                if other.get("lifecycleState") in ("STOPPED", "FAILED") and not st.get("told_down"):
                    st["told_down"] = telegram(f"Sir, the free server kalpa-brain is {other['lifecycleState'].lower()}. The "
                                               "creator will not make another one; start it again in the Oracle console.", http=http)
                save(st)
                say(f"our server is {other.get('lifecycleState')}; waiting for it to run")
                return 0
            if not st.get("told_block"):
                st["told_block"] = telegram(f"Sir, the server creator found an A1 server named {other.get('displayName', '?')} "
                                            f"({other.get('lifecycleState', '?').lower()}), so it will not make a second one. "
                                            "If that is the brain's, nothing to do; if not, tell Claude which server the brain should use.",
                                            http=http)
            save(st)
            say(f"an A1 server already exists ({other.get('lifecycleState')}); never a second one; waiting")
            return 0
        body = {"availabilityDomain": AD, "compartmentId": comp, "displayName": "kalpa-brain", "shape": SHAPE,
                "shapeConfig": {"ocpus": 2, "memoryInGBs": 12},
                "sourceDetails": {"sourceType": "image", "imageId": IMAGE, "bootVolumeSizeInGBs": 50},
                "createVnicDetails": {"subnetId": SUBNET, "assignPublicIp": True},
                "metadata": {"ssh_authorized_keys": ssh_keys(http)}}
        if now - st.get("launched_at", 0) < 3600:
            save(st)
            say("Oracle took a server less than an hour ago but the list does not show it yet; no second try")
            return 0
        before, st["launched_at"] = st.get("launched_at", 0), now  # saved before the request: a lost answer or a crash
        save(st)                                                     # after it still waits an hour (second review)
        code, _, d = api(o, "POST", "/instances", body)
        if code == 200:
            save(st)
            say(f"created: Oracle accepted the server ({d.get('lifecycleState', '?')}); its address is taken next run")
            return 0
        msg = str((d or {}).get("message", ""))[:160]
        if code in (400, 401, 403, 404, 409, 429) or "capacity" in msg.lower():  # a clear no: nothing was made
            st["launched_at"] = before
        else:
            say(f"Oracle's answer was unclear (HTTP {code}); the server may exist, so no new try for an hour")
        if code == 429:
            st["pause_until"] = now + PAUSE_429
        refused(st, code in (401, 403, 404), http)
        save(st)
        why = ("no room in Hyderabad yet" if "capacity" in msg.lower() else "too many requests, pausing 30 minutes" if code == 429
               else "not allowed or not found: the permission or the image" if code in (401, 403, 404) else "")
        say(f"try {st['tries']}: Oracle answered HTTP {code} {(d or {}).get('code', '')}: {msg} ({why or 'see the message'})")
        return 0
    except Exception as e:  # noqa: BLE001  one bad run never stops the next
        say(f"no try this run: {type(e).__name__}: {str(e)[:160]}")
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
