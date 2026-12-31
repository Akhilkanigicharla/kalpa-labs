"""Signed Oracle Cloud calls as the server itself (instance principal), with no key or password stored anywhere
(25 Dec 2026, Akhil: create the free 12 GB server by itself whenever Oracle has room). Light on memory: standard library
plus the openssl program that Ubuntu ships, so it fits beside n8n and the brain on the 1 GB box.

How it works (the same steps as Oracle's own SDK, oci/auth/federation_client.py):
  1. read this server's certificate, its key and the intermediate certificate from the metadata service (169.254.169.254);
  2. make a short-lived session key, send its public half to Oracle's auth service signed with the certificate key, and get
     a security token back (it lasts about 20 minutes and is kept only in memory and a private temporary folder);
  3. sign each API call with the session key, keyId "ST$<token>" (Oracle's HTTP signature, version 1)."""
import base64, hashlib, json, os, re, subprocess, tempfile, urllib.error, urllib.parse, urllib.request
from email.utils import formatdate

META = "http://169.254.169.254/opc/v2"


def http(method, url, headers=None, body=None, timeout=30):
    """(status, headers, text). Never raises for an HTTP answer; a network failure is status 0."""
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        return 0, {}, str(e)[:200]


def openssl(args, data=None, run=subprocess.run):
    out = run(["openssl", *args], input=data, capture_output=True, timeout=30)
    if out.returncode != 0:
        raise RuntimeError("openssl " + args[0] + " failed")
    return out.stdout


def pem_body(text):
    return re.sub(r"-----(BEGIN|END) [A-Z ]+-----|\s", "", text)


class Signer:
    def __init__(self, key_id, key_path, run=subprocess.run):
        self.key_id, self.key_path, self.run = key_id, key_path, run

    def headers(self, method, url, body=b""):
        u = urllib.parse.urlsplit(url)
        target = f"{method.lower()} {u.path}" + (f"?{u.query}" if u.query else "")
        h = {"date": formatdate(usegmt=True), "host": u.netloc}
        names = ["date", "(request-target)", "host"]
        if method in ("POST", "PUT", "PATCH"):
            h.update({"content-type": "application/json", "content-length": str(len(body)),
                      "x-content-sha256": base64.b64encode(hashlib.sha256(body).digest()).decode()})
            names += ["content-length", "content-type", "x-content-sha256"]
        text = "\n".join(f"{n}: {target if n == '(request-target)' else h[n]}" for n in names)
        sig = base64.b64encode(openssl(["dgst", "-sha256", "-sign", self.key_path], text.encode(), self.run)).decode()
        h["authorization"] = (f'Signature version="1",keyId="{self.key_id}",algorithm="rsa-sha256",'
                              f'headers="{" ".join(names)}",signature="{sig}"')
        return h


def instance_principal(work, http=http, run=subprocess.run):
    """(signer, tenancy id, region, this server's compartment id, this server's own id). work is a private folder."""
    mh = {"Authorization": "Bearer Oracle"}
    got = {}
    for name, path in (("cert", "/identity/cert.pem"), ("key", "/identity/key.pem"), ("inter", "/identity/intermediate.pem"),
                       ("region", "/instance/canonicalRegionName"), ("comp", "/instance/compartmentId"), ("me", "/instance/id")):
        st, _, text = http("GET", META + path, mh, timeout=10)
        if st != 200:
            raise RuntimeError(f"metadata {path} answered HTTP {st}")
        got[name] = text.strip()
    leaf_key = os.path.join(work, "leaf.pem")
    with open(os.open(leaf_key, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(got["key"] + "\n")
    subject = openssl(["x509", "-noout", "-subject", "-nameopt", "RFC2253"], got["cert"].encode(), run).decode()
    m = re.search(r"opc-(?:tenant|identity):(ocid1\.tenancy\.[\w.-]+)", subject)
    if not m:
        raise RuntimeError("the certificate names no tenancy")
    tenancy = m.group(1)
    fp = openssl(["x509", "-noout", "-fingerprint", "-sha1"], got["cert"].encode(), run).decode().strip().split("=")[-1].upper()
    session = os.path.join(work, "session.pem")
    with open(os.open(session, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        f.write(openssl(["genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048"], None, run))
    pub = openssl(["pkey", "-in", session, "-pubout"], None, run).decode()
    body = json.dumps({"certificate": pem_body(got["cert"]), "publicKey": pem_body(pub),
                       "intermediateCertificates": [pem_body(got["inter"])]}).encode()
    url = f"https://auth.{got['region']}.oraclecloud.com/v1/x509"
    fed = Signer(f"{tenancy}/fed-x509/{fp}", leaf_key, run)
    st, _, text = http("POST", url, fed.headers("POST", url, body), body)
    os.remove(leaf_key)
    if st != 200:
        raise RuntimeError(f"Oracle's auth service answered HTTP {st}")
    return Signer("ST$" + json.loads(text)["token"], session, run), tenancy, got["region"], got["comp"], got["me"]


def private_folder():
    return tempfile.mkdtemp(prefix="kalpa-a1-")
