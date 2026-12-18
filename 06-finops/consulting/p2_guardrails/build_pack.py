"""AI policy document pack: fill the AI usage policy, the DPDP privacy notice and the model register for one client.

    python3 build_pack.py answers.json --out pack/ [--draft]

answers.json shape: pack_example_SYNTHETIC.json. Output, in --out:
  ai-usage-policy.md, privacy-notice.md, model-register.csv, READ-ME-FIRST.md (lawyer points, open items, checks)
Without --draft it exits 1 if any blank is left or a check fails, so nothing half-filled goes to a client.
Every legal point stays marked [LAWYER CHECK]: the pack is a draft for the client's lawyer, not legal advice.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date
from io import StringIO
from pathlib import Path

TPL = Path(__file__).resolve().parent / "templates"
BLANK = re.compile(r"\{\{\s*([a-z][a-z0-9_.]*)\s*\}\}")
LAWYER = "[LAWYER CHECK]"
TEMPLATE_NOTE = re.compile(r"^\*\*\[LAWYER CHECK\]\*\* Check with a lawyer before giving this to a client\..*$", re.M)
CLIENT_NOTE = ("**[LAWYER CHECK]** Draft for your lawyer: every line marked [LAWYER CHECK] is read by your lawyer "
               "before anyone signs or publishes this. Not legal advice.")
FOOTER = re.compile(r"\n---\nTemplate by Kalpa Labs.*\n?$", re.S)
GOOD_PRACTICE = " *(good practice)*"
REGISTER_COLS = (TPL / "ai-system-inventory.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
MAX_RESPONSE_DAYS = 90      # DPDP Rules, Rule 14(3): a published period of at most ninety days (from about 13 May 2027)
SPDI_UNTIL = date(2027, 5, 13)  # legal read 13 Dec 2026: until DPDP Rule 14 starts, SPDI Rules 2011 r.5(9) want redress within one month
MAX_RESPONSE_DAYS_NOW = 30
MIN_LOG_DAYS = 365          # DPDP Rules, Rule 8(3): logs kept at least one year
MAX_REVIEW_DAYS = 366       # the policy promises a review at most 12 months after it takes effect


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {i}" for i in items)


def _list(v) -> list:
    return v if isinstance(v, list) else []


def _dicts(v) -> list[dict]:
    return [x for x in _list(v) if isinstance(x, dict)]


def _text(v) -> str | None:
    """A usable answer as text, or None when it is empty or not a plain value."""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str) and v.strip():
        return v.strip()
    return None


def derive(a: dict) -> dict:
    """Flat {dotted.key: text} for the templates, built from the answers. Empty answers are left out."""
    flat: dict[str, str] = {}

    def walk(prefix: str, v):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(f"{prefix}.{k}" if prefix else k, x)
        elif (t := _text(v)) is not None:
            flat[prefix] = t
    walk("", {k: v for k, v in a.items() if k != "systems"})
    c, n, p = (a.get(k) if isinstance(a.get(k), dict) else {} for k in ("company", "notice", "policy"))
    langs = [x for x in _list(c.get("languages")) if _text(x)]
    if langs:
        flat["company.languages"] = ", ".join(langs)
    banned = [x for x in _list(p.get("banned_uses")) if _text(x)]
    if banned:
        flat["policy.banned_uses"] = "; ".join(banned) + "."
    items = _dicts(n.get("data_items"))
    if items:
        flat["notice.data_items_md"] = _bullets(
            [f"**{d.get('item', '?')}**{' (optional)' if d.get('optional') else ''}: used to "
             f"{', '.join(_list(d.get('purposes'))) or '(purpose missing)'}" for d in items])
    services = [x for x in _list(n.get("services")) if _text(x)]
    if services:
        flat["notice.purposes_md"] = _bullets(services)
    if "ai_features" in n:
        feats = _dicts(n.get("ai_features"))
        if feats:
            review = ("A person reviews AI answers before they count." if n.get("human_review") else
                      "AI answers are not reviewed by a person one by one.")
            flat["notice.ai_features_md"] = (_bullets([f"{f.get('feature', '?')}: uses {f.get('provider', '?')}"
                                                       for f in feats]) +
                                             f"\n\n{review} You can always ask to talk to a person instead.")
        else:
            flat["notice.ai_features_md"] = "We do not use AI on your personal data."
    if "processors" in n:
        flat["notice.processors_md"] = _bullets(
            [f"{x.get('name', '?')}, for {x.get('role', '?')} (data kept in {x.get('region', '?')})"
             for x in _dicts(n.get("processors"))]) or "- None."
    if "children" in n:
        flat["notice.children_text"] = (
            "If you are under 18, we need verifiable consent from your parent or lawful guardian before we use "
            "your data. We do not track children's behaviour or show them targeted ads." if n["children"] is True else
            "Our service is not meant for anyone under 18, and we do not knowingly collect their data. If you "
            "think a child has given us data, write to us and we will erase it.")
    return flat


def _has_braces(v) -> bool:
    if isinstance(v, dict):
        return any(_has_braces(x) for x in v.values())
    if isinstance(v, list):
        return any(_has_braces(x) for x in v)
    return isinstance(v, str) and ("{{" in v or "}}" in v)


def checks(a: dict) -> list[str]:
    """Plain problems that must be fixed before the pack goes to the client."""
    out = []
    for k in ("company", "notice", "policy"):
        if not isinstance(a.get(k), dict):
            out.append(f"{k}: missing or not an object")
    c, n, p = (a.get(k) if isinstance(a.get(k), dict) else {} for k in ("company", "notice", "policy"))
    if _has_braces(a):
        out.append("answers contain '{{' or '}}': write plain text, not template blanks")
    langs = c.get("languages")
    if not isinstance(langs, list) or "English" not in langs:
        out.append("company.languages: a list that includes English (plus the languages your customers read)")
    days = n.get("response_days")
    cap = MAX_RESPONSE_DAYS_NOW if date.today() < SPDI_UNTIL else MAX_RESPONSE_DAYS
    if isinstance(days, bool) or not isinstance(days, int) or not 0 < days <= cap:
        out.append(f"notice.response_days: a whole number of days, at most {cap} (SPDI Rules 2011 r.5(9) until 13 May 2027, then DPDP Rule 14(3))")
    logs = p.get("log_retention_days")
    if isinstance(logs, bool) or not isinstance(logs, int) or logs < MIN_LOG_DAYS:
        out.append(f"policy.log_retention_days: at least {MIN_LOG_DAYS} (DPDP Rule 8(3) asks for one year of logs)")
    try:
        gap = (date.fromisoformat(str(p.get("review_date"))) - date.fromisoformat(str(p.get("effective_date")))).days
        if not 0 < gap <= MAX_REVIEW_DAYS:
            out.append("policy.review_date: after effective_date and at most 12 months later")
    except ValueError:
        out.append("policy.effective_date and policy.review_date: dates as YYYY-MM-DD")
    items = _list(n.get("data_items"))
    if not items or len(_dicts(items)) != len(items):
        out.append("notice.data_items: list every personal data item you collect, each as an object (Rule 3)")
    for d in _dicts(items):
        if not _list(d.get("purposes")):
            out.append(f"notice.data_items: '{d.get('item')}' has no purpose; every item needs one (Rule 3)")
    if not _text(n.get("withdraw_how")) or not _text(n.get("rights_how")):
        out.append("notice.withdraw_how and notice.rights_how: give the link or button (Rule 3)")
    if not _text(c.get("grievance_email")):
        out.append("company.grievance_email: a contact for data questions is needed (Act s.8(9), Rule 9)")
    systems = _list(a.get("systems"))
    if not systems:
        out.append("systems: list at least one AI system for the model register")
    for i, s in enumerate(systems, start=1):
        if not isinstance(s, dict):
            out.append(f"systems[{i}]: must be an object")
            continue
        unknown = sorted(set(s) - set(REGISTER_COLS))
        if unknown:
            out.append(f"systems[{i}]: unknown column(s) {', '.join(unknown)}")
        if not _text(s.get("owner")):
            out.append(f"systems[{i}] ({s.get('name', '?')}): every AI system needs a named owner")
    return out


def fill(text: str, flat: dict) -> tuple[str, list[str]]:
    left = sorted({m.group(1) for m in BLANK.finditer(text) if m.group(1) not in flat})
    return BLANK.sub(lambda m: flat.get(m.group(1), m.group(0)), text), left


def register_csv(systems: list) -> str:
    buf = StringIO()
    w = csv.DictWriter(buf, fieldnames=REGISTER_COLS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for i, s in enumerate(_dicts(systems), start=1):
        w.writerow({**{k: "" for k in REGISTER_COLS}, "system_id": f"AI-{i:03d}",
                    **{k: _text(v) or "" for k, v in s.items()}})
    return buf.getvalue()


def client_copy(text: str) -> tuple[str, list[str]]:
    """Strip template-only parts: builder note, our footer, 'good practice' tags, notes for the client.
    Returns the document and the notes (they go into READ-ME-FIRST instead)."""
    text = TEMPLATE_NOTE.sub(CLIENT_NOTE, text, count=1)
    text = FOOTER.sub("\n", text).replace(GOOD_PRACTICE, "")
    notes = [ln[2:].strip() for ln in text.splitlines() if ln.startswith("> ")]
    text = re.sub(r"(?m)^> .*\n", "", text)
    return re.sub(r"\n{3,}", "\n\n", text), notes


def build(a: dict, out: Path) -> tuple[list[str], list[str], int]:
    """Writes the pack. Returns (open blanks, failed checks, number of lawyer points)."""
    flat = derive(a)
    out.mkdir(parents=True, exist_ok=True)
    blanks, lawyer, notes = [], 0, []
    for src, dst in (("ai-use-policy.md", "ai-usage-policy.md"), ("dpdp-privacy-notice.md", "privacy-notice.md")):
        filled, left = fill((TPL / src).read_text(encoding="utf-8"), flat)
        text, extra = client_copy(filled)
        notes += extra
        (out / dst).write_text(text, encoding="utf-8")
        blanks += [f"{dst}: {{{{{k}}}}}" for k in left]
        lawyer += text.count(LAWYER) - 1          # the first one is the note at the top
    (out / "model-register.csv").write_text(register_csv(_list(a.get("systems"))), encoding="utf-8")
    problems = checks(a)
    company = a.get("company") if isinstance(a.get("company"), dict) else {}
    name = _text(company.get("brand_name")) or "client"
    L = [f"# AI policy pack for {name}: read me first", "",
         f"Built {date.today().isoformat()} from your answers. These are drafts for your lawyer, "
         "not legal advice and not a certification.", "",
         "## What is in here", "",
         "- `ai-usage-policy.md`: rules for your staff on using AI, who owns what, incidents.",
         "- `privacy-notice.md`: your DPDP privacy notice, to publish as its own page after your lawyer's read.",
         "- `model-register.csv`: every AI system you use, its provider, data, region, owner and risk. Keep it current.",
         "", f"## {lawyer} points for your lawyer", "",
         f"Every line marked {LAWYER} in the two documents. Your lawyer reads those lines before anyone signs or "
         f"publishes. Remove the {LAWYER} marks and the note at the top before publishing. Laws and dates were "
         "checked on the build date; they can change.", "",
         "## Before you publish the privacy notice", ""]
    L += [f"- {x}" for x in notes]
    L += ["- Sections 4, 5 and 6 of the notice (AI, who else handles data, storage and retention) go beyond the "
          "minimum the Rules ask for; they help people trust you.", "", "## Still open", ""]
    L += [f"- {x}" for x in blanks + problems] or ["- Nothing: every blank is filled and every check passed."]
    (out / "READ-ME-FIRST.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return blanks, problems, lawyer


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("answers")
    ap.add_argument("--out", required=True)
    ap.add_argument("--draft", action="store_true", help="write the pack even with open blanks")
    a = ap.parse_args(argv)
    try:
        answers = json.loads(Path(a.answers).read_text(encoding="utf-8"))
        if not isinstance(answers, dict):
            raise ValueError("answers must be a JSON object")
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    blanks, problems, lawyer = build(answers, Path(a.out))
    for x in blanks + problems:
        print(f"open: {x}", file=sys.stderr)
    print(f"pack written to {a.out}: {lawyer} lawyer points, {len(blanks) + len(problems)} open item(s)")
    return 0 if a.draft or not (blanks or problems) else 1


if __name__ == "__main__":
    sys.exit(main())
