"""python3 00-hq/a1-launcher/test_launcher.py: the server creator against a pretend Oracle, offline."""
import io, json, os, sys, tempfile, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
d = tempfile.mkdtemp()
os.environ["A1_STATE"], os.environ["BRAIN_ENV"] = os.path.join(d, "state.json"), os.path.join(d, "brain.env")
import launcher as L, oci_sign

open(os.environ["BRAIN_ENV"], "w").write("TELEGRAM_BOT_TOKEN=t\nCEO_CHAT_ID=1\n")
os.chmod(os.environ["BRAIN_ENV"], 0o640)  # the brain's own mode; the launcher must keep it
_real_keys = L.ssh_keys
L.ssh_keys = lambda http=None: "ssh-ed25519 " + "A" * 68 + " kalpa"
L.ssh_keys.__wrapped__ = _real_keys
L.ssh_answers = lambda ip, connect=None: True
TEN, COMP = "ocid1.tenancy.oc1..aaaa", "ocid1.compartment.oc1..bbbb"


class Sig:
    def headers(self, method, url, body=b""):
        return {}


ME = "ocid1.instance.oc1.brain"


def auth(work, http=None, run=None):
    return Sig(), TEN, "ap-hyderabad-1", COMP, ME


def oracle(listing=(200, []), launch=(500, {"code": "InternalError", "message": "Out of host capacity."})):
    calls = []

    def http(method, url, headers=None, body=None, timeout=30):
        calls.append((method, url, json.loads(body) if body else None))
        if "api.telegram.org" in url:
            return 200, {}, "{}"
        if "/instances?" in url:
            mine = [{"id": ME, "shape": "VM.Standard.E2.1.Micro", "lifecycleState": "RUNNING"}] if listing[0] == 200 and not NO_ME else []
            return listing[0], {}, json.dumps(listing[1] + mine if listing[0] == 200 else listing[1])
        if "/images?" in url:
            return 200, {}, json.dumps([{"id": "ocid1.image.new"}])
        if url.endswith("/instances"):
            return launch[0], {}, json.dumps(launch[1])
        if "/vnicAttachments?" in url:
            return 200, {}, json.dumps([{"vnicId": "ocid1.vnic.x"}])
        if "/vnics/" in url:
            return 200, {}, json.dumps({"publicIp": "203.0.113.7"})
        return 404, {}, "{}"
    return http, calls


NO_ME = False
ran = []
run = lambda cmd, **k: ran.append(cmd) or type("R", (), {"returncode": 0})()


def go(http, now=1_000_000):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        L.main(http=http, run=run, now=now, auth=auth)
    return out.getvalue()


def reset():
    for p in (os.environ["A1_STATE"],):
        if os.path.exists(p):
            os.remove(p)
    ran.clear()


# 1. Hyderabad full: one launch with exactly the agreed settings, then wait for the next run
http, calls = oracle()
out = go(http)
launch = [c for c in calls if c[0] == "POST" and c[1].endswith("/instances")]
assert len(launch) == 1 and "no room in Hyderabad" in out, out
b = launch[0][2]
assert (b["shape"], b["shapeConfig"], b["availabilityDomain"], b["displayName"]) == (L.SHAPE, {"ocpus": 2, "memoryInGBs": 12}, L.AD, "kalpa-brain")
assert b["sourceDetails"] == {"sourceType": "image", "imageId": L.IMAGE, "bootVolumeSizeInGBs": 50}
assert not [c for c in calls if "/images" in c[1]]  # not covered by the permission, so never asked
assert b["createVnicDetails"]["assignPublicIp"] is True and b["compartmentId"] == COMP  # the brain server's own compartment
assert TEN not in out and COMP not in out  # ids are masked in every line
# both compartments were listed before the try
assert sum("/instances?compartmentId=" in c[1] for c in calls) == 2

# 2. 429: pause 30 minutes, and no call at all inside the pause
reset()
http, calls = oracle(launch=(429, {"code": "TooManyRequests", "message": "Too many requests"}))
assert "pausing 30 minutes" in go(http)
http2, calls2 = oracle()
assert "paused" in go(http2, now=1_000_000 + 600) and not calls2
assert "no room" in go(http2, now=1_000_000 + 1801)

# 3. permission not there yet: the list fails, no launch
reset()
http, calls = oracle(listing=(404, {"code": "NotAuthorizedOrNotFound"}))
out = go(http)
assert "waiting for the permission" in out and not [c for c in calls if c[0] == "POST"], out

# 4. a list that cannot be read: no launch
reset()
http, calls = oracle(listing=(500, {"code": "InternalError"}))
assert "no try" in go(http) and not [c for c in calls if c[0] == "POST"]

# 5. created: Oracle accepts; the next run finds it provisioning and never asks for a second one
reset()
http, calls = oracle(launch=(200, {"lifecycleState": "PROVISIONING"}))
assert "created" in go(http)
a1 = [{"shape": L.SHAPE, "displayName": "kalpa-brain", "lifecycleState": "PROVISIONING", "id": "ocid1.instance.a", "compartmentId": TEN}]
http, calls = oracle(listing=(200, a1))
assert "waiting for it to run" in go(http, now=1_000_700) and not [c for c in calls if c[0] == "POST"]

# 6. already there and running: address saved for the brain, Telegram once, timer off, nothing more ever
a1[0]["lifecycleState"] = "RUNNING"
http, calls = oracle(listing=(200, a1))
out = go(http, now=1_001_300)
assert "done" in out and "203.0.113.7" not in out
assert "A1_HOST=203.0.113.7" in open(os.environ["BRAIN_ENV"]).read()
tg = [c for c in calls if "api.telegram.org" in c[1]]
assert len(tg) == 1 and "203.0.113.7" not in tg[0][2]["text"]
assert ["systemctl", "disable", "--now", "kalpa-a1.timer"] in ran
assert oct(os.stat(os.environ["BRAIN_ENV"]).st_mode)[-3:] == "640"  # owner and mode kept
http, calls = oracle()
assert "already done" in go(http, now=1_002_000) and not calls

# 6b. an A1 that is not ours: never used for the brain, never a second one, Sir told once
reset()
other = [{"shape": L.SHAPE, "displayName": "other-project", "lifecycleState": "RUNNING", "id": "o", "compartmentId": TEN}]
http, calls = oracle(listing=(200, other))
assert "never a second" in go(http) and not [c for c in calls if c[0] == "POST" and c[1].endswith("/instances")]
assert len([c for c in calls if "api.telegram.org" in c[1]]) == 1 and not L.load().get("done")
http, calls = oracle(listing=(200, other))
go(http, now=1_000_700)
assert not [c for c in calls if "api.telegram.org" in c[1]]  # only once

# 6c. ours runs but SSH does not answer yet: the timer stays on and checks again, Sir told once; after six runs it stops
reset()
L.ssh_answers = lambda ip, connect=None: False
a1[0]["lifecycleState"] = "RUNNING"
for n in range(6):
    http, calls = oracle(listing=(200, a1))
    out = go(http, now=1_010_000 + n * 600)
    assert len([c for c in calls if "api.telegram.org" in c[1]]) == (1 if n == 0 else 0), (n, out)
    assert (["systemctl", "disable", "--now", "kalpa-a1.timer"] in ran) == (n == 5), n
L.ssh_answers = lambda ip, connect=None: True

# 6d. brain.env without a final newline is not broken
open(os.environ["BRAIN_ENV"], "w").write("TELEGRAM_BOT_TOKEN=t\nCEO_CHAT_ID=1")
L.set_env("A1_HOST", "203.0.113.9")
assert open(os.environ["BRAIN_ENV"]).read() == "TELEGRAM_BOT_TOKEN=t\nCEO_CHAT_ID=1\nA1_HOST=203.0.113.9\n"

# 6e. the key comes from Oracle's own metadata for this server, first key only, options in front left out
meta_keys = lambda m, u, h=None, b=None, timeout=10: (200, {}, 'no-port-forwarding ssh-ed25519 ' + "A" * 68 + ' first\nssh-rsa ' + "B" * 80 + ' later\n') if u.endswith("/instance/metadata/ssh_authorized_keys") else (404, {}, "")
assert L.ssh_keys.__wrapped__(meta_keys) == "ssh-ed25519 " + "A" * 68
try:
    L.ssh_keys.__wrapped__(lambda m, u, h=None, b=None, timeout=10: (404, {}, "")); raise SystemExit("a missing key was accepted")
except RuntimeError:
    pass

# 7. a terminated A1 does not block a new one
reset()
http, calls = oracle(listing=(200, [{"shape": L.SHAPE, "lifecycleState": "TERMINATED", "id": "x", "compartmentId": TEN}]))
go(http)
assert [c for c in calls if c[0] == "POST" and c[1].endswith("/instances")]

# 7b. a list that answers but does not hold this server is not trusted: no try
reset()
NO_ME = True
http, calls = oracle()
assert "no try" in go(http) and not [c for c in calls if c[0] == "POST"]
NO_ME = False

# 7c. a state file that cannot be read: no try at all
open(os.environ["A1_STATE"], "w").write("{broken")
http, calls = oracle()
assert "cannot be read" in go(http) and not calls

# 7d. Oracle took a server but the list does not show it yet: no second try for an hour
reset()
http, calls = oracle(launch=(200, {"lifecycleState": "PROVISIONING"}))
go(http)
http, calls = oracle()
assert "no second try" in go(http, now=1_000_600) and not [c for c in calls if c[0] == "POST"]

# 7e. an hour of refusals (not allowed or not found): Sir told once, the tries go on
reset()
for n in range(8):
    http, calls = oracle(launch=(404, {"code": "NotAuthorizedOrNotFound", "message": "Authorization failed or requested resource not found."}))
    go(http, now=1_000_000 + n * 600)
    assert len([c for c in calls if "api.telegram.org" in c[1]]) == (1 if n == 5 else 0), n

# 8. a signer's request signature: the body headers are signed for a POST
os.environ.setdefault("OPENSSL_CONF", "/dev/null")
k = os.path.join(d, "k.pem")
open(k, "wb").write(oci_sign.openssl(["genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048"]))
h = oci_sign.Signer("ST$tok", k).headers("POST", "https://iaas.ap-hyderabad-1.oraclecloud.com/20160918/instances", b"{}")
assert 'headers="date (request-target) host content-length content-type x-content-sha256"' in h["authorization"]
assert h["content-length"] == "2" and 'keyId="ST$tok"' in h["authorization"]
# 9. sign-in as the server: a pretend metadata service with a made-up certificate; the token request is signed with it
cert = oci_sign.openssl(["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", os.path.join(d, "leaf.key"), "-days", "1",
                         "-subj", "/CN=x/OU=opc-instance:ocid1.instance.oc1..i/OU=opc-tenant:ocid1.tenancy.oc1..t"]).decode()
leaf = open(os.path.join(d, "leaf.key")).read()
seen = []


def meta(method, url, headers=None, body=None, timeout=30):
    seen.append((method, url, headers, body))
    if "169.254.169.254" in url:
        assert headers == {"Authorization": "Bearer Oracle"}
        part = url.rsplit("/", 1)[1]
        return 200, {}, {"cert.pem": cert, "key.pem": leaf, "intermediate.pem": cert, "canonicalRegionName": "ap-hyderabad-1",
                         "compartmentId": "ocid1.compartment.oc1..c", "id": "ocid1.instance.oc1..me"}[part]
    return 200, {}, json.dumps({"token": "tok123"})


# Round 2 review fixes (31 Dec 2026)
# a. the network card with the public address is taken, not just the first one
def two_cards(method, url, headers=None, body=None, timeout=30):
    if "/vnicAttachments?" in url:
        return 200, {}, json.dumps([{"vnicId": "v1"}, {"vnicId": "v2"}])
    return 200, {}, json.dumps({"publicIp": "203.0.113.9"} if url.endswith("/v2") else {})
o = {"http": two_cards, "signer": Sig(), "region": "ap-hyderabad-1"}
assert L.public_ip(o, {"compartmentId": COMP, "id": "i"}) == "203.0.113.9"
# b. our own server stopped: Sir told once, never a second server
reset()
http, calls = oracle(listing=(200, [{"shape": L.SHAPE, "displayName": "kalpa-brain", "lifecycleState": "STOPPED", "id": "x", "compartmentId": TEN}]))
for t in range(3):
    go(http, now=2_000_000 + t * 600)
assert len([c for c in calls if "api.telegram.org" in c[1]]) == 1 and not [c for c in calls if c[0] == "POST" and c[1].endswith("/instances")]
# c. this server missing from the list counts as a refusal: Sir told once at six, no try
reset()
NO_ME = True
http, calls = oracle()
for t in range(8):
    go(http, now=3_000_000 + t * 600)
assert len([c for c in calls if "api.telegram.org" in c[1]]) == 1 and not [c for c in calls if c[1].endswith("/instances")]
NO_ME = False
# d. no Telegram token: the hour cap alone does not end it, six hours does
reset()
open(os.environ["BRAIN_ENV"], "w").write("CEO_CHAT_ID=1\n")
L.ssh_answers = lambda ip, connect=None: False
run_a1 = [{"shape": L.SHAPE, "displayName": "kalpa-brain", "lifecycleState": "RUNNING", "id": "y", "compartmentId": TEN}]
for t in range(35):
    http, calls = oracle(listing=(200, run_a1))
    go(http, now=4_000_000 + t * 600)
assert not json.load(open(os.environ["A1_STATE"])).get("done")
go(oracle(listing=(200, run_a1))[0], now=4_100_000)
assert json.load(open(os.environ["A1_STATE"]))["done"]


# e. an unclear answer (no capacity message) may have made the server: no second POST for an hour; a capacity no retries
reset()
L.ssh_answers = lambda ip, connect=None: True
http, calls = oracle(launch=(502, {"code": "BadGateway", "message": "upstream"}))
go(http, now=5_000_000)
out = go(http, now=5_000_600)
assert len([c for c in calls if c[0] == "POST" and c[1].endswith("/instances")]) == 1 and "less than an hour" in out
reset()
http, calls = oracle()
go(http, now=6_000_000); go(http, now=6_000_600)
assert len([c for c in calls if c[0] == "POST" and c[1].endswith("/instances")]) == 2


w = oci_sign.private_folder()
sig, ten, reg, comp, me = oci_sign.instance_principal(w, http=meta)
fed = seen[-1]
assert fed[1] == "https://auth.ap-hyderabad-1.oraclecloud.com/v1/x509" and ten == "ocid1.tenancy.oc1..t" and reg == "ap-hyderabad-1"
assert 'keyId="ocid1.tenancy.oc1..t/fed-x509/' in fed[2]["authorization"] and sig.key_id == "ST$tok123"
p = json.loads(fed[3])
assert set(p) == {"certificate", "publicKey", "intermediateCertificates"} and "BEGIN" not in p["certificate"]
assert not os.path.exists(os.path.join(w, "leaf.pem"))  # the server's own key is not kept
assert oct(os.stat(os.path.join(w, "session.pem")).st_mode)[-3:] == "600"
print("a1 launcher: all checks passed")
