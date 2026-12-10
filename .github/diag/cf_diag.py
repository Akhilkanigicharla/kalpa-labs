import json, os, urllib.request, urllib.error
T, A = os.environ["CLOUDFLARE_API_TOKEN"], os.environ["CLOUDFLARE_ACCOUNT_ID"]
def get(p, method="GET", body=None, ctype="application/json"):
    r = urllib.request.Request("https://api.cloudflare.com/client/v4" + p, data=body, method=method, headers={"Authorization": "Bearer " + T, "Content-Type": ctype})
    try:
        with urllib.request.urlopen(r, timeout=30) as x: return x.status, json.load(x)
    except urllib.error.HTTPError as e:
        try: return e.code, json.load(e)
        except Exception: return e.code, {}
def line(name, st, d):
    errs = [(e.get("code"), str(e.get("message"))[:160]) for e in d.get("errors") or []]
    print(f"{name}: HTTP {st} success={d.get('success')} errors={errs}")
st, d = get("/user/tokens/verify"); line("token verify", st, d)
st, d = get("/memberships"); line("memberships", st, d)
for m in (d.get("result") or []):
    acc = m.get("account", {})
    print("  membership: matches secret account id =", acc.get("id") == A, "| status =", m.get("status"), "| roles =", m.get("roles"))
st, d = get("/user"); line("user", st, d)
u = d.get("result") or {}
print("  user flags:", {k: u.get(k) for k in ("suspended", "email_verified", "two_factor_authentication_enabled") if k in u})
for p in ["/accounts/%s" % A, "/accounts/%s/workers/scripts" % A, "/accounts/%s/workers/subdomain" % A, "/accounts/%s/workers/account-settings" % A]:
    st, d = get(p); line(p.replace(A, "<account>"), st, d)
