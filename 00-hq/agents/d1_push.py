"""Push the live robot rooms to Cloudflare D1 from GitHub Actions (17 Dec 2026).

Until now a Claude routine (Opus, every 2 h) ran live_status.py and pasted the SQL into D1. That is a script-only job,
so it moves to a free GitHub runner. The same safety rule as the routine: only the rows of agents_live, runs_live,
live_meta and company_live may be replaced, and only CREATE TABLE IF NOT EXISTS company_live is allowed (Akhil approved
company_live on 12 Dec 2026). Anything else in the file stops the push.

  python3 00-hq/agents/live_status.py --sql > /tmp/live.sql
  python3 00-hq/agents/d1_push.py /tmp/live.sql          # needs CLOUDFLARE_D1_TOKEN (D1:Edit) + CLOUDFLARE_ACCOUNT_ID

Missing secrets fail the run (exit 1, red in Actions) instead of a green skip (dashboards audit, 17 Dec 2026): a green
no-op let the CEO Room's rooms freeze while every check looked fine.
"""
import json, os, re, sys, urllib.request

DB = "c09719da-a1b5-49bb-abda-f2f1117cf34f"  # kalpa-live
TABLES = {"agents_live", "runs_live", "live_meta", "company_live"}
OK = re.compile(r"(?:DELETE FROM|INSERT INTO) (\w+)\b|CREATE TABLE IF NOT EXISTS (company_live)\b", re.I)


def statements(sql: str) -> list[str]:
    """Split on semicolons outside quoted strings."""
    out, buf, quote = [], [], None
    for ch in sql:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            buf.append(ch)
        elif ch == ";":
            s = "".join(buf).strip()
            if s:
                out.append(s)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def problems(sql: str) -> list[str]:
    bad = []
    for s in statements(sql):
        body = re.sub(r"^(?:--[^\n]*\n\s*)+", "", s).strip()
        m = OK.match(body)
        if not m or (m.group(1) and m.group(1) not in TABLES):
            bad.append(body[:80])
    return bad


def push(sql: str, env=os.environ, post=None) -> dict:
    tok, acct = env.get("CLOUDFLARE_D1_TOKEN", "").strip(), env.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    if not tok or not acct:
        return {"ok": False, "skipped": "CLOUDFLARE_D1_TOKEN or CLOUDFLARE_ACCOUNT_ID secret not set"}
    bad = problems(sql)
    if bad:
        return {"ok": False, "refused": bad}
    url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/d1/database/{DB}/query"
    req = urllib.request.Request(url, data=json.dumps({"sql": sql}).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    if post:
        return post(req)
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.loads(r.read().decode())
    return {"ok": bool(res.get("success")), "errors": [e.get("message") for e in res.get("errors", [])][:3]}


def exit_code(res: dict) -> int:
    """0 only when D1 took the rows. A skip (no secrets), a refused file or a Cloudflare error is a red run."""
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    res = push(open(sys.argv[1], encoding="utf-8").read())
    print(json.dumps(res))
    if res.get("skipped"):
        print(f"::error title=Live rooms not refreshed::{res['skipped']}. The CEO Room rooms and 'Company right now' "
              "stay frozen until Akhil adds both secrets (GitHub repo Settings > Secrets and variables > Actions).")
    sys.exit(exit_code(res))
