"""Tests for eng_check world ids (A328): b1–b7 expand, unknown names exit 2, b2 covers the three apps with 0 FAIL."""
import pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import eng_check as e

TOOL = str(pathlib.Path(__file__).parent / "eng_check.py")


def test_groups_cover_only_known_worlds():
    for gid, names in e.GROUPS.items():
        assert names and all(n in e.WORLDS for n in names), gid
    assert set(e.WORLDS) <= {n for v in e.GROUPS.values() for n in v}   # every world reachable by an id


def test_expand():
    assert e.expand(["b2"]) == ["jobcard", "jyotish", "photo-studio", "bhasha-kids", "thali"]
    assert e.expand(["jobcard", "b2"]) == ["jobcard", "jyotish", "photo-studio", "bhasha-kids", "thali"]   # no duplicates
    assert e.expand([]) == list(e.WORLDS)


def test_unknown_world_exits_2_with_message():
    r = subprocess.run([sys.executable, TOOL, "b9"], capture_output=True, text=True)
    assert r.returncode == 2 and "unknown world 'b9'" in r.stderr and "b2" in r.stderr


def test_b2_apps_have_no_fail():
    for n in ["jyotish", "photo-studio", "bhasha-kids"]:
        res = e.run(n)
        assert res and not [x for x in res if x[1] == "FAIL"], (n, res)


def test_noopener_either_order():   # A392 (4): rel before target is fine
    assert not e.blank_without_noopener('<a rel="noopener" target="_blank" href="x">')
    assert not e.blank_without_noopener('<a target="_blank" rel="noopener noreferrer" href="x">')
    assert e.blank_without_noopener('<a target="_blank" href="x">y</a><a rel="noopener">z</a>')


# ---- login safety rules, moved from 00-hq/quality/eng_audit.py (A267; reel "20 vibe-coded login mistakes", 13 Nov)
def _hits(tmp_path, name, text, server):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return sorted(e.login_hits(p, server))


def test_login_safety_js(tmp_path):
    assert _hits(tmp_path, "app.js", "localStorage.setItem('access_token', t);\nlocalStorage.setItem('theme', 'dark');\n"
                 "const admin = { password: 'admin123' };\n", server=False) == [("AUTH-TOKEN-STORAGE", 1), ("DEFAULT-CREDS", 3)]
    assert _hits(tmp_path, "login.js", "const u = jwt.decode(token);\nconst s = jwt.sign(p, 'secret');\nif (body.isAdmin) grant();\n"
                 "return res.json({ sent: true, otp });\nreturn res.json({ sent: true });\n", server=True) == [
        ("CLIENT-ROLE-TRUST", 3), ("JWT-LITERAL-SECRET", 2), ("JWT-NO-VERIFY", 1), ("SECRET-IN-RESPONSE", 4)]


def test_jwt_verified_elsewhere_is_fine(tmp_path):
    assert _hits(tmp_path, "me.js", "const claims = jwt.verify(token, process.env.JWT_KEY);\n"
                 "const h = jwt.decode(token, {complete: true});\n", server=True) == []


def test_login_safety_py(tmp_path):
    assert _hits(tmp_path, "auth.py", "import jwt, os\na = jwt.decode(t, options={'verify_signature': False})\n"
                 "b = jwt.decode(t, os.environ['K'], algorithms=['HS256'])\nc = jwt.encode(p, 'secret')\n", server=True) == [
        ("JWT-LITERAL-SECRET", 4), ("JWT-NO-VERIFY", 2)]


def test_user_enum_and_weak_codes(tmp_path):
    assert _hits(tmp_path, "reset.js", "if (!u) return res.status(404).json({ error: 'Email not found' });\n"
                 "return res.json({ msg: 'If this email is registered, we sent a link' });\n", server=True) == [("USER-ENUM", 1)]
    assert _hits(tmp_path, "toast.js", "toast('User not found');\n", server=False) == []   # browser copy: not flagged
    assert _hits(tmp_path, "login.py", "from fastapi import FastAPI\nimport random, secrets\notp = random.randint(100000, 999999)\n"
                 "otp2 = secrets.randbelow(10**6)\npick = random.choice(colours)\n"
                 "raise HTTPException(404, 'This phone number is not registered')\n", server=True) == [("USER-ENUM", 6), ("WEAK-RANDOM", 3)]


def test_waiver_and_comments_skip(tmp_path):
    assert _hits(tmp_path, "w.js", "// localStorage.setItem('token', t)\n"
                 "localStorage.setItem('token', t); // eng-check: ok demo page, no real login\n", server=False) == []


def test_login_row_severity(tmp_path):
    (tmp_path / "a.js").write_text("if (!u) return res.json({ error: 'Email not found' });\n", encoding="utf-8")
    assert e.login_row([], [tmp_path / "a.js"])[1] == "WARN"          # USER-ENUM alone is medium
    (tmp_path / "b.js").write_text("const s = jwt.sign(p, 'secret');\n", encoding="utf-8")
    row = e.login_row([], [tmp_path / "b.js"])
    assert row[0].startswith("Authentication") and row[1] == "FAIL" and "JWT-LITERAL-SECRET" in row[2]
    assert e.login_row([], [])[1] == "PASS"


def test_net_timeout_per_call(tmp_path):   # A428: one untimed fetch in a file that also has a timed one
    f = tmp_path / "_lib.js"
    f.write_text("const a = await fetch(u, {\n  method: 'POST',\n  signal: AbortSignal.timeout(5000),\n});\n"
                 "const b = await fetch(u, { method: 'POST' });\n"
                 "// fetch(u) in a comment\n"
                 "async function fetch(x) {}\n"
                 "obj.fetch(u);\n"
                 "const c = await fetch(u, opts); // eng-check: ok opts carries the signal\n"
                 "const d = fetch(`${x}/y`, { headers: { a: `${t}` } }).catch(() => {});\n", encoding="utf-8")
    assert e.untimed_fetches(f) == [5, 10]
    row = e.timeout_row([f])
    assert row[0].startswith("Timeouts") and row[1] == "FAIL" and "_lib.js:5" in row[2]
    assert e.timeout_row([])[1] == "PASS"


# ---- A428 part 2: Supabase SQL rules from eng_audit (RLS-MISSING, VIEW-DEFINER, DEFINER-SEARCH-PATH)
def test_sql_rules(tmp_path):
    a = tmp_path / "schema.sql"
    a.write_text("create table public.shops (id int);\n"
                 "create table if not exists notes (id int);\n"
                 "create table private.audit (id int);\n"
                 "-- create table commented (id int);\n"
                 "create view v_open as select 1;\n"
                 "create or replace view v_ok with (security_invoker = on) as select 1;\n"
                 "create function f_bad() returns int language sql security definer as $$ select 1 $$;\n"
                 "create function f_ok() returns int language sql security definer set search_path = public, pg_temp as $$ select 1 $$;\n",
                 encoding="utf-8")
    b = tmp_path / "0002_rls.sql"   # RLS switched on in a later migration counts
    b.write_text("alter table public.shops enable row level security;\n", encoding="utf-8")
    hits = e.sql_hits([a, b])
    assert ("RLS-MISSING", "schema.sql", 2) in hits and not [h for h in hits if h[0] == "RLS-MISSING" and h[2] != 2]
    assert ("VIEW-DEFINER", "schema.sql", 5) in hits and len([h for h in hits if h[0] == "VIEW-DEFINER"]) == 1
    assert ("DEFINER-SEARCH-PATH", "schema.sql", 7) in hits and len([h for h in hits if h[0] == "DEFINER-SEARCH-PATH"]) == 1
    row = e.sql_row([a, b])
    assert row[1] == "FAIL" and "RLS-MISSING schema.sql:2" in row[2]
    assert e.sql_row([b])[1] == "PASS" and e.sql_row([]) is None


def test_real_sql_has_no_fail():
    for n, folder in e.SQL.items():
        row = e.sql_row(e.files(folder, {".sql"}))
        assert row and row[1] == "PASS", (n, row)


def test_ci_rules(tmp_path):
    bad = tmp_path / "bad.yml"
    bad.write_text("on:\n  pull_request_target:\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n"
                   "      - uses: someone/tool@v2\n"
                   "      - run: echo \"${{ github.event.issue.title }}\"\n"
                   "      - run: echo ${{ secrets.TOKEN }}\n"
                   "  call:\n    uses: ./.github/workflows/x.yml\n", encoding="utf-8")
    good = tmp_path / "good.yml"
    good.write_text("on: push\npermissions:\n  contents: read\njobs:\n  build:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n"
                    "    steps:\n      - uses: actions/checkout@v4\n"
                    "      - uses: someone/tool@" + "a" * 40 + "\n"
                    "      - env:\n          T: ${{ github.event.issue.title }}\n        run: echo \"$T\"\n", encoding="utf-8")
    hits = e.ci_hits([bad, good])
    rules = {h[0] for h in hits}
    assert rules == {"CI-PERMISSIONS", "CI-PR-TARGET", "CI-TIMEOUT", "CI-UNPINNED-ACTION", "CI-SCRIPT-INJECTION", "CI-ECHO-SECRET"}, hits
    assert all(h[1] == "bad.yml" for h in hits), hits   # env: route, SHA pins, first-party actions and timeouts pass
    assert ("CI-TIMEOUT", "bad.yml", 4) in hits and len([h for h in hits if h[0] == "CI-TIMEOUT"]) == 1   # reusable 'call' job is exempt
    assert ("CI-UNPINNED-ACTION", "bad.yml", 7) in hits and ("CI-SCRIPT-INJECTION", "bad.yml", 8) in hits
    assert e.ci_row([bad])[1] == "FAIL" and e.ci_row([good])[1] == "PASS" and e.ci_row([]) is None


def test_cron_needs_concurrency_lock(tmp_path):   # A474, checklist row 114: a scheduled workflow never runs twice at once
    base = "permissions:\n  contents: read\njobs:\n  go:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n      - run: echo hi\n"
    cron = "on:\n  schedule:\n    - cron: '0 * * * *'\n"
    bad = tmp_path / "cron.yml"
    bad.write_text(cron + base, encoding="utf-8")
    top = tmp_path / "top.yml"
    top.write_text(cron + "concurrency: { group: top, cancel-in-progress: false }\n" + base, encoding="utf-8")
    job = tmp_path / "job.yml"
    job.write_text(cron + base.replace("    timeout-minutes: 5\n", "    timeout-minutes: 5\n    concurrency: job\n"), encoding="utf-8")
    push = tmp_path / "push.yml"
    push.write_text("on: push\n" + base, encoding="utf-8")
    hits = e.ci_hits([bad, top, job, push])
    assert hits == [("CI-CRON-LOCK", "cron.yml", 1)], hits


def test_real_workflows_have_no_fail():
    row = e.ci_row(e.files(".github/workflows", {".yml", ".yaml"}))
    assert row and row[1] == "PASS", row


def test_web_rules(tmp_path):
    bad = tmp_path / "fn.js"
    bad.write_text("export default async (req) => {\n"
                   "  console.log('key', process.env.OPENAI_API_KEY);\n"
                   "  console.log(req.headers.get('Authorization'));\n"
                   "  document.cookie = 'sid=' + id;\n"
                   "  return new Response('', { headers: { 'Set-Cookie': `sid=${id}; Path=/`,\n"
                   "    'Location': new URL(req.url).searchParams.get('next') } });\n}\n", encoding="utf-8")
    good = tmp_path / "ok.js"
    good.write_text("export default async (req) => {\n"
                    "  console.log('key set:', Boolean(process.env.OPENAI_API_KEY));\n"
                    "  if (document.cookie === '') {}\n"
                    "  return new Response('', { headers: { 'Set-Cookie': `sid=${id}; HttpOnly; Secure;\n"
                    "    SameSite=Lax; Path=/`, 'Location': '/thanks' } });\n}\n", encoding="utf-8")
    hits = e.web_hits(bad, True)
    assert {r for r, _ in hits} == {"COOKIE-FLAGS", "COOKIE-JS", "LOG-SECRET", "OPEN-REDIRECT"}, hits
    assert ("LOG-SECRET", 2) in hits and ("LOG-SECRET", 3) in hits and ("OPEN-REDIRECT", 6) in hits
    assert e.web_hits(good, True) == []
    assert {r for r, _ in e.web_hits(bad, False)} == {"COOKIE-JS", "LOG-SECRET"}   # server-only rules skip browser code
    assert e.web_row([], [bad])[1] == "FAIL" and e.web_row([good], [good])[1] == "PASS"



def test_injection_rules(tmp_path):   # A428 rules 14-17, JS + Python, one bad line each and safe twins
    bad = tmp_path / "bad.js"
    bad.write_text("export default async (req) => {\n"
                   "  const f = fs.readFileSync('/data/' + req.query.name);\n"
                   "  const a = new https.Agent({ rejectUnauthorized: false });\n"
                   "  await db.query(`select * from users where id = ${req.query.id}`);\n"
                   "  execSync(`convert ${req.query.file} out.png`);\n}\n", encoding="utf-8")
    good = tmp_path / "ok.js"
    good.write_text("export default async (req) => {\n"
                    "  const f = fs.readFileSync(path.join(DIR, 'menu.json'));\n"
                    "  const a = new https.Agent({ rejectUnauthorized: true });\n"
                    "  await db.query('select * from users where id = $1', [id]);\n"
                    "  execFile('convert', [name, 'out.png']);\n}\n", encoding="utf-8")
    hits = e.web_hits(bad, True, e.INJ)
    assert hits == [("PATH-TRAVERSAL", 2), ("TLS-OFF", 3), ("SQL-STRING", 4), ("CMD-INJECTION", 5)], hits
    assert e.web_hits(good, True, e.INJ) == []
    assert ("PATH-TRAVERSAL", 2) not in e.web_hits(bad, False, e.INJ)   # browser code has no file system
    assert e.inj_row([], [bad])[1] == "FAIL" and e.inj_row([good], [good])[1] == "PASS"
    badpy = tmp_path / "bad.py"
    badpy.write_text("def view(request):\n"
                     "    data = open(request.args['name']).read()\n"
                     "    r = requests.get(URL, verify=False, timeout=10)\n"
                     "    cur.execute(f\"select * from t where id = {uid}\")\n"
                     "    os.system('rm ' + name)\n", encoding="utf-8")
    goodpy = tmp_path / "ok.py"
    goodpy.write_text("def view(request):\n"
                      "    data = open(BASE / 'menu.json', encoding='utf-8').read()\n"
                      "    r = requests.get(URL, timeout=10)\n"
                      "    cur.execute('select * from t where id = %s', (uid,))\n"
                      "    # os.system('rm ' + name) is banned\n"
                      "    subprocess.run(['rm', name], check=True)\n", encoding="utf-8")
    hits = e.web_hits(badpy, True, e.INJ_PY)
    assert hits == [("PATH-TRAVERSAL", 2), ("TLS-OFF", 3), ("SQL-STRING", 4), ("CMD-INJECTION", 5)], hits
    assert e.web_hits(goodpy, True, e.INJ_PY) == []
    assert e.inj_row([], [goodpy], e.INJ_PY)[1] == "PASS"

def test_user_break_rules(tmp_path):   # rows 114-123 (17 Dec 2026 reels): one bad file per rule and a safe twin
    def f(name, text):
        q = tmp_path / name
        q.write_text(text, encoding="utf-8")
        return q
    rows = lambda browser, server, pages=(): {r[0].split(" (")[0]: r[1] for r in e.users_rows(browser, server, pages)}
    bad = rows([f("ui.js", "const ok = /^[a-zA-Z ]+$/.test(name);\nconst em = /^[^@]+@[^@]+\\.[a-z]{2,4}$/;")],
               [f("api.js", "const r = await db(`users?email=eq.${email}`);\n"
                            "headers['Access-Control-Allow-Origin'] = '*'; const a = event.headers.authorization;\n"
                            "app.run(debug=True)")],
               [f("up.html", '<input type="file" accept="image/jpeg,image/png">')])
    assert bad == {"Email Normalisation": "WARN", "Real Names": "WARN", "Relay and Alias Emails": "WARN",
                   "CORS Lockdown": "WARN", "Debug Mode Off in Production": "FAIL", "Phone Photo Uploads": "WARN"}, bad
    good = rows([f("ui2.js", "const ok = name.trim().length > 0 && name.length < 80;\nconst em = /^[^@]+@[^@]+\\.[^@]{2,}$/;")],
                [f("api2.js", "const r = await db(`users?email=eq.${email.trim().toLowerCase()}`);\n"
                              "const pub = { 'Access-Control-Allow-Origin': '*' };   // website chat, no login\n")],
                [f("up2.html", '<input type="file" accept="image/*">'), f("up3.html", '<input type="file" accept="image/jpeg,image/heic">')])
    assert set(good.values()) == {"PASS"}, good
    sql = f("b.sql", "insert into storage.buckets (id, name, public) values ('kits', 'kits', true);\n")
    assert ("STORAGE-PUBLIC", "b.sql", 1) in e.sql_hits([sql])
    assert not [h for h in e.sql_hits([f("c.sql", "insert into storage.buckets (id, name, public) values ('kits', 'kits', false);\n")]) if h[0] == "STORAGE-PUBLIC"]



def test_key_pattern_catches_prefixed_sk_keys():   # 22 Dec 2026 reel: anyone can search DevTools for "sk-"
    for k in ["sk-or-v1-" + "0a" * 32, "sk-proj-" + "Ab1" * 10, "sk-ant-api03-" + "x9" * 15, "sk-" + "A1b2" * 6]:
        assert e.KEY.search(f"const key = '{k}';"), k
    for word in ["task-management-for-the-whole-team", "risk-assessment-for-the-whole-company", "ask-claude-to-review-everything"]:
        assert not e.KEY.search(word), word

def test_source_maps_rule(tmp_path):   # row 144 (22 Dec 2026 anti-clone reel): inline or Next.js production maps are debug output too
    rows = lambda server: {r[0].split(" (")[0]: r[1] for r in e.users_rows([], server)}
    for i, text in enumerate(["export default { build: { sourcemap: 'inline' } }", "module.exports = { productionBrowserSourceMaps: true }"]):
        q = tmp_path / f"cfg{i}.js"
        q.write_text(text, encoding="utf-8")
        assert rows([q])["Debug Mode Off in Production"] == "FAIL", text
    ok = tmp_path / "cfg_ok.js"
    ok.write_text("export default { build: { sourcemap: false } }\n", encoding="utf-8")
    assert rows([ok])["Debug Mode Off in Production"] == "PASS"

def test_pentest_rules(tmp_path):   # rows 124-143 (18 Dec 2026 reel "20 pen-test level ways a stranger hacks your app")
    def f(name, text):
        q = tmp_path / name
        q.write_text(text, encoding="utf-8")
        return q
    bad = f("api.js", "const ip = req.headers['x-forwarded-for'].split(',')[0];\n"
                      "const host = req.headers['x-forwarded-host'];\n"
                      "const resetToken = Math.random().toString(36).slice(2);\n"
                      "const re = new RegExp(req.query.q);\n"
                      "const fn = new Function('return ' + body.expr);\n"
                      "const h = await bcrypt.hash(userId + username + password, 10);\n"
                      "const d = crypto.createDecipheriv('aes-256-cbc', k, iv);\n"
                      "const doc = libxml.parseXml(x, { noent: true });\n"
                      "if (signature === expected) ok();\n"
                      "const claims = jwt.verify(token, key);\n"
                      "const wss = new WebSocketServer({ port: 8080 });\n"
                      "function deepMerge(a, b) { for (const k in b) a[k] = typeof b[k] === 'object' ? deepMerge(a[k] || {}, b[k]) : b[k]; return a; }\n")
    hits = sorted(e.web_hits(bad, True, e.PENTEST) + e.pentest_file_hits(bad), key=lambda h: h[1])
    assert [r for r, _ in hits] == ["IP-SPOOF", "CACHE-POISON", "WEAK-RANDOM-JS", "REGEX-FROM-INPUT", "TEMPLATE-INJECTION", "BCRYPT-CONCAT",
                                    "CBC-MODE", "XXE-ENTITIES", "SECRET-EQ", "JWT-ALG", "WS-ORIGIN", "PROTO-POLLUTION"], hits
    assert e.pentest_row([], [bad])[1] == "FAIL"
    good = f("ok.js", "const ip = context.ip || req.headers.get('x-nf-client-connection-ip') || 'unknown';\n"
                      "const resetToken = crypto.randomBytes(32).toString('hex');\n"
                      "const leaf = Math.random() * 6;   // animation only\n"
                      "const re = new RegExp(`^${MON}$`);\n"
                      "const h = await bcrypt.hash(password, 10);\n"
                      "const d = crypto.createDecipheriv('aes-256-gcm', k, iv);\n"
                      "if (x.length === y.length && timingSafeEqual(x, y)) ok();\n"
                      "const claims = jwt.verify(token, key, { algorithms: ['RS256'] });\n"
                      "const wss = new WebSocketServer({ port: 8080, verifyClient: (i) => ALLOWED.has(i.origin) });\n"
                      "function deepMerge(a, b) { for (const k in b) { if (k === '__proto__' || k === 'constructor') continue; a[k] = b[k]; } return a; }\n")
    assert e.web_hits(good, True, e.PENTEST) == [] and e.pentest_file_hits(good) == []
    assert e.pentest_row([good], [good])[1] == "PASS"
    assert ("IP-SPOOF", 1) not in e.web_hits(bad, False, e.PENTEST)   # browser code can't read request headers
    badpy = f("view.py", "from lxml import etree\nip = request.headers['X-Forwarded-For']\n"
                         "html = render_template_string(request.args['t'])\nc = AES.new(k, AES.MODE_CBC, iv)\n"
                         "claims = jwt.decode(tok, key)\ndoc = etree.fromstring(body)\nif digest == want: ok()\n")
    hits = sorted(e.web_hits(badpy, True, e.PENTEST_PY) + e.pentest_file_hits(badpy), key=lambda h: h[1])
    assert [r for r, _ in hits] == ["IP-SPOOF", "TEMPLATE-INJECTION", "CBC-MODE", "JWT-ALG", "XXE-ENTITIES", "SECRET-EQ"], hits
    goodpy = f("ok.py", "from lxml import etree\nparser = etree.XMLParser(resolve_entities=False, no_network=True)\n"
                        "claims = jwt.decode(tok, key, algorithms=['HS256'])\nif hmac.compare_digest(digest, want): ok()\n")
    assert e.web_hits(goodpy, True, e.PENTEST_PY) == [] and e.pentest_file_hits(goodpy) == []


def test_pentest_rules_pass_on_every_world():   # the fixes of 18 Dec 2026 (BotBhai IP header) keep every world clean
    for n in e.WORLDS:
        for row in e.run(n):
            if row[0].startswith("Pen-test"):
                assert row[1] != "FAIL", (n, row)

if __name__ == "__main__":   # CI runs this file with plain python3 (quality.yml), so give tmp_path tests a folder
    import inspect, tempfile
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        if "tmp_path" in inspect.signature(fn).parameters:
            with tempfile.TemporaryDirectory() as d:
                fn(pathlib.Path(d))
        else:
            fn()
    print(f"eng_check tests: {len(tests)} passed")


def test_python_safety_rules(tmp_path):   # A428 rules 18-20 (UNSAFE-LOAD, TEXT-ENCODING, NAIVE-DATETIME), AST per call
    bad = tmp_path / "bad.py"
    bad.write_text("import pickle, yaml, datetime\n"
                   "m = pickle.load(open(p, 'rb'))\n"
                   "c = yaml.load(f)\n"
                   "s = (OUT / 'a.json').read_text()\n"
                   "with open(\n    p, 'w', newline='') as f:\n    pass\n"
                   "t = datetime.datetime.now()\n"
                   "u = datetime.utcnow()\n", encoding="utf-8")
    assert e.py_safety_hits(bad) == [("UNSAFE-LOAD", 2), ("UNSAFE-LOAD", 3), ("TEXT-ENCODING", 4),
                                     ("TEXT-ENCODING", 5), ("NAIVE-DATETIME", 8), ("NAIVE-DATETIME", 9)], e.py_safety_hits(bad)
    good = tmp_path / "ok.py"
    good.write_text("import json, yaml, datetime\n"
                    "m = json.loads(p.read_text(encoding='utf-8'))\n"
                    "c = yaml.safe_load(f)\n"
                    "d = yaml.load(f, Loader=yaml.SafeLoader)\n"
                    "b = open(p, 'rb').read(); p.write_bytes(b); q = (OUT / 'x').read_bytes()\n"
                    "with open(p, 'w', encoding='utf-8', newline='') as f:\n    pass\n"
                    "t = datetime.datetime.now(datetime.timezone.utc); z = datetime.now(IST)\n"
                    "w = pickle.load(f)  # eng-check: ok own cache file, written by this script\n", encoding="utf-8")
    assert e.py_safety_hits(good) == [], e.py_safety_hits(good)
    broken = tmp_path / "broken.py"
    broken.write_text("def (:\n", encoding="utf-8")
    assert e.py_safety_hits(broken) == []   # unparsable file: skipped, never a crash
    row = e.py_safety_row([bad, good])
    assert row[1] == "FAIL" and "UNSAFE-LOAD" in row[2]
    enc = tmp_path / "enc.py"
    enc.write_text("x = open('a.txt').read()\n", encoding="utf-8")
    assert e.py_safety_row([enc])[1] == "WARN" and e.py_safety_row([good])[1] == "PASS"
