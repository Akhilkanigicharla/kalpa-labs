"""The safety half of the measured checks. One function per check number; each returns what is wrong as [[file, line, note]]
(empty = pass), or Look(hits) when a reader must decide, or Na(why) when the product has nothing of the kind."""
import re

CHECKS = {}


class Look(list):
    """Places that may be wrong; only a reader can tell. Never counted as a pass."""


class Na(str):
    """The product has no such thing."""


def check(n):
    def keep(fn):
        CHECKS[n] = fn
        return fn
    return keep


def both(x, *rules):
    return x.eng(rules, x.shipped, False) + x.eng(rules, x.server, True)


def keys(x, files):
    from facts import ENG
    return [[f, x.text(f)[:m.start()].count("\n") + 1, "looks like a real key"] for f in files for m in [ENG.KEY.search(x.text(f))]
            if m and not re.search(r"fake|test|example|dummy|xxxx|0000|1234|abcd", x.text(f)[m.start() - 60:m.end() + 30], re.I)]


@check(1)
def key_in_page(x):
    return keys(x, x.shipped)


@check(2)
def key_in_history(x):
    env = [[f, 1, "a settings file with values is in git"] for f in x.everything if re.search(r"(^|/)\.env(\.(local|prod\w*))?$", f)]
    return env + keys(x, [f for f in x.everything if not f.endswith((".png", ".jpg", ".mp4", ".woff2", ".zip", ".wasm", ".pdf"))])


@check(3)
def settings_named(x):
    names = {}
    for f in x.server + [c for c in x.code if c.endswith(".py")]:
        for n, ln in enumerate(x.text(f).splitlines(), 1):
            for m in re.finditer(r"process\.env\.([A-Z][A-Z0-9_]+)|process\.env\[['\"]([A-Z0-9_]+)|\benv\.([A-Z][A-Z0-9_]{3,})|os\.(?:environ(?:\.get)?[\[(]|getenv\()\s*['\"]([A-Z0-9_]+)", ln):
                names.setdefault(next(g for g in m.groups() if g), [f, n])
    if not names:
        return Na("reads no settings")
    told = "".join(x.text(f) for f in x.tracked if f.endswith((".env.example", "wrangler.toml", ".dev.vars.example")))
    return [[f, n, f"{name} is not explained in any .env.example"] for name, (f, n) in sorted(names.items()) if not re.search(rf"\b{name}\b", told)]


@check(7)
def client_role(x):
    return both(x, "CLIENT-ROLE-TRUST") + x.js("spread-body")


@check(10)
def open_database(x):
    from facts import ENG
    files = [x.root / f for f in x.under(x.p.get("sql", [])) if f.endswith(".sql") and "test" not in f]
    if "SQLite" in "".join(p.read_text(encoding="utf-8")[:3000] for p in files) or any("migrations" in str(p) and "worker" in str(p) for p in files):
        return Na("the database is reached only by our own server (Cloudflare D1), it has no public door")
    return [[f, n, r] for r, f, n in ENG.sql_hits(files)]


def closure(x, start, seen=None):
    """A server file and every file of ours it imports."""
    seen = seen or set()
    if start in seen or start not in x.tracked:
        return seen
    seen.add(start)
    for spec in x.tree["stats"]["imports"].get(start, []):
        if spec.startswith("."):
            parts = start.split("/")[:-1]
            for s in spec.split("/"):
                parts = parts[:-1] if s == ".." else parts if s == "." else parts + [s]
            closure(x, "/".join(parts), seen)
    return seen


def doors(x):
    """Server files a stranger can reach."""
    return [f for f in x.server if re.search(r"export default|exports\.handler|export (async )?function (handler|onRequest)|addEventListener\(.fetch", x.text(f)) and not f.split("/")[-1].startswith("_")
            and not re.search(r"schedule", x.text(f)) and f.endswith((".js", ".mjs", ".ts"))]


@check(12)
def no_limit(x):
    out, unsigned = [], []
    for f in doors(x):
        code = "\n".join(x.text(g) for g in closure(x, f))
        signed = re.search(r"webhook|x-hub-signature|x-razorpay-signature|secret_token", x.text(f), re.I)
        if not re.search(r"\b429\b|rate.?limit|limited\(|overLimit|tooMany|rate_hit", code, re.I):
            (unsigned if signed else out).append([f, 1, "no limit on how often a stranger may call it" + (" (a signed message; the sender sets the rate)" if signed else "")])
    return out


@check(13)
def fake_ip(x):
    return x.eng({"IP-SPOOF"}, x.server, True)


@check(14)
def text_as_code(x):
    hits = [h for h in x.js("html-sink") if not re.search(r"gets ([A-Z][A-Z0-9_]+(, )?)+$", h[2])]
    return Look(hits) if hits else []


@check(15)
def text_as_command(x):
    return both(x, "SQL-STRING", "CMD-INJECTION", "PATH-TRAVERSAL") + x.py("S602", "S605", "S608")


@check(16)
def eval_used(x):
    merges = [h for h in both(x, "PROTO-POLLUTION") if re.search(r"\w\[\w+\]\s*=[^=]", "\n".join(x.text(h[0]).splitlines()[h[1] - 1:h[1] + 14]))]  # writes to a name from outside
    return both(x, "TEMPLATE-INJECTION", "REGEX-FROM-INPUT") + merges + x.ox("no-eval", "eslint(no-eval)") + x.py("S307")


@check(19)
def debug_left(x):
    inner = x.grep(r"(json|reply|send|respond|Response)\(.*\b(e|err|error)\.(stack|message)\b", x.server, note="the inner error text goes out to the caller")
    inner = [h for h in inner if not re.search(r"\b4\d\d\b|e\.status", x.text(h[0]).splitlines()[h[1] - 1])]  # a 4xx carries a message written for the caller
    return x.grep(r"(?i)\bapp\.run\([^)]*debug\s*=\s*True|^\s*DEBUG\s*=\s*True\b|\bsourcemap\s*:\s*(true|['\"]inline)|sourceMappingURL=", x.code) + inner + x.ox("no-debugger", "eslint(no-debugger)") \
        + x.grep(r"\bconsole\.(log|debug)\(", [f for f in x.shipped if f.endswith((".js", ".mjs", ".ts")) and not re.search(r"(^|/)build\.", f)], note="console.log in what the customer gets")


@check(20)
def inner_files(x):
    if x.p.get("ext"):
        return []
    if not re.search(r'publish\s*=\s*"\."', x.conf):
        return []
    home = x.p["home"]
    inner = sorted({f[len(home) + 1:].split("/")[0] for f in x.tracked if f.startswith(home + "/") and re.search(r"(^|/)(test|tests|tools|worker|research|design|dev|security)/|\.md$|package(-lock)?\.json$", f[len(home):])})
    open_ = [d for d in inner if not re.search(rf'from\s*=\s*"/(\*/)?({re.escape(d)}|\*\.{re.escape(d.split(".")[-1])})', x.conf)]
    return Look([[x.p["conf"][0], 1, "published as they are: " + ", ".join(open_)]]) if open_ else []


@check(21)
def test_keys(x):
    return both(x, "DEFAULT-CREDS", "JWT-LITERAL-SECRET")


@check(45)
def stored_token(x):
    url = x.grep(r"[?&](token|key|secret|jwt|session)=\$\{", x.code, note="a secret in a link")
    stored = both(x, "AUTH-TOKEN-STORAGE")
    return stored + url if stored else Look(url) if url else []


@check(46)
def guessable(x):
    return both(x, "WEAK-RANDOM", "WEAK-RANDOM-JS")


@check(54)
def who_has_account(x):
    hits = x.eng({"USER-ENUM"}, x.server, True)
    return Look(hits) if hits else []


@check(55)
def unchecked_token(x):
    return both(x, "JWT-NO-VERIFY", "JWT-ALG")


@check(57)
def plain_password(x):
    weak = x.grep(r"(?i)createHash\(['\"](md5|sha1|sha256)['\"]\)\.update\([^)]*(pin|password|passwd)\b", x.server, note="a plain hash of a password or PIN")
    return both(x, "BCRYPT-CONCAT") + weak


@check(59)
def cookies(x):
    return both(x, "COOKIE-FLAGS", "COOKIE-JS")


@check(61)
def wide_keys(x):
    svc = x.grep(r"service_role|SERVICE_ROLE|SERVICE_KEY", x.shipped, note="the key that can do everything is named in what the customer gets")
    if x.p.get("ext"):
        conf = "\n".join(x.text(f) for f in x.tracked if f.startswith(x.p["home"] + "/wxt.config"))
        block = re.search(r"permissions:\s*\[([^\]]*)\]", conf)
        asked = re.findall(r"['\"]([\w.]+)['\"]", block[1]) if block else []
        code = "\n".join(x.text(f) for f in x.code)
        special = {"activeTab": "activeTab|captureVisibleTab|executeScript", "unlimitedStorage": "indexedDB|openDB|storage", "tabs": r"tabs\."}
        svc += [[x.p["home"] + "/wxt.config.ts", 1, f"asks for '{a}' and no code uses it"] for a in asked if not re.search(special.get(a, re.escape(a) + r"\b"), code)]
    return svc


@check(62)
def unlocked_transport(x):
    return both(x, "TLS-OFF") + x.grep(r"(href|src|fetch\()=?[\"'(]*http://(?!localhost|127\.|www\.w3\.org)", x.code + x.pages, note="a plain http address")


def policies(x):
    return re.findall(r"Content-Security-Policy[\"']?\s*[=:,]?\s*[\"']?([^\n]+)", x.conf + "\n" + "\n".join(x.text(p) for p in x.pages))


@check(63)
def any_script(x):
    if x.p.get("ext"):
        conf = "".join(x.text(f) for f in x.tracked if f.startswith(x.p["home"] + "/wxt.config"))
        return [[x.p["home"] + "/wxt.config.ts", 1, "the extension allows eval"]] if "'unsafe-eval'" in conf.replace("wasm-unsafe-eval", "") else []
    rules = [p for p in policies(x) if "script-src" in p]
    where = (x.p.get("conf") or [x.p["home"]])[0]
    if not rules:
        return [[where, 1, "no content rule for scripts"]]
    return [[where, 1, "scripts typed into the page are allowed ('unsafe-inline')"]] if any("unsafe-inline" in re.split(r"script-src", p)[1].split(";")[0] for p in rules) else []


@check(64)
def headers(x):
    if x.p.get("ext"):
        return Na("opens inside Chrome, which sets its own headers")
    where = (x.p.get("conf") or [x.p["home"]])[0]
    want = ["Strict-Transport-Security", "X-Content-Type-Options", "Referrer-Policy", "Permissions-Policy"]
    out = [[where, 1, f"{h} is missing"] for h in want if h.lower() not in x.conf.lower()]
    return out if re.search(r"frame-ancestors|X-Frame-Options", x.conf) else out + [[where, 1, "a stranger may show our page inside theirs"]]


@check(65)
def open_cors(x):
    out = []
    for f in x.server:
        t = x.text(f)
        if re.search(r"Access-Control-Allow-Origin[\"']?\]?\s*[:,=]\s*[\"']\*", t) and re.search(r"(?i)authorization|cookie", t):
            out.append([f, t[:re.search("Access-Control-Allow-Origin", t).start()].count("\n") + 1, "every website may call an address that reads a login"])
    return Look(out) if out else []


@check(66)
def anywhere(x):
    return x.eng({"OPEN-REDIRECT"}, x.server, True) + x.js("fetch-from-input")


@check(67)
def slow_compare(x):
    return x.eng({"SECRET-EQ"}, x.server, True)


@check(68)
def weak_code(x):
    weak = x.grep(r"(?i)createHash\(['\"](md5|sha1)['\"]\)", x.code, note="md5 or sha1")
    secret = r"(?i)sign|secret|token|passw|\bpin\b"
    lines = lambda h: x.text(h[0]).splitlines()[h[1] - 1]
    return both(x, "CBC-MODE") + [h for h in weak + x.py("S324") if re.search(secret, lines(h))]


@check(69)
def freezing_text(x):
    return both(x, "XXE-ENTITIES")


@check(70)
def cached_private(x):
    return x.eng({"CACHE-POISON"}, x.server, True)


@check(71)
def live_lines(x):
    used = any(re.search(r"WebSocket(Server|Pair)|websockets\.|graphql|@app\.websocket", x.text(f), re.I) for f in x.server)
    sockets = [[f, x.text(f)[:m.start()].count("\n") + 1, "a live connection that does not look at who opens it"] for f in x.server for m in [re.search(r"@app\.websocket\(", x.text(f))]
               if m and not re.search(r"(?i)origin|signature|compare_digest", x.text(f)[m.start():m.start() + 1500])]
    return x.eng({"WS-ORIGIN", "GRAPHQL-ALIASES"}, x.server, True) + sockets if used else Na("no live connections or query language")


@check(72)
def flooded_form(x):
    code = "\n".join(x.text(f) for f in x.pages + x.code)
    return [] if re.search(r"(?i)turnstile|honeypot|botcheck|netlify-honeypot|bot-field|hidden trap", code) else [[(x.pages or x.code or [x.p["home"]])[0], 1, "a form for strangers with no bot check"]]


@check(74)
def fake_payment_message(x):
    out = []
    for f in doors(x):
        if not re.search(r"webhook", f.split("/")[-1], re.I):
            continue
        code = "\n".join(x.text(g) for g in closure(x, f))
        if not re.search(r"timingSafeEqual|verify-webhook-signature|constructEvent|compare_digest|crypto\.subtle\.verify", code):
            out.append([f, 1, "the signature is not checked"])
        if not re.search(r"createHmac|verify-webhook-signature|\.text\(\)|rawBody|event\.body|arrayBuffer", code):
            out.append([f, 1, "the signature is not checked on the exact bytes"])
    return out
