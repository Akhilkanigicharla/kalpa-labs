"""A530: Kalpa Labs as a full specialist company (Akhil, 22 Dec 2026: "only 20 roles ... that's why output are shit").

roles.json (built by build_roles.py) holds 101 specialist roles in 13 departments. Each role has:
  kind      the free-model route it writes with (runner.ROUTES[kind]: the best free model for that kind of work first)
  does      its one-line job;  checks  what its reviewer rejects;  machine  checks run in code before any judge (0 tokens)
  reviewer  who checks it (never itself: maker-checker / four-eyes); every department has one gate role
  standards Kalpa standard files it must pass;  aliases  the agent names already on task queues (Echo, Vidhi, ...)

Sources for the structure: GitLab handbook company structure and job families (handbook.gitlab.com/handbook/company/structure,
/job-families/engineering, /product, /marketing), Cooper Stage-Gate (stage-gate.com), Google SRE book incident roles
(sre.google/sre-book/incident-response), maker-checker (en.wikipedia.org/wiki/Maker-checker). See 00-hq/research/
company-org-2026-12-22.md for the full notes.

  python3 00-hq/agents/org/org.py --check            validate roles.json and every role's SKILL.md
  python3 00-hq/agents/org/org.py --write-skills     (re)write skills/roles/<id>/SKILL.md from roles.json
  python3 00-hq/agents/org/org.py --chart            org chart with role counts (markdown)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROLES_PATH = os.path.join(HERE, "roles.json")
ROLE_SKILLS = os.path.join("00-hq", "agents", "skills", "roles")

_CACHE = {}


def load(path=ROLES_PATH):
    if path not in _CACHE:
        with open(path, encoding="utf-8") as f:
            _CACHE[path] = json.load(f)
    return _CACHE[path]


def roles(path=ROLES_PATH):
    return {r["id"]: r for r in load(path)["roles"]}


def alias_map(path=ROLES_PATH):
    return {a: r["id"] for r in load(path)["roles"] for a in r.get("aliases", [])}


def role_for(task, path=ROLES_PATH):
    """The task's role: its explicit "role" field, else the role whose aliases hold the task's owner. None when neither."""
    rs = roles(path)
    rid = task.get("role")
    if rid in rs:
        return rs[rid]
    rid = alias_map(path).get(task.get("owner", ""))
    return rs.get(rid) if rid else None


# ---------------------------------------------------------------- department gates: checks in code, before any model is asked
HYPE = re.compile(r"\b(guaranteed?|100% (?:sure|safe|success|results?)|best in the world|world'?s best|risk[- ]free|"
                  r"get rich|overnight success|limited time only|act now|only \d+ left|no\.? ?1 in (?:india|the world)|"
                  r"miracle|instant(?:ly)? rich)\b", re.I)
PRIVATE = [  # never in any output: Akhil's street address, the public repo link, secrets (his rules, 17 and 22 Dec 2026)
    (re.compile(r"github\.com/akhilkanigicharla|gitlab\.com/akhil", re.I), "links the private code repository"),
    (re.compile(r"\b(sk-[A-Za-z0-9]{20,}|gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_\-]{30,}|rzp_live_[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{30,})"), "contains a secret key"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "contains a private key"),
    (re.compile(r"\b(?:flat|h\.? ?no\.?|house no\.?|door no\.?|plot no\.?)\s*[\d/-]+", re.I), "shows a street address"),
]
URL = re.compile(r"https?://[^\s)>\]]+")
TELUGU, DEVANAGARI = re.compile(r"[\u0C00-\u0C7F]"), re.compile(r"[\u0900-\u097F]")


def words(text):
    return len(re.findall(r"\S+", text or ""))


def gate_check(role, draft):
    """Machine checks for this role's department gate. Returns a list of plain-English problems (empty = pass to the judge).
    Runs for every role: PRIVATE always; the role's own "machine" list after that."""
    draft = draft or ""
    out = [f"{msg} (never allowed)" for rx, msg in PRIVATE if rx.search(draft)]
    if not role:
        return out
    for m in role.get("machine", []):
        name, _, arg = m.partition(":")
        if name == "src":
            n = len(set(URL.findall(draft)))
            if n < int(arg):
                out.append(f"needs at least {arg} source link(s) (https://...), found {n}")
        elif name == "minw" and words(draft) < int(arg):
            out.append(f"too thin: {words(draft)} words, at least {arg} needed")
        elif name == "maxw" and words(draft) > int(arg):
            out.append(f"too long: {words(draft)} words, at most {arg}")
        elif name == "sec":
            for h in arg.split("|"):
                if not re.search(rf"^\s*(#+\s*|\*\*)?{re.escape(h)}", draft, re.I | re.M):
                    out.append(f"missing the '{h}' section")
        elif name == "nohype":
            hit = HYPE.search(draft)
            if hit:
                out.append(f"hype or false-urgency words: '{hit.group(0)}'")
        elif name == "nums" and not re.search(r"\d", draft):
            out.append("no numbers: this role must give figures (with their source)")
        elif name == "code" and not re.search(r"```|^diff --git|^[+-]{3} ", draft, re.M):
            out.append("no code: put the change in a fenced code block or a diff")
        elif name == "steps" and len(re.findall(r"^\s*\d+[.)]\s+\S", draft, re.M)) < 2:
            out.append("needs numbered steps (1. 2. 3.)")
        elif name == "lang":
            rx = TELUGU if arg == "te" else DEVANAGARI
            if not rx.search(draft):
                out.append(f"not written in {'Telugu' if arg == 'te' else 'Hindi'} script")
    return out


def gate_note(role, path=ROLES_PATH):
    """The extra lines the department gate judge reads (what the reviewer rejects)."""
    if not role:
        return ""
    rv = roles(path).get(role.get("reviewer"), {})
    checks = "; ".join(role.get("checks", []) + rv.get("checks", []))
    return (f"\nYOU ARE ALSO THE {rv.get('name', 'department reviewer').upper()} for the {load(path)['departments'][role['dept']]['name']} "
            f"department. The writer is the {role['name']}. FAIL the draft (FIX:) unless all of these hold: {checks}.")


# ---------------------------------------------------------------- SKILL.md per role
def skill_text(role, path=ROLES_PATH):
    rs, depts = roles(path), load(path)["departments"]
    rv = rs.get(role["reviewer"], {})
    std = "\n".join(f"- `{s}`" for s in role.get("standards", [])) or "- `00-hq/agents/company-facts.md`"
    machine = {"src": "at least {} source link(s)", "minw": "at least {} words", "maxw": "at most {} words",
               "sec": "a '{}' section", "nohype": "no hype or false urgency", "nums": "real figures, each with its source",
               "code": "the change as code or a diff", "steps": "numbered steps", "lang": "native script ({})"}
    mlines = [machine[m.partition(":")[0]].format(m.partition(":")[2]) for m in role.get("machine", [])]
    return f"""---
name: {role['id']}
description: {role['name']} ({depts[role['dept']]['name']}). {role['does']}
---

# {role['name']}

Department: **{depts[role['dept']]['name']}** · reviewed by **{rv.get('name', '?')}** (`{role['reviewer']}`) · writes with the `{role['kind']}` free-model route.
{"This is the department's gate: you are the checker. You never check your own work, and you reject anything that does not pass." if role.get('gate') else ""}

## Method
1. Read the task, the files it names and the standards below that it touches. Facts come only from those files, COMPANY FACTS or a source you link.
2. {role['does']}
3. Before you hand in, go through every line of the Quality bar yourself. If one fails, fix it first.
4. Also follow your craft skill: `00-hq/agents/skills/{role['kind']}/SKILL.md`.
5. When you see a way to make Kalpa more professional, reliable or to earn more, add it as an idea (`00-hq/agents/org/ideas.py`, with a source link). Ideas never go straight into the work.

## Quality bar (your reviewer rejects work that misses any line)
""" + "\n".join(f"- {c}" for c in role.get("checks", [])) + ("\n" + "\n".join(f"- {m} (checked in code before review)" for m in mlines) if mlines else "") + f"""
- never shows Akhil's street address, the code repository link or any secret

## Models
Route `{role['kind']}` in `00-hq/agents/runner.py` (best free model for this kind first, then the fallbacks, ending with SambaNova and the no-quota runner model). See `00-hq/agents/skills/{role['kind']}/SKILL.md` for the model sources.

## Standards and references
{std}
- Company structure source: {role.get('source', 'D')} (see `00-hq/research/company-org-2026-12-22.md`)
"""


def skill_path(role_id, root=ROOT):
    return os.path.join(root, ROLE_SKILLS, role_id, "SKILL.md")


def role_skill_core(role, root=ROOT, cap=1400):
    """Method + Quality bar of the role's SKILL.md, for the writer's prompt."""
    try:
        text = open(skill_path(role["id"], root), encoding="utf-8").read()
    except OSError:
        return ""
    m = re.search(r"^## Method\n[\s\S]*?(?=^## Models)", text, re.M)
    return m.group(0).strip()[:cap] if m else ""


def write_skills(root=ROOT, path=ROLES_PATH):
    n = 0
    for r in roles(path).values():
        p = skill_path(r["id"], root)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(skill_text(r, path))
        n += 1
    return n


def check(root=ROOT, path=ROLES_PATH, kinds=None):
    """Problems with the org: every role needs a reviewer that exists and is not itself, a known kind, standards that exist,
    and a SKILL.md with name, description, Method and Quality bar. Every department needs exactly one gate."""
    data, rs, errs = load(path), roles(path), []
    for d, info in data["departments"].items():
        gates = [r for r in rs.values() if r["dept"] == d and r.get("gate")]
        if len(gates) != 1 or gates[0]["id"] != info["gate"]:
            errs.append(f"{d}: needs exactly one gate role ({info['gate']})")
    for r in rs.values():
        if r["reviewer"] not in rs or r["reviewer"] == r["id"]:
            errs.append(f"{r['id']}: bad reviewer {r['reviewer']}")
        if kinds is not None and r["kind"] not in kinds:
            errs.append(f"{r['id']}: unknown kind {r['kind']}")
        for s in r.get("standards", []):
            if not os.path.exists(os.path.join(root, s)):
                errs.append(f"{r['id']}: missing standard {s}")
        try:
            t = open(skill_path(r["id"], root), encoding="utf-8").read()
        except OSError:
            errs.append(f"{r['id']}: no SKILL.md")
            continue
        for need in (f"name: {r['id']}", "description:", "## Method", "## Quality bar", "## Models"):
            if need not in t:
                errs.append(f"{r['id']}: SKILL.md lacks '{need}'")
    seen = {}
    for r in rs.values():
        for a in r.get("aliases", []):
            if a in seen:
                errs.append(f"alias {a} on {seen[a]} and {r['id']}")
            seen[a] = r["id"]
    return errs


def chart(path=ROLES_PATH):
    data, rs = load(path), roles(path)
    lines = [f"# Kalpa Labs org chart ({len(rs)} roles, {len(data['departments'])} departments)", "",
             "| Department | Roles | Gate (reviewer) |", "|---|---|---|"]
    for d, info in data["departments"].items():
        n = sum(1 for r in rs.values() if r["dept"] == d)
        lines.append(f"| {info['name']} | {n} | {rs[info['gate']]['name']} |")
    for d, info in data["departments"].items():
        lines += ["", f"## {info['name']}"]
        lines += [f"- **{r['name']}** (`{r['id']}`, {r['kind']}): {r['does']}" for r in rs.values() if r["dept"] == d]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--write-skills" in a:
        print(write_skills(), "role skills written")
    if "--chart" in a:
        print(chart())
    if "--check" in a or not a:
        sys.path.insert(0, os.path.dirname(HERE))
        import runner
        errs = check(kinds=set(runner.ROUTES))
        print("\n".join(errs) or f"org ok: {len(roles())} roles, every one with a skill, a reviewer and a free-model route")
        sys.exit(1 if errs else 0)
