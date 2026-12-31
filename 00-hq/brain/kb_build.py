#!/usr/bin/env python3
"""Builds the company brain's knowledge base (23 Dec 2026, Akhil: "teach the brain everything we build so far and line to
line next onwards I will talk to company brain").

One SQLite file with a full-text index (FTS5, BM25 ranking; Python standard library only), so the brain on the 1 GB Oracle
box can search thousands of pages with almost no memory. Every piece keeps where it came from and its date, so an answer
can say "00-hq/DECISIONS.md, 22 Dec 2026" or "PR 184, merged 22 Dec 2026".

What goes in
  docs      every Markdown file in the repo (products, worlds, plans, decisions, research, standards, logs, agent drafts),
            split at headings into pieces of about 1,500 characters. Skipped: vendor code, node_modules, .claude/.
  owner     00-hq/brain/knowledge/owner-rules.md: Akhil's standing rules for the company, in plain words.
  tasks     every open task in 00-hq/tasks/*.json (world, id, title, status).
  products  the shop catalogue (00-hq/site/netlify/functions/_apps/catalog.json): names and prices.
  prs       every merged pull request (number, title, merge date, the first part of its description), from the GitHub API
            when GH_TOKEN is set.
Anything that looks like a key or token is replaced with [redacted] before it is stored.

  issues    open GitHub issues.
  money     checkout drop-off counts per item from Razorpay (PR 212), when the nightly run has the key: counts only.
  links     the docs map (00-hq/tools/docs_map.py): which page links to which, so the brain can follow links.
Run:  kb_build.py OUT.sqlite [--repo DIR] [--no-prs] [--dropoff dropoff.json] [--vectors] [--gzip]
A GitHub workflow (brain-kb.yml) runs it every night and on every merge to main, and puts the gzipped file on the
`brain-kb` branch; the brain downloads it from there (Knowledge.refresh in brain.py).
"""
import gzip, json, os, re, sqlite3, subprocess, sys, urllib.request
from datetime import datetime, timezone

SECRETISH = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9-]{20,}|gsk_[A-Za-z0-9]{20,}|"
                       r"AIza[0-9A-Za-z_-]{30,}|\d{8,10}:[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END)")
SKIP = re.compile(r"(^|/)(vendor|node_modules|\.claude|\.git|dist|build|__pycache__)/")
PIECE = 1500
MAX_FILE = 300_000


def redact(t):
    return SECRETISH.sub("[redacted]", t)


def kind_of(path):
    if path.startswith("00-hq/brain/knowledge/"):
        return "owner"
    if path.startswith("00-hq/knowledge/"):
        return "agent-draft"
    if path.startswith("00-hq/log/"):
        return "log"
    if "/research/" in path or path.startswith("00-hq/research/"):
        return "research"
    if path.startswith("00-hq/standards/") or path.startswith("00-hq/quality/"):
        return "standard"
    return "doc"


def pieces(text, size=PIECE):
    """Split Markdown at headings, then into pieces of about `size` characters; each piece keeps its heading."""
    out, head, buf = [], "", []
    def flush():
        body = "\n".join(buf).strip()
        while body:
            cut = body[:size]
            if len(body) > size:
                nl = cut.rfind("\n")
                cut = cut[:nl] if nl > size // 2 else cut
            out.append((head, cut.strip()))
            body = body[len(cut):].strip()
    for line in text.splitlines():
        if re.match(r"^#{1,4} ", line):
            flush()
            head, buf = line.lstrip("#").strip(), []
        else:
            buf.append(line)
    flush()
    return [(h, b) for h, b in out if len(b) > 20 or h]


def git_dates(repo):
    """Last commit date (YYYY-MM-DD) per file, from one git log pass (needs full history; shallow clones give today)."""
    dates = {}
    try:
        log = subprocess.run(["git", "-C", repo, "log", "--format=@%cs", "--name-only", "--no-renames"],
                             capture_output=True, text=True, timeout=300).stdout
    except Exception:
        return dates
    day = None
    for line in log.splitlines():
        if line.startswith("@"):
            day = line[1:]
        elif line and day and line not in dates:
            dates[line] = day
    return dates


def repo_files(repo):
    try:
        files = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True, timeout=60).stdout.splitlines()
    except Exception:
        files = []
    if not files:  # not a git checkout (tests): walk the folder
        for root, dirs, names in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "vendor", ".claude")]
            files += [os.path.relpath(os.path.join(root, n), repo) for n in names]
    return sorted(f.replace(os.sep, "/") for f in files)


def merged_prs(repo_name, token, pages=12, state="closed"):
    """(number, title, merged_at, body) of merged pull requests, newest first; state="open": open ones, merged_at ''."""
    out = []
    for page in range(1, pages + 1):
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo_name}/pulls?state={state}&sort=updated&direction=desc&per_page=100&page={page}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "kalpa-brain-kb"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                batch = json.loads(r.read().decode())
        except Exception as e:
            print(f"pull requests page {page}: {type(e).__name__}", file=sys.stderr)
            break
        if not batch:
            break
        out += [(p["number"], p["title"], p["merged_at"] or "", p.get("body") or "") for p in batch
                if p.get("merged_at") or state == "open"]
    return out


def open_issues(repo_name, token):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo_name}/issues?state=open&per_page=100",
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "kalpa-brain-kb"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return [i for i in json.loads(r.read().decode()) if "pull_request" not in i]
    except Exception as e:
        print(f"issues: {type(e).__name__}", file=sys.stderr)
        return []


def doc_links(repo):
    """Page-to-page links from the docs map (00-hq/tools/docs_map.py, A550), when it is in the repo."""
    tools = os.path.join(repo, "00-hq", "tools")
    if not os.path.exists(os.path.join(tools, "docs_map.py")):
        return []
    sys.path.insert(0, tools)
    try:
        import docs_map
        pages = docs_map.build(repo)
    except Exception as e:
        print(f"docs map: {type(e).__name__} {e}", file=sys.stderr)
        return []
    finally:
        sys.path.remove(tools)
    return sorted({(src, dst) for src, info in pages.items() for dst in info["links"] if dst in pages and dst != src})


def build(out, repo, prs=True, repo_name="Akhilkanigicharla/kalpa-labs", dropoff=None):
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.execute("CREATE VIRTUAL TABLE kb USING fts5(title, body, src UNINDEXED, kind UNINDEXED, date UNINDEXED, "
               "tokenize='porter unicode61')")
    db.execute("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)")
    dates = git_dates(repo)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    n = {"docs": 0, "pieces": 0, "tasks": 0, "products": 0, "prs": 0, "owner_queue": 0, "issues": 0, "money": 0, "links": 0}
    rows = []
    files = repo_files(repo)
    for f in files:
        if not f.endswith(".md") or SKIP.search("/" + f):
            continue
        p = os.path.join(repo, f)
        try:
            if os.path.getsize(p) > MAX_FILE:
                continue
            text = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        n["docs"] += 1
        for head, body in pieces(redact(text)):
            rows.append((head or os.path.basename(f), body, f, kind_of(f), dates.get(f, today)))
    # Akhil's own queue: the open items of the ROADMAP's "CEO queue" (only he can do these: accounts, decisions, people)
    road = "00-hq/ROADMAP.md"
    if road in files:
        text = open(os.path.join(repo, road), encoding="utf-8", errors="replace").read()
        m = re.search(r"^## CEO queue[^\n]*\n([\s\S]*?)(?=^## |\Z)", text, re.M)
        items = [ln for ln in (m.group(1).splitlines() if m else []) if re.match(r"^- \[[ ~!]\]", ln)]
        n["owner_queue"] = len(items)
        for i in range(0, len(items), 8):
            rows.append(("Akhil's queue: open items only he can do (ROADMAP CEO queue)", redact("\n".join(items[i:i + 8])),
                         road, "owner-queue", dates.get(road, today)))
    # open tasks
    for f in files:
        if not re.match(r"^00-hq/tasks/[\w-]+\.json$", f):
            continue
        try:
            data = json.load(open(os.path.join(repo, f), encoding="utf-8"))
        except Exception:
            continue
        tasks = data.get("tasks", data) if isinstance(data, dict) else data
        lines = []
        for t in tasks if isinstance(tasks, list) else []:
            if not isinstance(t, dict) or str(t.get("status", "")).lower() in ("done", "closed", "approved", "shipped", "dropped"):
                continue
            lines.append(f"- {t.get('id', '')} [{t.get('status', 'todo')}] {str(t.get('title') or t.get('task') or '')[:160]}")
        n["tasks"] += len(lines)
        world = os.path.basename(f)[:-5]
        for i in range(0, len(lines), 25):
            rows.append((f"Open tasks: {world}", redact("\n".join(lines[i:i + 25])), f, "tasks", dates.get(f, today)))
    # products and prices
    cat = "00-hq/site/netlify/functions/_apps/catalog.json"
    if cat in files:
        try:
            data = json.load(open(os.path.join(repo, cat), encoding="utf-8"))
            items = data.get("items", data) if isinstance(data, dict) else {}
            lines = []
            for key, a in (items.items() if isinstance(items, dict) else []):
                if isinstance(a, dict) and "amount" in a:
                    cur = a.get("currency", "")
                    amt = a["amount"] / 100 if isinstance(a["amount"], (int, float)) else a["amount"]
                    sale = "on sale" if a.get("on_sale") else "not on sale"
                    lines.append(f"- {a.get('name', key)} ({key}): {cur} {amt:g}, {sale}" if isinstance(amt, float) else
                                 f"- {a.get('name', key)} ({key}): {cur} {amt}, {sale}")
            n["products"] = len(lines)
            for i in range(0, len(lines), 30):
                rows.append(("Products and prices (shop catalogue)", "\n".join(lines[i:i + 30]), cat, "products", dates.get(cat, today)))
        except Exception as e:
            print(f"catalogue: {type(e).__name__}", file=sys.stderr)
    # merged pull requests
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if prs and token:
        for num, title, merged, body in merged_prs(repo_name, token):
            body = re.sub(r"<!--[\s\S]*?-->", "", body)
            rows.append((f"PR {num}: {title}", redact(body[:1200]), f"PR {num}", "pr", (merged or "")[:10]))
            n["prs"] += 1
        for num, title, _, body in merged_prs(repo_name, token, pages=1, state="open"):  # what each open one is about
            rows.append((f"PR {num} (open, not merged): {title}", redact(re.sub(r"<!--[\s\S]*?-->", "", body)[:1200]),
                         f"PR {num}", "pr", today))
        for i in open_issues(repo_name, token):
            rows.append((f"Issue {i['number']}: {i['title']}", redact((i.get("body") or "")[:1200]), f"Issue {i['number']}",
                         "issue", (i.get("updated_at") or "")[:10]))
            n["issues"] += 1
    if dropoff and os.path.exists(dropoff):  # checkout drop-off counts (PR 212): counts per item only, never a buyer
        try:
            d = json.load(open(dropoff, encoding="utf-8"))
            if d.get("ok"):
                lines = [f"- {k}: opened checkout and left {v.get('created', 0)}, tried and failed {v.get('attempted', 0)}, "
                         f"paid {v.get('paid', 0)}, refunded {v.get('refunded', 0)}" for k, v in (d.get("items") or {}).items()]
                rows.append((f"Checkout drop-off, last {d.get('days', 30)} days (Razorpay orders, read {str(d.get('read_at', ''))[:16]})",
                             "\n".join(lines) or "no orders", "Razorpay checkout drop-off", "money", str(d.get("read_at", today))[:10]))
                n["money"] = len(lines)
        except Exception as e:
            print(f"drop-off: {type(e).__name__}", file=sys.stderr)
    db.executemany("INSERT INTO kb (title, body, src, kind, date) VALUES (?,?,?,?,?)", rows)
    links = doc_links(repo)
    db.execute("CREATE TABLE links (src TEXT, dst TEXT)")
    db.executemany("INSERT INTO links VALUES (?,?)", links)
    db.execute("CREATE INDEX links_src ON links(src)")
    db.execute("CREATE INDEX links_dst ON links(dst)")
    n["links"] = len(links)
    n["pieces"] = len(rows)
    head = ""
    try:
        head = subprocess.run(["git", "-C", repo, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        pass
    meta = {"built": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": head, **{k: str(v) for k, v in n.items()}}
    db.executemany("INSERT INTO meta VALUES (?,?)", list(meta.items()))
    db.execute("INSERT INTO kb(kb) VALUES ('optimize')")
    db.commit()
    db.execute("VACUUM")
    db.close()
    return meta


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    out = argv[0]
    repo = argv[argv.index("--repo") + 1] if "--repo" in argv else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    dropoff = argv[argv.index("--dropoff") + 1] if "--dropoff" in argv else None
    meta = build(out, repo, prs="--no-prs" not in argv, dropoff=dropoff)
    if "--vectors" in argv:  # meaning search (emb.py); needs the model2vec package, so only in GitHub Actions
        import emb
        print(emb.build_vectors(out), file=sys.stderr)
    if "--gzip" in argv:
        with open(out, "rb") as f, gzip.open(out + ".gz", "wb", 9) as g:
            g.write(f.read())
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
