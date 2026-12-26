"""Kalpa engineering standard checker: runs the machine-checkable rows of
00-hq/design/ENGINEERING-CHECKS.md (123 items) against every world's web code.

Usage:
  python3 00-hq/tools/eng_check.py            # all worlds, table + exit 1 on any FAIL
  python3 00-hq/tools/eng_check.py botbhai    # one world
  python3 00-hq/tools/eng_check.py b2         # every checker world of roadmap world b2 (JobCard + its 3 apps)
  python3 00-hq/tools/eng_check.py --md       # also write <world>/design/eng-check.md

What it checks (per world, where it applies):
  security headers  HSTS, nosniff, Referrer-Policy, X-Frame-Options or frame-ancestors, Permissions-Policy, CSP
                    (netlify.toml [[headers]], public/_headers, or <meta http-equiv> for GitHub Pages)
  clickjacking      frame-ancestors 'none' / X-Frame-Options DENY (meta can't do this: GitHub Pages is flagged WARN)
  inline JS vs CSP  inline <script> or on*= handlers that a strict CSP would block
  404 page          a custom 404 exists
  links             target=_blank without rel=noopener; plain http:// links
  secrets           API-key-looking strings in files shipped to the browser
  XSS sinks         innerHTML / document.write / eval with non-constant input in browser JS
  rate limiting     every server function that takes requests mentions a limit or 429
  timeouts          every server fetch() has a timeout or AbortSignal
  input caps        server functions cap input length
  budget            largest page + its JS under 250 KB
  pagination (111)  every database list read (select=) carries a limit= or goes through dbAll/restAll paging
  failover (112)    every server file that calls an AI model has a fallback model or reply
  degradation (113) every browser file that calls the server catches the failure (page keeps working)
  user breaks (114-121) email lowercased before lookups, names/relay emails not rejected, HEIC photos accepted,
                    no wildcard CORS on login routes, debug off in production, no public storage buckets (17 Dec 2026 reels)
  login safety      token in localStorage, unverified/hard-coded JWT, role from the request, OTP in a reply,
                    default passwords, 'account not found' replies (A267, from the retired quality/eng_audit.py)
Items that need a person or a running system (load test, pen test, backups...) stay in the md file as "manual".
"""
import ast, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORLDS = {
    # name: (web folder shipped to browsers, header config files, server function folders, folder for eng-check.md)
    "hq-site": ("00-hq/site", ["00-hq/site/netlify.toml"], ["00-hq/site/netlify/functions"], "00-hq/design"),
    "botbhai": ("01-botbhai/botbhai/web", ["01-botbhai/botbhai/netlify.toml"], ["01-botbhai/botbhai/core/functions"], "01-botbhai/design"),
    "jobcard": ("02-jobcard/web", ["02-jobcard/netlify.toml"], ["02-jobcard/bot/functions"], "02-jobcard/design"),
    # b2 apps Akhil chose in C80 (A328): static PWAs, no server functions
    "jyotish": ("02-jobcard/apps/jyotish", ["02-jobcard/apps/jyotish/netlify.toml"], [], "02-jobcard/apps/jyotish/design"),
    "photo-studio": ("02-jobcard/apps/photo-studio", ["02-jobcard/apps/photo-studio/netlify.toml"], [], "02-jobcard/apps/photo-studio/design"),
    "bhasha-kids": ("02-jobcard/apps/bhasha-kids", ["02-jobcard/apps/bhasha-kids/netlify.toml"], [], "02-jobcard/apps/bhasha-kids/design"),
    "thali": ("02-jobcard/apps/thali", ["02-jobcard/apps/thali/netlify.toml"], ["02-jobcard/apps/thali/netlify/functions"], "02-jobcard/apps/thali/design"),  # b2 Kalpa Thali calorie tracker (A449)
    # b8 micro-apps (A448): Kalpa QR v1 static PWA + Kalpa QR Pro (dashboard + Cloudflare Worker in worker/src)
    "qr": ("08-microapps/qr", ["08-microapps/qr/netlify.toml"], ["08-microapps/qr/worker/src"], "08-microapps/qr/design"),  # + Kalpa QR Pro Worker (23 Dec 2026)
    "pinveil": ("08-microapps/pinveil", ["08-microapps/pinveil/netlify.toml"], [], "08-microapps/pinveil/design"),  # b8 PinVeil: static, no functions
    "extension-site": ("04-extensions/site", [], [], "04-extensions/design"),
    "extension": ("04-extensions/src/entrypoints", [], [], "04-extensions/design"),
    # Python worlds (no public pages): secrets, timeouts, shell and eval checks only
    "kits": ("03-kits", [], [], "03-kits/design"),
    # b3 phone tracker v2 (A368): static PWA source, no server functions; rows go to 03-kits/design/eng-check-site.md
    "kit-tracker-site": ("03-kits/tracker-app/web", ["03-kits/tracker-app/web/_headers"], [], "03-kits/design"),
    "finops": ("06-finops/src", [], [], "06-finops/design"),
    "trading": ("07-trading/src", [], [], "07-trading/design"),
    "finops-site": ("06-finops/site/_dist/ledger-peaks", ["06-finops/site/_dist/_headers"], ["06-finops/src/api"], "06-finops/design"),  # built output: run 06-finops/site/build.py first
    # 22 Dec 2026 standard gate (00-hq/quality/standard): every product gets the checks that fit it. Python/Node worlds with
    # no public pages get secrets, timeouts, shell and eval checks, like "kits".
    "agents": ("00-hq/agents", [], [], "00-hq/agents"),
    "marketing": ("00-hq/marketing", [], [], "00-hq/marketing"),
    "llm-router": ("00-hq/llm-router", [], [], "00-hq/llm-router"),
    "map-story": ("08-microapps/map-story", [], [], "08-microapps/map-story"),
    "chart-story": ("08-microapps/chart-story", [], [], "08-microapps/chart-story/design"),  # b8; its web app below is served at /chart-story/
    "chart-story-site": ("08-microapps/chart-story/web", ["00-hq/site/netlify.toml"], [], "08-microapps/chart-story/design"),  # site headers, hq-site API
    "deals": ("05-deals/site/dist", ["05-deals/site/public/_headers"], ["05-deals/site/functions"], "05-deals/design"),  # built output: run `npm run build` first
}
# World ids b1–b7 (as ROADMAP.md uses them) expand to every checker world in that folder (A328)
GROUPS = {"hq": ["hq-site"], "b1": ["botbhai"], "b2": ["jobcard", "jyotish", "photo-studio", "bhasha-kids", "thali"], "b3": ["kits", "kit-tracker-site"],
          "b4": ["extension-site", "extension"], "b5": ["deals"], "b6": ["finops", "finops-site"], "b7": ["trading"], "b8": ["qr", "pinveil", "map-story", "chart-story", "chart-story-site"],
          "hq-agents": ["agents", "marketing", "llm-router"]}
SKIP = re.compile(r"(node_modules|/dist/|/_dist/|/vendor/|\.test\.|/tests?/|/fixtures/)")
# innerHTML uses read line by line by a person; re-review when these files change a lot (12 Nov 2026)
REVIEWED = {"app.js": "i18n text from our own dictionary + constant markup",
            "app.mjs": "every value goes through esc()",
            "page.js": "BotBhai demo page script (moved verbatim from index.src.html, A220): fmt() escapes first; tables use esc()",
            "widget.js": "constant SVG markup"}
# sk- keys (22 Dec 2026 reel "search DevTools for sk-"): OpenRouter sk-or-v1-, OpenAI sk-proj-, Anthropic sk-ant- have hyphens
# after the prefix that the old [A-Za-z0-9]{20,} missed; \b keeps words like "task-..." out.
KEY = re.compile(r"(\bsk-(?:or-v1-|proj-|ant-api03-|ant-)?[A-Za-z0-9_]{20,}|gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|xox[bp]-[A-Za-z0-9-]{20,}|-----BEGIN (RSA )?PRIVATE KEY)")


SELECT = re.compile(r"""\b(?:L\.)?(db|rest|sb|fetchFn|fetch|call)\(\s*(?:http,\s*)?f?[`"']([^`"'\n]*\?[^`"'\n]*select=[^`"'\n]*)[`"']""")
LLM = re.compile(r"openrouter\.ai|api\.groq\.com|generativelanguage\.googleapis|api\.openai\.com|api-inference\.huggingface")


def unpaged(path):
    """Check 111: select= reads with no limit (POST inserts that return rows are fine)."""
    src = path.read_text(encoding="utf-8", errors="ignore")
    bad = []
    for m in SELECT.finditer(src):
        if "limit=" in m.group(2) or re.search(r"method:\s*['\"]POST", src[m.end(): m.end() + 240]):
            continue
        bad.append(f"{path.name}: {m.group(2)[:40]}")
    return bad


# Login safety (A267: moved from 00-hq/quality/eng_audit.py; reel "20 vibe-coded login mistakes", 13 Nov 2026).
# (rule, severity, where: "all" / "server", pattern). Python and JS share one table; JWT-NO-VERIFY is special-cased.
_ENUM = r"(?i)[`'\"][^`'\"]*\b(email|user|account|phone|number|mobile)\b[^`'\"]{0,20}\b(not found|does ?n[o']t exist|not registered|no such)\b[^`'\"]*[`'\"]"
LOGIN = [
    ("AUTH-TOKEN-STORAGE", "HIGH", "all", r"(?i)(local|session)Storage\.setItem\(\s*[`'\"][^`'\"]*(token|jwt|session|auth|refresh|secret|key)"),
    ("JWT-LITERAL-SECRET", "CRITICAL", "all", r"\bjwt\.(sign|verify|encode|decode)\([^,()]+,\s*[`'\"][^`'\"]{0,40}[`'\"]"),
    ("DEFAULT-CREDS", "CRITICAL", "all", r"(?i)\b(password|passwd|pwd)\b\s*[:=]\s*[`'\"](admin|admin123|password|123456|changeme|letmein)[`'\"]"),
    ("CLIENT-ROLE-TRUST", "HIGH", "server", r"(?i)\b(body|params|query|payload|data)\s*(\.|\[\s*['\"])\s*(is_?admin|role|is_?staff|is_?owner)\b"),
    ("SECRET-IN-RESPONSE", "HIGH", "server", r"(?i)(json\(|JSON\.stringify\(|body\s*:).*\b(otp|otp_?code|verification_?code|reset_?token)\b"),
    ("USER-ENUM", "MEDIUM", "server", _ENUM),
    ("WEAK-RANDOM", "MEDIUM", "py", r"(?i)\b\w*(otp|token|reset|verif\w*_?code|secret|password|nonce)\w*\s*=.*\brandom\.(randint|choice|choices|random|randrange|sample|getrandbits)\("),
]
WAIVE = re.compile(r"eng-(check|audit):\s*ok\s+\S{3,}", re.I)


def login_hits(path, server):
    """(rule, line) for every login-safety mistake in one file. server=False means code shipped to browsers."""
    src = path.read_text(encoding="utf-8", errors="ignore")
    py = path.suffix == ".py"
    if py:   # Python counts as a server only when it runs a web framework
        server = server and bool(re.search(r"^\s*(from|import)\s+(fastapi|flask|aiohttp|starlette|http\.server|django)", src, re.M))
    out = []
    for i, ln in enumerate(src.splitlines(), 1):
        s = ln.strip()
        if s.startswith(("//", "*", "/*", "#")) or WAIVE.search(ln):
            continue
        for rule, _, where, pat in LOGIN:
            if (where == "server" and not server) or (where == "py" and not py):
                continue
            if re.search(pat, ln):
                out.append((rule, i))
        if py and re.search(r"\bjwt\.decode\(.*(verify\s*=\s*False|['\"]verify_signature['\"]\s*:\s*False)", ln):
            out.append(("JWT-NO-VERIFY", i))
        elif not py and server and re.search(r"\bjwt\.decode\(", ln) and not re.search(r"\bjwt\.verify\(", src):
            out.append(("JWT-NO-VERIFY", i))
    return out


def login_row(browser, server):
    """One result row: FAIL on any CRITICAL/HIGH login mistake, WARN on MEDIUM only."""
    sev = {r: s for r, s, _, _ in LOGIN} | {"JWT-NO-VERIFY": "HIGH"}
    hits = [(p, r, n) for files_, srv in ((browser, False), (server, True)) for p in files_ for r, n in login_hits(p, srv)]
    hard = [h for h in hits if sev[h[1]] in ("CRITICAL", "HIGH")]
    note = "; ".join(f"{p.name}:{n} {r}" for p, r, n in (hard or hits)[:4]) or "no token in localStorage, JWTs verified, no default passwords"
    return ("Authentication: login safety (tokens, JWT, roles, OTP, default passwords, account-exists replies)",
            "FAIL" if hard else ("WARN" if hits else "PASS"), note)


def untimed_fetches(path):
    """A428 (NET-TIMEOUT-JS, from eng_audit): line numbers of server fetch() calls with no `signal`, checked per call."""
    src = path.read_text(encoding="utf-8", errors="ignore")
    lines, out = src.split("\n"), []
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln) + 1)
    for m in re.finditer(r"(?<![\w.$])fetch\(", src):
        i = src.count("\n", 0, m.start())
        line = lines[i]
        if line.strip().startswith(("//", "*", "/*")) or "//" in line[:m.start() - starts[i]] or WAIVE.search(line):
            continue
        if re.search(r"(async\s+|function\s+)fetch\($", src[starts[i]:m.end()]):
            continue
        depth, j = 0, m.end() - 1
        while j < len(src) and j < m.end() + 3000:   # the call's own (...) span
            depth += {"(": 1, ")": -1}.get(src[j], 0)
            if depth == 0:
                break
            j += 1
        if "signal" not in src[m.end():j]:
            out.append(i + 1)
    return out


def timeout_row(server):
    bad = [f"{p.name}:{n}" for p in server for n in untimed_fetches(p)]
    return ("Timeouts (every server fetch() call has signal: AbortSignal.timeout)", "FAIL" if bad else "PASS",
            ", ".join(bad[:6]) or f"{len(server)} server file(s) checked per call")


SQL = {"botbhai": "01-botbhai/botbhai/supabase", "jobcard": "02-jobcard/supabase", "finops": "06-finops/src/db"}   # A428: Supabase SQL per world


def sql_hits(paths):
    """A428 (from eng_audit): (rule, file, line) for tables without RLS, owner-rights views, SECURITY DEFINER without search_path.
    RLS switched on in any file of the same world counts (later migrations)."""
    items = [(p, re.sub(r"--[^\n]*", "", p.read_text(encoding="utf-8", errors="ignore"))) for p in paths
             if p.suffix == ".sql" and "stub" not in p.name and not re.match(r"test[-_.]", p.name)]
    rls = {m.group(1).split(".")[-1].strip('"').lower() for _, t in items for m in re.finditer(
        r"(?i)alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?([\w.\"]+)\s+enable\s+row\s+level\s+security", t)}
    out = []
    ln = lambda t, m: t.count("\n", 0, m.start()) + 1
    for p, t in items:
        for m in re.finditer(r"(?i)create\s+(?:unlogged\s+)?table\s+(?:if\s+not\s+exists\s+)?([\w.\"]+)", t):
            full = m.group(1).strip('"')
            if "." in full and not full.lower().startswith("public."):
                continue   # private schemas are not exposed by the Supabase API
            if full.split(".")[-1].strip('"').lower() not in rls:
                out.append(("RLS-MISSING", p.name, ln(t, m)))
        for m in re.finditer(r"(?is)insert\s+into\s+storage\.buckets\b[^;]*?\btrue\b", t):   # row 123: public bucket
            out.append(("STORAGE-PUBLIC", p.name, ln(t, m)))
        for m in re.finditer(r"(?is)create\s+(?:or\s+replace\s+)?view\s+([\w.\"]+)(.{0,200}?)\bas\b", t):
            if "security_invoker" not in m.group(2).lower():
                out.append(("VIEW-DEFINER", p.name, ln(t, m)))
        for m in re.finditer(r"(?is)create\s+(?:or\s+replace\s+)?function\s+([\w.\"]+)(.*?)(?=create\s+(?:or\s+replace\s+)?function|\Z)", t):
            if re.search(r"(?i)security\s+definer", m.group(2)) and not re.search(r"(?i)search_path", m.group(2)):
                out.append(("DEFINER-SEARCH-PATH", p.name, ln(t, m)))
    return out


def sql_row(paths):
    if not paths:
        return None
    bad = [f"{r} {f}:{n}" for r, f, n in sql_hits(paths)]
    return ("Database rules (RLS on every table, security_invoker views, DEFINER functions pin search_path, private storage buckets)",
            "FAIL" if bad else "PASS", ", ".join(bad[:6]) or f"{len(paths)} SQL file(s) checked")


CI_INJECT = re.compile(r"\$\{\{\s*github\.event\.(issue|pull_request|comment|review|review_comment|discussion|head_commit|commits)[^}]*\.(title|body|message|name|label|ref)\b")


def ci_hits(paths):
    """A428 (from eng_audit): (rule, file, line) for GitHub workflows: no top-level permissions, pull_request_target,
    jobs without timeout-minutes (reusable `uses:` jobs exempt), third-party actions not pinned to a SHA,
    user text expanded straight into the workflow, secrets echoed; A474: scheduled workflows without a concurrency group."""
    out = []
    for p in paths:
        text = p.read_text(encoding="utf-8", errors="ignore")
        add = lambda rule, n: out.append((rule, p.name, n))
        if not re.search(r"^permissions:", text, re.M):
            add("CI-PERMISSIONS", 1)
        if re.search(r"^\s*pull_request_target\s*:", text, re.M):
            add("CI-PR-TARGET", 1)
        if re.search(r"^\s+schedule\s*:", text, re.M) and not re.search(r"^\s*concurrency\s*:", text, re.M):
            add("CI-CRON-LOCK", 1)   # A474 (checklist row 114): a late cron plus a manual run must not overlap
        in_jobs, job = False, None
        for i, ln in enumerate(text.splitlines() + ["end:"], 1):
            top = re.match(r"^\S", ln)
            head = in_jobs and re.match(r"^  [\w-]+:\s*$", ln)
            if job and (top or head) and not job[1]:
                add("CI-TIMEOUT", job[0])
            if top:
                in_jobs, job = bool(re.match(r"^jobs:\s*$", ln)), None
                continue
            if head:
                job = [i, False]
            elif job and re.match(r"^    (timeout-minutes|uses):", ln):
                job[1] = True
            m = re.search(r"\buses:\s*['\"]?([^\s'\"#]+)", ln)
            if m and not m.group(1).startswith(("actions/", "github/", "./", "docker://")) and not re.search(r"@[0-9a-f]{40}$", m.group(1)):
                add("CI-UNPINNED-ACTION", i)
            if CI_INJECT.search(ln) and not re.match(r"^\s+(?!run:|script:)[\w-]+:\s*\$\{\{", ln):   # a plain `KEY: ${{ … }}` env/with value is the safe route
                add("CI-SCRIPT-INJECTION", i)
            if re.search(r"\becho\b.*\$\{\{\s*secrets\.", ln):
                add("CI-ECHO-SECRET", i)
    return out


def ci_row(paths):
    if not paths:
        return None
    bad = [f"{r} {f}:{n}" for r, f, n in ci_hits(paths)]
    return ("CI safety (workflow permissions, job timeouts, SHA-pinned actions, no script injection or echoed secrets, cron runs locked)",
            "FAIL" if bad else "PASS", ", ".join(bad[:6]) or f"{len(paths)} workflow(s) checked")


WEB = [   # A428 rules 11-13 (from eng_audit): (rule, severity, where, pattern); where "server" skips browser code
    ("COOKIE-FLAGS", "HIGH", "server", r"(?i)[\"']set-cookie[\"']\s*[:,]|\bcookies\.set\(|\bres\.cookie\(|\bserialize\("),
    ("COOKIE-JS", "MEDIUM", "any", r"\bdocument\.cookie\s*=(?!=)"),
    ("LOG-SECRET", "HIGH", "any", r"console\.(log|info|warn|error|debug)\(.*((?<!Boolean\()(?<!!!)process\.env\.\w*(KEY|SECRET|TOKEN|PASSWORD)|(?i:headers\.get\(\s*[\"']authorization|headers\.authorization|headers\[\s*[\"']authorization))"),
    ("OPEN-REDIRECT", "MEDIUM", "server", r"([\"']Location[\"']\s*:|Response\.redirect\()[^,}]*(query|searchParams|queryStringParameters|req\.|event\.|request\.)"),
]


INJ = [   # A428 rules 14-17 (from eng_audit), JS: same shape as WEB
    ("PATH-TRAVERSAL", "HIGH", "server", r"\bfs\.(readFile|readFileSync|createReadStream|writeFile|writeFileSync|unlink|readdir)\w*\(.*(\b(event|req|request)\.|queryStringParameters|searchParams|\bparams\b|\bbody\b)"),
    ("TLS-OFF", "HIGH", "any", r"\brejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED"),
    ("SQL-STRING", "HIGH", "any", r"(?i)\b(query|execute|raw|unsafe|exec)\s*\(\s*`[^`]*\b(select|insert|update|delete|drop)\b[^`]*\$\{|[\"'`]\s*(select|insert into|update|delete from)\b[^\"'`]*[\"'`]\s*\+\s*\w"),
    ("CMD-INJECTION", "HIGH", "any", r"\b(exec|execSync)\(\s*(`[^`]*\$\{|[^)'\"`]*\+)|\bshell:\s*true\b"),
]
INJ_PY = [   # the same four rules for Python scripts (all treated as server code)
    ("PATH-TRAVERSAL", "HIGH", "server", r"\b(open|send_file|FileResponse)\(\s*[^)]*\b(request|req)\.(args|form|json|files|values|query_params|path_params|GET|POST)"),
    ("TLS-OFF", "HIGH", "any", r"\bverify\s*=\s*False\b|_create_unverified_context\("),
    ("SQL-STRING", "HIGH", "any", r"(?i)\.(execute|executemany|executescript|mogrify)\(\s*(f[\"']|[\"'][^\"']*\b(select|insert|update|delete)\b[^\"']*[\"']\s*(%|\+|\.format\())"),
    ("CMD-INJECTION", "HIGH", "any", r"\bos\.(system|popen)\((?!\s*[\"'][^\"']*[\"']\s*\))"),   # anything but one constant string
]


def web_hits(path, server, rules=WEB):
    """(rule, line) for one rule table (default: cookie flags, secrets in logs, open redirects) in one JS or Python file."""
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    out = []
    for i, ln in enumerate(lines, 1):
        if ln.strip().startswith(("//", "*", "/*", "#")) or WAIVE.search(ln):
            continue
        for rule, _, where, pat in rules:
            if (where == "server" and not server) or not re.search(pat, ln):
                continue
            if rule == "COOKIE-FLAGS":   # the flags may sit on the next lines of the same statement
                stmt = " ".join(lines[i - 1:i + 3]).lower()   # this line + 3 (cookie strings hold ';', so no statement end)
                if all(f in stmt for f in ("httponly", "secure", "samesite")):
                    continue
            out.append((rule, i))
    return out


def web_row(browser, server):
    sev = {r: s for r, s, _, _ in WEB}
    hits = [(p, r, n) for files_, srv in ((browser, False), (server, True)) for p in files_ for r, n in web_hits(p, srv)]
    hard = [h for h in hits if sev[h[1]] == "HIGH"]
    note = "; ".join(f"{p.name}:{n} {r}" for p, r, n in (hard or hits)[:4]) or "no cookie missing HttpOnly/Secure/SameSite, no secret logged, no request-built redirect"
    return ("Cookies, logs, redirects (COOKIE-FLAGS, LOG-SECRET, OPEN-REDIRECT)", "FAIL" if hard else ("WARN" if hits else "PASS"), note)


def inj_row(browser, server, rules=INJ):
    hits = [(p, r, n) for files_, srv in ((browser, False), (server, True)) for p in files_ for r, n in web_hits(p, srv, rules)]
    note = "; ".join(f"{p.name}:{n} {r}" for p, r, n in hits[:4]) or "no request-built file path, TLS check left on, no string-built SQL or shell command"
    return ("Injection (PATH-TRAVERSAL, TLS-OFF, SQL-STRING, CMD-INJECTION)", "FAIL" if hits else "PASS", note)


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return _dotted(node.value) + "." + node.attr
    return ""


def _kw(call, name):
    return next((k for k in call.keywords if k.arg == name), None)


def py_safety_hits(path):
    """(rule, line) for A428 rules 18-20 in one Python file, one per call (AST, so multi-line calls count once)."""
    src = path.read_text(encoding="utf-8", errors="ignore")
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    lines, out = src.splitlines(), []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _dotted(node.func)
        tail = name.rsplit(".", 1)[-1]
        rule = None
        if name in ("pickle.load", "pickle.loads", "marshal.load", "marshal.loads", "dill.load", "dill.loads", "joblib.load",
                    "pd.read_pickle", "pandas.read_pickle"):
            rule = "UNSAFE-LOAD"
        elif name == "yaml.load" and not (_kw(node, "Loader") and "Safe" in _dotted(_kw(node, "Loader").value)):
            rule = "UNSAFE-LOAD"
        elif name == "torch.load" and not (_kw(node, "weights_only") and getattr(_kw(node, "weights_only").value, "value", 0) is True):
            rule = "UNSAFE-LOAD"
        elif tail in ("now", "utcnow") and name.split(".")[-2:-1] in (["datetime"], ["dt"]) and (
                tail == "utcnow" or (not node.args and not _kw(node, "tz"))):
            rule = "NAIVE-DATETIME"
        elif name == "open" or (tail == "open" and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, (ast.BinOp, ast.Call))) \
                or (tail in ("read_text", "write_text") and isinstance(node.func, ast.Attribute)):
            pos = 1 if name == "open" else 0
            mode = node.args[pos] if tail == "open" and len(node.args) > pos else (_kw(node, "mode").value if _kw(node, "mode") else None)
            binary = isinstance(mode, ast.Constant) and isinstance(mode.value, str) and "b" in mode.value
            given = _kw(node, "encoding") or (tail == "read_text" and node.args) or (tail == "write_text" and len(node.args) > 1)
            if not binary and not given:
                rule = "TEXT-ENCODING"
        if rule and not WAIVE.search(lines[node.lineno - 1] if node.lineno <= len(lines) else ""):
            out.append((rule, node.lineno))
    return sorted(out, key=lambda h: h[1])


def py_safety_row(paths):
    """UNSAFE-LOAD fails; a missing encoding= or a naive datetime only warns (MEDIUM in eng_audit)."""
    hits = [(p, r, n) for p in paths if not p.name.startswith("test_") for r, n in py_safety_hits(p)]
    hard = [h for h in hits if h[1] == "UNSAFE-LOAD"]
    note = "; ".join(f"{p.name}:{n} {r}" for p, r, n in (hard or hits)[:4]) or "no pickle/yaml/torch load of outside data, text files opened with encoding=, time zones on every now()"
    return ("Python safety (UNSAFE-LOAD, TEXT-ENCODING, NAIVE-DATETIME)", "FAIL" if hard else ("WARN" if hits else "PASS"),
            note + (f" (+{len(hits) - 4} more)" if len(hits) > 4 else ""))


# Rows 114-123 (17 Dec 2026, Akhil's reels "10 ways a normal user breaks your app" + "19 security holes"):
# (row name, verdict when hit, pattern, where). where: "server" = server files only, "any" = server + browser.
USERS = [
    ("Email Normalisation (trim + lowercase before storing or looking up)", "WARN",
     re.compile(r"email=eq\.|\.eq\(\s*['\"]email['\"]|WHERE\s+email\s*=", re.I), "any"),
    ("Real Names (apostrophes, accents, Indian scripts pass)", "WARN",
     re.compile(r"(?i)^(?=.*name).*\[(?:a-z|A-Z){1,2}(?: |\\s)*\][+*{]"), "any"),   # a letters-only class on a line about names
    ("Relay and Alias Emails (Hide My Email, plus-addresses, long domains pass)", "WARN",
     re.compile(r"(?i)privaterelay|\\\.\[a-z\]\{2,[34]\}\$|\\\.\[A-Za-z\]\{2,[34]\}\$"), "any"),
    ("CORS Lockdown (no wildcard origin on routes that read a login)", "WARN", None, "server"),
    ("Debug Mode Off in Production", "FAIL",
     re.compile(r"(?i)\bapp\.run\([^)]*debug\s*=\s*True|^\s*DEBUG\s*=\s*True\b|[\"']debug[\"']\s*:\s*true\b|\bsourcemap\s*:\s*(?:true\b|[\"']inline[\"'])|\bproductionBrowserSourceMaps\s*:\s*true\b"), "any"),   # row 144: public or inline source maps hand a cloner the source
]


def users_rows(browser, server, pages=()):
    """Rows 114-121 for one world. A file is a hit once per rule; `eng-check: ok <why>` on the line waives it."""
    out = []
    for name, verdict, pat, where in USERS:
        hits = []
        for p in list(server) + ([] if where == "server" else list(browser)):
            src = p.read_text(encoding="utf-8", errors="ignore")
            if pat is None:   # CORS: wildcard origin in a file that also reads a login (Authorization header or cookie)
                if re.search(r"Access-Control-Allow-Origin[\"']?\]?\s*[:,=]\s*[\"']\*", src) and re.search(r"(?i)headers\.(authorization|cookie)|\[[\"'](authorization|cookie)[\"']\]|get\([\"'](authorization|cookie)[\"']\)", src):
                    hits.append(p.name)
                if re.search(r"Access-Control-Allow-Origin[\"']?\]?\s*[:,=]\s*[^,}\n]*headers\.origin", src) and re.search(r"Allow-Credentials[\"']?\s*[:,]\s*[\"']true", src):
                    hits.append(p.name + " (echoes Origin with credentials)")
                continue
            lines = [l for l in src.splitlines() if not WAIVE.search(l) and not l.strip().startswith(("//", "#", "*"))]
            if any(pat.search(l) for l in lines):
                if name.startswith("Email") and re.search(r"toLowerCase\(\)|\.lower\(\)|lower\(", src):
                    continue
                hits.append(p.name)
        out.append((name, verdict if hits else "PASS", ", ".join(sorted(set(hits))[:4]) or "no hit"))
    imgs = [p.name for p in pages if re.search(r"<input[^>]+type=\"file\"[^>]+accept=\"(?![^\"]*image/\*)(?=[^\"]*image/)(?![^\"]*hei[cf])[^\"]*\"", p.read_text(encoding="utf-8", errors="ignore"))]
    out.append(("Phone Photo Uploads (iPhone HEIC accepted: accept=\"image/*\" or lists heic)", "WARN" if imgs else "PASS", ", ".join(imgs[:4]) or "no photo input that shuts out HEIC"))
    return out


# Rows 124-143 (18 Dec 2026, Akhil's reel "20 (pen-test level) ways a stranger hacks your vibecoded app"): the attacks a
# line or a file can show. (rule, severity, where, pattern); HIGH fails, MEDIUM warns; `eng-check: ok <why>` waives a line.
PENTEST = [
    ("IP-SPOOF", "HIGH", "server", r"(?i)x-forwarded-for"),   # 134: the caller writes its first value; key limits on context.ip / x-nf-client-connection-ip
    ("CACHE-POISON", "HIGH", "server", r"(?i)x-forwarded-host|x-original-url|x-rewrite-url"),   # 133: unkeyed headers
    ("WEAK-RANDOM-JS", "HIGH", "any", r"(?i)\b\w*(token|secret|otp|nonce|password|passcode|reset|verif\w*|api_?key|session_?id|csrf|invite|coupon)\w*\b[^;\n]{0,40}Math\.random\(|Math\.random\([^;\n]{0,60}\b(token|secret|otp|nonce|password|csrf)\b"),   # 136
    ("REGEX-FROM-INPUT", "HIGH", "server", r"new RegExp\([^)]*\b(body|query|params|searchParams|input|event\.|req\.|request\.)"),   # 130
    ("TEMPLATE-INJECTION", "HIGH", "any", r"\bnew Function\(|\bvm\.(runIn\w+|Script)\(|\b(ejs|pug|nunjucks|handlebars|Handlebars)\.(render|compile)\(\s*(req|body|event|input|text|msg)\b"),   # 140
    ("BCRYPT-CONCAT", "HIGH", "any", r"\bbcrypt\w*\.(hash|hashSync|compare|compareSync)\(\s*(`[^`]*\$\{[^`]*\$\{|[^,()]+\+)"),   # 125: Okta 52-character username (bcrypt reads 72 bytes)
    ("CBC-MODE", "HIGH", "any", r"(?i)aes-\d{3}-cbc|AES-CBC|createDecipher\("),   # 138: padding oracle; use AES-GCM
    ("XXE-ENTITIES", "HIGH", "any", r"\bnoent\s*:\s*true|resolve_entities\s*=\s*True|feature_external_ges\s*,\s*True"),   # 141
    ("SECRET-EQ", "MEDIUM", "server", r"\b\w*(signature|hmac|digest|secret)\w*\s*(===|!==)\s*(?!undefined|null|[\"'`]{2})\w"),   # 137: timingSafeEqual
]
PENTEST_PY = [
    ("IP-SPOOF", "HIGH", "server", r"(?i)x-forwarded-for|HTTP_X_FORWARDED_FOR"),
    ("CACHE-POISON", "HIGH", "server", r"(?i)x-forwarded-host|HTTP_X_FORWARDED_HOST"),
    ("TEMPLATE-INJECTION", "HIGH", "server", r"\brender_template_string\(|\b(jinja2\.)?Template\(\s*(request|req|body|text|msg|payload)\b|\.from_string\(\s*(request|req|body|text|msg|payload)\b"),
    ("BCRYPT-CONCAT", "HIGH", "server", r"\bbcrypt\.(hashpw|checkpw)\(\s*\(?\s*(f[\"']|[^,()]+\+)"),
    ("CBC-MODE", "HIGH", "server", r"AES\.MODE_CBC|modes\.CBC\("),
    ("XXE-ENTITIES", "HIGH", "server", r"resolve_entities\s*=\s*True|feature_external_ges\s*,\s*True"),
    ("SECRET-EQ", "MEDIUM", "server", r"\b\w*(signature|hmac|digest|secret)\w*\s*(==|!=)\s*(?!None\b|[\"']{2})\w"),
]


def pentest_file_hits(path):
    """(rule, line) for the file-level pen-test rules: WebSocket servers without an Origin check (142), jwt.verify/decode
    without a pinned algorithm list (131), GraphQL servers without alias/depth caps (128), lxml without
    resolve_entities=False (141), hand-written deep merges that let __proto__ through (139)."""
    src = path.read_text(encoding="utf-8", errors="ignore")
    if WAIVE.search(src) and re.search(r"eng-check:\s*ok\s+pentest", src, re.I):
        return []
    lines, out, py = src.splitlines(), [], path.suffix == ".py"
    ln = lambda m: src.count("\n", 0, m.start()) + 1
    for m in re.finditer(r"new\s+WebSocketServer\(|new\s+(?:ws\.|WebSocket\.)Server\(|websockets\.(?:serve|asyncio\.server\.serve)\(|\bupgradeWebSocket\(|\bWebSocketPair\(", src):
        if not re.search(r"verifyClient|origins\s*=|[\"']origin[\"']|headers\.get\(\s*[\"']origin|\.origin\b", src, re.I):
            out.append(("WS-ORIGIN", ln(m)))
    for m in re.finditer(r"\bjwt\.(verify|decode)\(", src):
        stmt = src[m.start(): m.start() + 400].split(";")[0]
        if py and m.group(1) == "decode" and "algorithms" not in stmt and "verify_signature" not in stmt:
            out.append(("JWT-ALG", ln(m)))
        elif not py and m.group(1) == "verify" and "algorithms" not in stmt:
            out.append(("JWT-ALG", ln(m)))
    if re.search(r"(?m)^\s*(from|import)\s+lxml|require\([\"']libxmljs", src):
        for m in re.finditer(r"\b(etree\.(?:parse|fromstring|XML|iterparse)|XMLParser)\(", src):
            if "resolve_entities=False" not in src and "defusedxml" not in src:
                out.append(("XXE-ENTITIES", ln(m)))
                break
    if re.search(r"graphql-yoga|apollo-server|@apollo/server|mercurius|graphql-http|express-graphql|strawberry|graphene|ariadne", src) and \
            not re.search(r"depthLimit|maxAliases|max_aliases|costLimit|QueryDepthLimiter|MaxAliasesLimiter|maxTokens", src):
        out.append(("GRAPHQL-ALIASES", 1))
    for m in re.finditer(r"(?:function\s+\w*(?:[mM]erge|[eE]xtend|[aA]ssignDeep)\w*\s*\(|const\s+\w*(?:[mM]erge|[eE]xtend)\w*\s*=\s*\()", src):
        body = src[m.start(): m.start() + 1500]
        if re.search(r"for\s*\(\s*(const|let|var)\s+\w+\s+(in|of)\b", body) and "__proto__" not in body and "Object.create(null)" not in body:
            out.append(("PROTO-POLLUTION", ln(m)))
    return [(r, n) for r, n in out if n > len(lines) or not WAIVE.search(lines[n - 1])]


def pentest_row(browser, server, py=False):
    """Rows 124-143 for one world: FAIL on a HIGH hit, WARN on SECRET-EQ, GRAPHQL-ALIASES or PROTO-POLLUTION only."""
    rules = PENTEST_PY if py else PENTEST
    sev = {r: s for r, s, _, _ in rules} | {"WS-ORIGIN": "HIGH", "JWT-ALG": "HIGH", "XXE-ENTITIES": "HIGH", "GRAPHQL-ALIASES": "MEDIUM", "PROTO-POLLUTION": "MEDIUM"}
    hits = [(p, r, n) for files_, srv in ((browser, False), (server, True)) for p in files_ for r, n in web_hits(p, srv, rules)]
    hits += [(p, r, n) for p in server for r, n in pentest_file_hits(p)]
    hard = [h for h in hits if sev[h[1]] == "HIGH"]
    note = "; ".join(f"{p.name}:{n} {r}" for p, r, n in (hard or hits)[:4]) or \
        "no spoofable IP header, no Math.random secret, no input-built regex, no template eval, no CBC, no XXE, WebSockets check Origin, JWT algorithms pinned"
    return ("Pen-test attacks (rows 124-143: IP spoof, cache poisoning, weak random, ReDoS input, SSTI, bcrypt 72-byte, CBC, XXE, JWT alg, WebSocket origin, GraphQL aliases, prototype pollution, timing)",
            "FAIL" if hard else ("WARN" if hits else "PASS"), note)


def files(folder, exts):
    base = ROOT / folder
    if not base.exists():
        return []
    return [p for p in base.rglob("*") if p.suffix in exts and p.is_file() and not SKIP.search("/" + str(p.relative_to(base)))]


PY = {"kits", "finops", "trading", "agents", "marketing", "llm-router", "map-story", "chart-story"}


def run_py(name):
    web = WORLDS[name][0]
    res = []
    add = lambda item, ok, note="", warn=False: res.append((item, "PASS" if ok else ("WARN" if warn else "FAIL"), note))
    py = files(web, {".py", ".js", ".gs", ".yml", ".json"})
    leaks = [str(p.relative_to(ROOT)) for p in py if KEY.search(p.read_text(encoding="utf-8", errors="ignore"))]
    add("Secrets Management (no keys in code)", not leaks, ", ".join(leaks[:3]) or "keys only from environment / GitHub secrets")
    nt = []
    for p in py:
        if p.suffix != ".py":
            continue
        src = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"requests\.(get|post|put|delete|request)\(", src):
            call = src[m.start(): src.find(")", m.start()) + 200]
            if "timeout" not in call.split("\n\n")[0][:600]:
                nt.append(p.name); break
        if re.search(r"shell\s*=\s*True", src):
            add(f"Command Injection: {p.name}", False, "subprocess with shell=True")
        if re.search(r"(?<![\w.])eval\(|(?<![\w.])exec\(", src):
            add(f"eval/exec: {p.name}", False, "dynamic code")
        if re.search(r"urlopen\((?![^)]*timeout)", src):
            nt.append(p.name)
    add("Timeouts (every HTTP call has timeout=)", not nt, ", ".join(sorted(set(nt))[:5]))
    up = [b for p in py if p.suffix == ".py" for b in unpaged(p)]
    add("Pagination + Limits (every list read has limit=)", not up, "; ".join(up[:4]) or "no unbounded list reads")
    res += [r for r in users_rows([], [p for p in py if p.suffix in (".py", ".js")]) if not r[0].startswith("Phone Photo")]
    res.append(login_row([], [p for p in py if p.suffix in (".py", ".js")]))
    res.append(inj_row([], [p for p in py if p.suffix == ".py"], INJ_PY))
    res.append(pentest_row([], [p for p in py if p.suffix == ".py"], py=True))
    res.append(py_safety_row([p for p in py if p.suffix == ".py"]))
    res += [r for r in [sql_row(files(SQL[name], {".sql"})) if name in SQL else None] if r]
    return res


def blank_without_noopener(html):
    """True if any tag has target="_blank" but no rel containing noopener (rel may come before or after target)."""
    return any('target="_blank"' in t and not re.search(r'rel="[^"]*noopener', t) for t in re.findall(r"<[a-zA-Z][^>]*>", html))


def run(name):
    if name in PY:
        return run_py(name)
    web, confs, fns, _ = WORLDS[name]
    res = []  # (item, status, note)
    add = lambda item, ok, note="", warn=False: res.append((item, "PASS" if ok else ("WARN" if warn else "FAIL"), note))
    pages = files(web, {".html", ".astro"})
    js = files(web, {".js", ".mjs", ".ts", ".tsx", ".astro", ".html"})
    conf = "\n".join((ROOT / c).read_text(encoding="utf-8") for c in confs if (ROOT / c).exists())
    meta = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in pages)
    meta += "\n".join(f"Referrer-Policy {m}" for m in re.findall(r'<meta name="referrer" content="([^"]+)"', meta))
    hdr = conf + "\n" + "\n".join(f"Referrer-Policy {m}" for m in re.findall(r'<meta name="referrer" content="([^"]+)"', meta)) + "\n" + "\n".join(re.findall(r'<meta http-equiv="([^"]+)" content="([^"]+)"', meta) and
                                  [" ".join(m) for m in re.findall(r'<meta http-equiv="([^"]+)" content="([^"]+)"', meta)] or [])
    is_ext = name == "extension"
    if not is_ext:
        for h in ("Strict-Transport-Security", "X-Content-Type-Options", "Referrer-Policy", "Permissions-Policy"):
            add(f"Security Headers: {h}", h.lower() in hdr.lower(), ("in " if h.lower() in hdr.lower() else "missing in ") + (confs[0] if confs else "page meta"),
                warn=not confs and h != "Referrer-Policy")
        csp = re.search(r'Content-Security-Policy(?:\s*=\s*"|:\s*|\s+)([^"\n]*script-src[^"\n]*)', hdr, re.I)
        add("Content Security Policy", bool(csp), csp.group(1)[:60] if csp else "no CSP")
        click = ("frame-ancestors" in hdr) or re.search(r"X-Frame-Options", conf, re.I)
        add("Clickjacking", bool(click), "frame-ancestors / X-Frame-Options" if click else
            ("GitHub Pages can't send this header; needs a host with headers" if not confs else "missing"), warn=not confs)
        strict = csp and "unsafe-inline" not in csp.group(1).split("script-src")[-1].split(";")[0]
        inline = [p for p in pages if re.search(r"<script(?![^>]*\bsrc=)(?![^>]*(application/ld\+json|application/json|type=\"module\" src))[^>]*>\s*\S", p.read_text(encoding="utf-8", errors="ignore"))]
        add("Inline JS vs CSP", not inline, (f"{len(inline)} page(s) with inline script: " + ", ".join(p.name for p in inline[:4]) +
            ("; CSP allows it for now, move scripts to files" if not strict else "; strict CSP will BLOCK these")) if inline else "none",
            warn=bool(inline) and bool(csp) and not strict)
        handlers = [p.name for p in pages if re.search(r"\son(click|load|error|submit|change|input)=\"", p.read_text(encoding="utf-8", errors="ignore"))]
        add("Inline on*= handlers", not handlers, ", ".join(handlers[:4]))
        spa = re.search(r'from = "/\*"\s*\n\s*to = "/index\.html"\s*\n\s*status = 200', conf)
        has404 = bool(spa) or any(p.name.startswith("404") for p in pages) or (ROOT / web / "404.html").exists() or (ROOT / web / "pages/404.astro").exists() \
            or any((ROOT / web).parent.joinpath(f).exists() for f in ("src/pages/404.astro", "404.html"))  # Astro source (unbuilt dist/ passes); or an app in a folder of a site whose 404 covers it (Ledger Peaks)
        add("Custom 404 page", has404, "single-page app: unknown paths open the app" if spa else "" if has404 else "add a 404 page")
    blank = [p.name for p in pages if blank_without_noopener(p.read_text(encoding="utf-8", errors="ignore"))]
    add("target=_blank has rel=noopener", not blank, ", ".join(blank[:4]))
    plain = [p.name for p in pages if re.search(r'(href|src)="http://(?!localhost|127\.)', p.read_text(encoding="utf-8", errors="ignore"))]
    add("Encryption in Transit (no http:// links)", not plain, ", ".join(plain[:4]))
    leaks = [str(p.relative_to(ROOT)) for p in js if KEY.search(p.read_text(encoding="utf-8", errors="ignore"))]
    add("Secrets Management (no keys in browser code)", not leaks, ", ".join(leaks[:3]))
    sinks = []
    for p in js:
        for m in re.finditer(r"(\.innerHTML\s*[+]?=\s*(?![`'\"][^`'\"$]*[`'\"]\s*;)|document\.write\(|\beval\()", p.read_text(encoding="utf-8", errors="ignore")):
            sinks.append(p.name)
            break
    todo = sorted(set(x for x in sinks if x not in REVIEWED))
    add("XSS sinks (innerHTML/eval with variables)", not todo, ("review: " + ", ".join(todo[:5])) if todo else
        ("reviewed: " + "; ".join(f"{x}: {REVIEWED[x]}" for x in sorted(set(sinks))) if sinks else ""), warn=bool(todo))
    for fdir in fns:
        for f in files(fdir, {".js", ".mjs", ".ts"}):
            src = f.read_text(encoding="utf-8", errors="ignore")
            if f.name.startswith("_") or not re.search(r"(export default|exports\.handler|export (async )?function (handler|onRequest))", src):
                continue
            rel = str(f.relative_to(ROOT))
            sched = re.search(r'\[functions\."' + re.escape(f.stem) + r'"\]\s*\n\s*schedule', conf) or re.search(r"config\s*=\s*\{\s*schedule", src)
            if sched:
                add(f"Rate Limiting: {rel}", True, "scheduled job, no public caller")
            else:
                hook = bool(re.search(r"webhook|hub\.verify|x-hub-signature|secret_token|X-Telegram", src, re.I))
                add(f"Rate Limiting: {rel}", bool(re.search(r"429|rate.?limit|limited\(", src, re.I)),
                    "webhook: platform-signed, rate set by sender" if hook else "no limit", warn=hook)
            add(f"Input caps: {rel}", bool(re.search(r"\.length\s*>\s*\d{2,}|slice\(0,\s*\d+|substring\(0,\s*\d+|413|max(Len|Length)", src)), "no input length cap", warn=True)
    srv = [f for fdir in fns for f in files(fdir, {".js", ".mjs", ".ts"})]
    up = [b for f in srv + js for b in unpaged(f)]
    add("Pagination + Limits (every list read has limit= or pages)", not up, "; ".join(up[:4]) or "no unbounded list reads")
    ai = [f for f in srv if LLM.search(f.read_text(encoding="utf-8", errors="ignore"))]
    nofo = [f.name for f in ai if not re.search(r"fallback|MODELS|models\.json|next model|for \(const (m|model) of", f.read_text(encoding="utf-8", errors="ignore"), re.I)]
    add("Failover (AI calls fall back to another model or a fixed reply)", not nofo, ", ".join(nofo[:4]) or (f"{len(ai)} file(s) call AI, all with fallback" if ai else "no AI calls"))
    calls = [p for p in js if "test" not in p.parts and "tests" not in p.parts and ".test." not in p.name and ".browser." not in p.name and re.search(r"\bfetch\(", p.read_text(encoding="utf-8", errors="ignore"))]
    nocatch = [p.name for p in calls if not re.search(r"\.catch\(|catch\s*(\(|\{)", p.read_text(encoding="utf-8", errors="ignore"))]
    add("Graceful Degradation (browser fetch failures are caught)", not nocatch, ", ".join(nocatch[:4]) or (f"{len(calls)} file(s) call the server, all catch errors" if calls else "no server calls"))
    if pages:
        big = max(pages, key=lambda p: p.stat().st_size)
        size = big.stat().st_size + sum(p.stat().st_size for p in files(web, {".js", ".mjs"}) if p.parent == big.parent)
        add("Performance Budgets (page + JS < 250 KB)", size < 250_000, f"{big.name}: {size // 1024} KB")
    res.append(timeout_row(srv))
    res += users_rows([p for p in js if p.suffix != ".html"], srv, pages)
    res.append(login_row([p for p in js if p.suffix != ".html"], srv))
    res.append(web_row([p for p in js if p.suffix != ".html"], srv))
    res.append(inj_row([p for p in js if p.suffix != ".html"], srv))
    res.append(pentest_row([p for p in js if p.suffix != ".html"], srv))
    res += [r for r in [sql_row(files(SQL[name], {".sql"})) if name in SQL else None] if r]
    if name == "hq-site":   # A428: the repo's GitHub workflows belong to HQ
        res.append(ci_row(files(".github/workflows", {".yml", ".yaml"})))
    return res


def write_md(name, res):
    """Rewrite the generated part, but KEEP what people filled in: a status that isn't 'manual'/'auto: …'
    in the items table, and every section added below it (20 Nov 2026 fix: --md used to wipe them)."""
    rows = {r[0].split(":")[0]: r for r in res}
    items = [l.split("|")[2].strip() for l in (ROOT / "00-hq/design/ENGINEERING-CHECKS.md").read_text().splitlines() if re.match(r"\| \d+ \|", l)]
    out = [f"# Engineering checks: {name}", "", f"Standard: `00-hq/design/ENGINEERING-CHECKS.md` ({len(items)}) + `UX-PATTERNS.md` (20) + `SEO-CHECKS.md` (20) + `DESIGN-POLISH.md` (17).",
           "Machine rows come from `python3 00-hq/tools/eng_check.py " + name + " --md`; the rest are filled by hand.", "",
           "## Automatic checks", "", "| Check | Result | Note |", "|---|---|---|"]
    out += [f"| {a} | {b} | {c} |" for a, b, c in res]
    path = ROOT / WORLDS[name][3] / ("eng-check-site.md" if name.endswith("-site") else "eng-check.md")   # finops + finops-site used to overwrite each other
    if name == "hq-site":
        path = ROOT / "00-hq/design/eng-check-site.md"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    kept, tail = {}, []
    if old:
        lines = old.splitlines()
        for l in lines:
            m = re.match(r"\| (\d+) \| ([^|]+) \| (.+) \|$", l)
            if m and not re.match(r"(manual|auto: (PASS|WARN|FAIL))$", m.group(3).strip()):
                kept[m.group(2).strip()] = m.group(3).strip()
        heads = [i for i, l in enumerate(lines) if l.startswith("## ")]
        gen = {"## Automatic checks"} | {l for l in lines if l.startswith("## All ")}
        extra = [i for i in heads if lines[i] not in gen]
        if extra:
            tail = [""] + lines[extra[0]:]
    out += ["", f"## All {len(items)} items (fill: done / not relevant + why / missing + roadmap id)", "", "| # | Item | Status |", "|---|---|---|"]
    for i, it in enumerate(items, 1):
        hit = next((r for k, r in rows.items() if k.lower().startswith(it.lower()[:14])), None)
        out.append(f"| {i} | {it} | {kept.get(it) or ('auto: ' + hit[1] if hit else 'manual')} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out + tail) + "\n", encoding="utf-8")


def expand(args):
    """World names or b1–b7 ids → checker world names; unknown names stop with a clear message (exit 2)."""
    names = []
    for a in args or list(WORLDS):
        if a not in WORLDS and a not in GROUPS:
            print(f"unknown world '{a}'. Use one of: {', '.join(list(GROUPS) + list(WORLDS))}", file=sys.stderr)
            sys.exit(2)
        names += [n for n in GROUPS.get(a, [a]) if n not in names]
    return names


def main():
    names = expand([a for a in sys.argv[1:] if not a.startswith("--")])
    bad = 0
    for n in names:
        res = run(n)
        fails = [r for r in res if r[1] == "FAIL"]
        warns = [r for r in res if r[1] == "WARN"]
        bad += len(fails)
        print(f"{n:15} {len(res) - len(fails) - len(warns)} pass, {len(warns)} warn, {len(fails)} fail")
        for r in fails + warns:
            print(f"   {r[1]} {r[0]}  {r[2]}")
        if "--md" in sys.argv:
            write_md(n, res)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
