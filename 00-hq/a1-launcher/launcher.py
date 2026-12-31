#!/usr/bin/env python3
"""Creates the free Oracle server kalpa-brain once, whenever Hyderabad has room (25 Dec 2026, Akhil: "whenever it is
available it will create, after that share the IP address to the brain"). Runs every 10 minutes from kalpa-a1.timer on
the brain's server (129.159.237.246), signed in as that server (oci_sign.py): no key or password anywhere.

Rules, in order, on every run:
  * done before: switch the timer off and stop;
  * a pause is set (30 minutes after Oracle says "too many requests"): stop;
  * list the servers in the tenancy and in this server's compartment; a list that fails means no try;
  * any VM.Standard.A1.Flex in any state but TERMINATED means never create another: if it is running, take its address;
  * otherwise ask for exactly one: kalpa-brain, AD-1, 2 OCPU, 12 GB, 50 GB boot volume, public IP, the n8n subnet,
    Ubuntu 24.04 aarch64, this server's own SSH public keys. Free tier only: Oracle's free A1 allowance is 4 OCPU and
    24 GB, so this uses half of it.
When the server exists: its IP goes to /etc/kalpa/brain.env as A1_HOST (owner-only, never the repo), port 22 is
checked, Sir gets one Telegram line, and the timer switches itself off for good. Logs never show an IP or an OCID."""
import json, os, re, shutil, socket, subprocess, sys, time

import oci_sign

STATE = os.environ.get("A1_STATE", "/var/lib/kalpa-a1/state.json")
ENV = os.environ.get("BRAIN_ENV", "/etc/kalpa/brain.env")
SHAPE = "VM.Standard.A1.Flex"
AD = "InEH:AP-HYDERABAD-1-AD-1"
SUBNET = "ocid1.subnet.oc1.ap-hyderabad-1.aaaaaaaajc3hn7eyzyxcn37imbc4bbb3n3cefoiv5uckmh7wcht6flsxiosa"
IMAGE = "ocid1.image.oc1.ap-hyderabad-1.aaaaaaaahanfxvzochplaqwhktvpmxglwbpifqxqyrjtdyipgtcg47gacpva"  # 24.04 aarch64, Nov 2026
PAUSE_429 = 30 * 60


def say(msg):
    msg = re.sub(r"ocid1\.[\w.-]+", "ocid1.…", msg)
    print(re.sub(r"\b\d{1,3}(\.\d{1,3}){3}\b", "x.x.x.x", msg), flush=True)


def load():
    try:
        with open(STATE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".new"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(st, f)
    os.replace(tmp, STATE)


def ssh_keys(path="/home/ubuntu/.ssh/authorized_keys"):
    with open(path) as f:
        keys = [ln.strip() for ln in f if re.match(r"^(ssh-(rsa|ed25519)|ecdsa-sha2-\S+) [A-Za-z0-9+/=]{60,}", ln.strip())]
    if not keys:
        raise RuntimeError("no SSH public key in authorized_keys")
    return "\n".join(keys)


def api(o, method, path, body=None):
    url = f"https://iaas.{o['region']}.oraclecloud.com/20160918{path}"
    data = json.dumps(body).encode() if body is not None else b""
    st, h, text = o["http"](method, url, o["signer"].headers(method, url, data), data or None)
    try:
        return st, h, json.loads(text) if text else {}
    except ValueError:
        return st, h, {"message": text[:200]}


def list_a1(o):
    """Every A1 server that is not terminated, or None when a list could not be read."""
    found = []
    for comp in dict.fromkeys([o["tenancy"], o["comp"]]):
        page = ""
        for _ in range(20):
            st, h, d = api(o, "GET", f"/instances?compartmentId={comp}&limit=100" + (f"&page={page}" if page else ""))
            if st != 200 or not isinstance(d, list):
                return None, st, d
            found += [i for i in d if i.get("shape") == SHAPE and i.get("lifecycleState") != "TERMINATED"]
            page = (h.get("opc-next-page") or h.get("Opc-Next-Page") or "")
            if not page:
                break
    return found, 200, None


def image_id(o):
    q = "operatingSystem=Canonical%20Ubuntu&operatingSystemVersion=24.04&shape=VM.Standard.A1.Flex&sortBy=TIMECREATED&sortOrder=DESC&limit=1"
    st, _, d = api(o, "GET", f"/images?compartmentId={o['tenancy']}&{q}")
    return d[0]["id"] if st == 200 and isinstance(d, list) and d else IMAGE


def public_ip(o, inst):
    st, _, att = api(o, "GET", f"/vnicAttachments?compartmentId={inst['compartmentId']}&instanceId={inst['id']}")
    if st != 200 or not att:
        return ""
    st, _, vnic = api(o, "GET", f"/vnics/{att[0]['vnicId']}")
    return vnic.get("publicIp", "") if st == 200 else ""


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
            lines = [ln for ln in f if not ln.startswith(key + "=")]
    lines.append(f"{key}={value}\n")
    with open(os.open(ENV + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.writelines(lines)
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


def finish(st, o, inst, run):
    ip = public_ip(o, inst)
    if not ip:
        say("the server exists but has no public address yet; looking again next run")
        return 0
    set_env("A1_HOST", ip)
    ok = ssh_answers(ip)
    st.update(done=True, ssh=ok, at=int(time.time()), instance_state=inst.get("lifecycleState"))
    save(st)
    sent = telegram("Sir, the free Oracle server kalpa-brain is ready: 2 cores, 12 GB, 50 GB disk. "
                    + ("It answers on SSH. " if ok else "It does not answer on SSH yet. ")
                    + "Next the brain installs its own model there. The permission you gave the launcher can now be removed.", http=o["http"])
    say(f"done: server saved for the brain, ssh {'answers' if ok else 'not yet'}, Telegram {'sent' if sent else 'not sent'}")
    run(["systemctl", "disable", "--now", "kalpa-a1.timer"], capture_output=True)
    return 0


def main(http=oci_sign.http, run=subprocess.run, now=None, auth=oci_sign.instance_principal):
    now = now or time.time()
    st = load()
    if st.get("done"):
        run(["systemctl", "disable", "--now", "kalpa-a1.timer"], capture_output=True)
        say("already done; timer off")
        return 0
    if now < st.get("pause_until", 0):
        say(f"paused after 'too many requests' for {int(st['pause_until'] - now)} more seconds")
        return 0
    work = oci_sign.private_folder()
    try:
        signer, tenancy, region, comp = auth(work, http=http, run=run)
        o = {"http": http, "signer": signer, "tenancy": tenancy, "region": region, "comp": comp}
        st["tries"] = st.get("tries", 0) + 1
        a1, code, d = list_a1(o)
        if a1 is None:
            if code == 429:
                st["pause_until"] = now + PAUSE_429
            save(st)
            say(f"no try: the server list answered HTTP {code} {(d or {}).get('code', '')}"
                + (" (waiting for the permission)" if code in (401, 403, 404) else ""))
            return 0
        if a1:
            running = [i for i in a1 if i.get("lifecycleState") == "RUNNING"]
            if running:
                return finish(st, o, running[0], run)
            save(st)
            say(f"an A1 server already exists ({a1[0].get('lifecycleState')}); never a second one; waiting for it")
            return 0
        body = {"availabilityDomain": AD, "compartmentId": tenancy, "displayName": "kalpa-brain", "shape": SHAPE,
                "shapeConfig": {"ocpus": 2, "memoryInGBs": 12},
                "sourceDetails": {"sourceType": "image", "imageId": image_id(o), "bootVolumeSizeInGBs": 50},
                "createVnicDetails": {"subnetId": SUBNET, "assignPublicIp": True},
                "metadata": {"ssh_authorized_keys": ssh_keys()}}
        code, _, d = api(o, "POST", "/instances", body)
        if code == 200:
            st["launched_at"] = now
            save(st)
            say(f"created: Oracle accepted the server ({d.get('lifecycleState', '?')}); its address is taken next run")
            return 0
        msg = str((d or {}).get("message", ""))[:160]
        if code == 429:
            st["pause_until"] = now + PAUSE_429
        save(st)
        why = ("no room in Hyderabad yet" if "capacity" in msg.lower() else "too many requests, pausing 30 minutes" if code == 429
               else "waiting for the permission" if code in (401, 403, 404) else "")
        say(f"try {st['tries']}: Oracle answered HTTP {code} {(d or {}).get('code', '')}: {msg} ({why or 'see the message'})")
        return 0
    except Exception as e:  # noqa: BLE001  one bad run never stops the next
        say(f"no try this run: {type(e).__name__}: {str(e)[:160]}")
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
