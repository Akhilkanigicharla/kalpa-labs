#!/usr/bin/env python3
"""Answers from the work record, picked by a model and printed by code (31 Dec 2026).

Word matching gave wrong causes ("why did the deploy fail" got an unrelated one), so:
  1. a free model only PICKS: it sees the question (any language, his spelling) and one short title per fact, entry and
     list, and returns ids or "none". It never writes the answer;
  2. code refuses any id not in that list, prints the picked items itself, and a model of another family answers one
     question: does this answer the question, yes or no. No: "Not in the record";
  3. a "why ... fail/stop/lose" question never takes a cause copied from a PR's "Before:" text (what a change was for),
     only one written about that failure;
  4. with no model, only exact matches answer (the question equals a fact's label or an entry's question).
Lists (a day, today, what waits on Akhil, what is on sale) are made by code from the record, the checkout list and the
open-work list. ask(messages) -> (text, model_family) is passed in: the brain's own models, or a small client in CI."""
import json
import re
from datetime import datetime, timezone

import ask as A
import work as W

FAIL = re.compile(r"\b(fail|failed|failing|broke|broken|error|stop|stopped|down|lose|losing|loss|crash|wrong|not working)\b|"
                  r"enduku|ledu|aagi|poyindi|loss lo", re.I)
PICK = """You pick records that answer a question. You never answer it yourself.
The question may be in English, Telugu, Tenglish or with spelling mistakes.
Pick from the list below only, by its id exactly as written (for example "#12" or "L:sale"). Pick at most 3.
Rules:
- What happened on a day, or what someone did on a day or today: pick only L:day:YYYY-MM-DD or L:today
  (dates are in 2026 for June to December, 2027 for January to May).
- What can be bought, what is on sale, or a product's price: pick only L:sale.
- What waits on Akhil, what is pending on him: pick only L:pending.
- A why question (why, enduku): pick only items marked "cause of a problem" or "purpose of a change" that are about
  exactly that thing.
- If nothing answers the question itself, pick none. A related item is not an answer.
Reply with JSON only: {"ids": ["#12"]} or {"ids": []}.

LIST:
"""
CHECK = """Does the ANSWER below directly answer the QUESTION? The question may be in English, Telugu or Tenglish.
Say yes only if a person who asked this would accept it as the answer. Say no if it answers a different question,
gives a cause for something else, is only related information, or only shares a few words with it.
Reply with one word: yes or no.

QUESTION: {q}

ANSWER:
{a}"""


def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", str(s).lower()))


def items(idx):
    """Every pickable thing with a short id and one-line title. Returns (lines, by_id)."""
    W.use(idx)
    lines, by, n = [], {}, 0
    for f in W.all_facts():
        n += 1
        fid = f"#{n}"
        by[fid] = ("fact", f)
        lines.append(f"{fid} | fact | {f.get('label') or f['key']} ({f['kind']})")
    for e in sorted(W.entries(), key=lambda e: e.get("when", e["at"])):
        if e["_replaced"]:
            continue
        n += 1
        eid = f"#{n}"
        by[eid] = ("entry", e)
        kind = "" if not e.get("cause") else (" | purpose of a change" if e["cause"].startswith("From the PR's own text") else " | cause of a problem")
        lines.append(f"{eid} | {e.get('when', e['at'])[:10]} | {A.writer_name(e)} | {e['changed'][:80]}{kind}")
    return lines, by


def parse_ids(text, by):
    """The ids a picker returned, only those in the list (anything else is refused)."""
    try:
        got = json.loads(re.search(r"\{[\s\S]*\}", text or "").group(0)).get("ids", [])
    except (AttributeError, ValueError, TypeError):
        return []
    ok = []
    for x in got if isinstance(got, list) else []:
        x = str(x).strip()
        x = "#" + x.lstrip("#ef") if re.fullmatch(r"[#ef]?\d{1,4}", x) else x  # "#12", "12" and "e12" are one id
        if x in by or x in ("L:sale", "L:pending", "L:today") or re.fullmatch(r"L:day:20\d\d-\d\d-\d\d", x):
            ok.append(x)
    return ok[:3]


def show(pid, by, question, lists, now):
    """The answer for one picked id, printed by code. None when it may not answer this question."""
    if pid == "L:sale":
        return lists.get("sale") or None
    if pid == "L:pending":
        return lists.get("pending") or None
    if pid.startswith("L:"):
        day = now.strftime("%Y-%m-%d") if pid == "L:today" else pid[6:]
        rows = [e for e in W.entries() if not e["_replaced"] and e.get("when", e["at"])[:10] == day]
        if not rows:
            return f"Nothing in the record for {day}."
        rows.sort(key=lambda e: e.get("when", e["at"]))
        head = f"{len(rows)} changes in the record for {day}" + (", the first 6:" if len(rows) > 6 else ":")
        return head + "\n" + "\n".join(A.line(e) for e in rows[:6])
    kind, it = by[pid]
    why = re.search(r"^\s*why\b|\bwhy\b|en?d+h?uku", question, re.I)
    if kind == "fact":
        return None if why else A.say_fact(it["key"])  # a figure is not a cause
    if why or FAIL.search(question):
        if not it.get("cause"):
            return None
        if FAIL.search(question) and it["cause"].startswith("From the PR's own text"):
            return None  # what a change was for is not the cause of a failure
        chk = f"checked by {it['checked_by']}" if it.get("checked_by") else "not checked yet"
        still = f" Still open: {it['next']}." if it.get("next") else ""
        return f"{it['cause'].rstrip('.')}.{still} (Recorded by {A.writer_name(it)}, {'seen' if it.get('known') == 'seen' else 'inferred'}, {chk}.)"
    return A.line(it)


def exact(question, by):
    q = norm(question)
    for pid, (kind, it) in by.items():
        if q and q in (norm(it.get("label", "")), norm(it.get("asked", ""))):
            return pid
    return None


def reply(question, idx, ask=None, check=None, lists=None, now=None):
    """(answer, how). ask/check: callables (messages) -> (text, family). check must be of another family."""
    now, lists = now or datetime.now(timezone.utc), lists or idx.get("lists", {})
    lines, by = items(idx)
    if ask is None:
        pid = exact(question, by)
        out = pid and show(pid, by, question, lists, now)
        return (out, "exact match, no model") if out else ("Not in the record.", "no model: only exact matches answer")
    text, fam = ask([{"role": "system", "content": PICK + "\n".join(lines)}, {"role": "user", "content": question}])
    ids = parse_ids(text, by)
    shown = [s for s in (show(p, by, question, lists, now) for p in ids) if s]
    if not shown:
        return "Not in the record.", f"picked by {fam or 'none'}: none fits"
    answer = "\n".join(shown)
    if check is None:
        return answer, f"picked by {fam}; not checked by a second model"
    verdict, fam2 = check([{"role": "user", "content": CHECK.format(q=question, a=answer)}], fam)
    if not re.match(r"\W*yes\b", str(verdict or ""), re.I):
        return "Not in the record.", f"picked by {fam}, refused by {fam2 or 'no second model'} ({str(verdict or '')[:40]!r})"
    return answer, f"picked by {fam}, confirmed by {fam2}"


def lists_from(catalog, open_work):
    """The code-made lists: what can be bought now (checkout list items on sale) and what waits on Akhil (open work)."""
    sale = []
    for k, it in sorted((catalog or {}).get("items", {}).items()):
        if it.get("on_sale"):
            amt = it["amount"] / 100
            cur = {"INR": "Rs ", "USD": "$", "EUR": "EUR "}.get(it.get("currency"), it.get("currency", "") + " ")
            sale.append(f"{it.get('name', k)}: {cur}{amt:,.0f}" if amt == int(amt) else f"{it.get('name', k)}: {cur}{amt:,.2f}")
    pend = [f"{w.get('id')}: {w.get('title', '')[:90]}" for w in open_work or () if w.get("waits") == "akhil" and w.get("status") == "open"]
    return {"sale": ("On sale in the checkout list (main branch; the live site runs the 27 Dec version):\n" + "\n".join(sale)) if sale else "",
            "pending": (f"{len(pend)} items wait on Akhil in the open-work list:\n" + "\n".join(pend[:12])) if pend else ""}
