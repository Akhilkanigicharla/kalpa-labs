#!/usr/bin/env python3
"""Turn what the hands (hands.mjs) and the eyes (run_job.py) saw into plain faults, and file them as open work.

  judge.py --hands DIR [--eyes DIR] --out DIR            faults.json + summary.md (changes nothing anywhere)
  judge.py --out DIR --record --shots URL                one open-work job per page with faults; closes the fixed ones

Everything read here was written by a job that opened web pages (and, for the eyes, ran Freefall), so it is treated as
data: only known fields are read, every text is cut, and addresses, e-mails and phone numbers are taken out before
anything is saved on the public open-work list. Sure faults come from the hands (exact). The model's look is a hint.
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DARK_BELOW, WIDE_OVER, FEW_WORDS = 50, 4, 40
SAYS_WRONG = re.compile(r"\b(yes\b[^.]{0,60}\berror|shows? an? error|looks? broken|is broken|not found|404|blank page|failed to load|cannot be reached)", re.I)
# "does not show any error or look broken" says the page is fine: such phrases are taken out before the search above
NOT_WRONG = re.compile(r"\b(no|not|never|without|isn't|doesn't|don't|aren't)\b[^.!?]{0,50}?\b(errors?|broken(ness)?|breaks?)\b([^.!?]{0,20}\b(or|nor)\b[^.!?]{0,20}\b(errors?|broken(ness)?|breaks?)\b)?", re.I)


def clean(text, limit=160) -> str:
    t = re.sub(r"https?://\S+|\S+@\S+\.\S+|\+?\d[\d ()-]{8,}\d", "…", str(text))
    return re.sub(r"[^\w\s.,:;'\"()₹$%/&+?!·…-]", "", t).strip()[:limit]


def read(path: pathlib.Path) -> dict:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def faults_for(job: dict, hands: dict, eyes: dict) -> tuple[list, dict]:
    """([(sure, what)], facts) for one page."""
    out, first = [], (hands.get("steps") or [{}])[0] if isinstance(hands.get("steps"), list) else {}
    first = first if isinstance(first, dict) else {}
    end = hands.get("end") if isinstance(hands.get("end"), dict) else {}
    facts = {"heading": clean((first.get("h1") or [""])[0] if isinstance(first.get("h1"), list) else "", 100), "title": clean(first.get("title", ""), 100),
             "ends_at": clean(f"{end.get('kind', '')}: {end.get('text') or end.get('why') or ''}", 100), "look": clean(eyes.get("answer", ""), 240),
             "taps": max(0, len(hands.get("steps") or []) - 1)}
    add = lambda what, sure=True: out.append((sure, clean(what, 220)))
    if not hands:
        add("the hands did not get to this page at all (no result)")
        return out, facts
    status = hands.get("status")
    if hands.get("error"):
        add(f"the page did not open: {hands['error']}")
    elif (isinstance(status, int) and status >= 400) or first.get("netlify404"):
        add(f"the address answers 'page not found' (status {status}): not deployed, or moved")
        return out, facts   # one fault says it all: nothing else on an error page is worth a line
    else:
        if not facts["heading"]:
            add("no main heading a visitor can see")
        if isinstance(first.get("words"), int) and first["words"] < FEW_WORDS:
            add(f"the page is almost empty ({first['words']} words)")
        if isinstance(first.get("overflow"), (int, float)) and first["overflow"] > WIDE_OVER:
            add(f"the page is {int(first['overflow'])} px wider than a phone screen, so it scrolls sideways")
        if isinstance(first.get("light"), (int, float)) and first["light"] < DARK_BELOW:
            add("the page background is dark; the company standard is a white page")
        kind = end.get("kind")
        if kind == "none":
            add("no main button a customer can tap")
        elif kind == "stuck":
            add(f"the main button '{end.get('text', '')}' does nothing when tapped ({end.get('why', '')})")
        elif kind == "long":
            add("4 taps from the top of the page do not reach a buy, sign-up, install or contact step")
        elif end.get("ok") is False:
            add(f"the main button '{end.get('text', '')}' points to something that is missing ({end.get('target', '')})")
        elif job.get("sells") and kind == "contact":
            add(f"the main path ends at '{end.get('text', '')}' (a chat), not at a way to buy or sign up", sure=False)
    for key, label in (("js_errors", "script error on the page"), ("bad_requests", "its own file failed to load"), ("broken_links", "broken link")):
        got = [clean(x, 90) for x in hands.get(key) or [] if isinstance(x, str)]
        if got:
            add(f"{label}{'s' if len(got) > 1 else ''} ({len(got)}): " + "; ".join(got[:3]))
    if eyes and eyes.get("status") == "done" and SAYS_WRONG.search(NOT_WRONG.sub(" ", facts["look"])):
        add(f"the free model's look says something is wrong: \"{facts['look'][:140]}\" (check before fixing)", sure=False)
    return out, facts


def judge(hands_dir, eyes_dir, cfg) -> dict:
    pages = []
    for pid, job in cfg["jobs"].items():
        h = read(pathlib.Path(hands_dir) / pid / "hands.json")
        e = read(pathlib.Path(eyes_dir) / pid / "result.json") if eyes_dir else {}
        found, facts = faults_for(job, h, e)
        pages.append({"id": pid, "name": job["name"], "world": job["world"], "faults": [{"sure": s, "what": w} for s, w in found], **facts})
    return {"day": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"), "pages": pages,
            "no_page": cfg.get("no_page", {}), "faults": sum(len(p["faults"]) for p in pages)}


def summary(res: dict, shots: str = "") -> str:
    bad = [p for p in res["pages"] if p["faults"]]
    lines = [f"## Brain's eyes and hands, {res['day']}", "",
             f"{len(res['pages'])} product pages opened like a customer on a phone; {len(bad)} have something wrong ({res['faults']} findings). "
             "Nothing was typed, sent, bought or signed up for.", "", "| Page | Heading seen | Main path ends at | Wrong |", "|---|---|---|---|"]
    for p in res["pages"]:
        lines.append(f"| {p['name']} | {p['heading'] or '(none)'} | {p['taps']} tap(s), {p['ends_at']} | {len(p['faults']) or 'nothing found'} |")
    for p in bad:
        lines += ["", f"**{p['name']}**" + (f" ([picture]({shots}/{p['id']}/step0.png))" if shots else "")]
        lines += [f"- {'' if f['sure'] else '(to check) '}{f['what']}" for f in p["faults"]]
    looks = [p for p in res["pages"] if p["look"]]
    if looks:
        lines += ["", "What the free model said when it looked (a hint, not a measurement):"] + [f"- {p['name']}: {p['look']}" for p in looks]
    if res["no_page"]:
        lines += ["", "No public page to open: " + "; ".join(f"{k} ({v})" for k, v in res["no_page"].items()) + "."]
    return "\n".join(lines) + "\n"


def record(res: dict, shots: str, root: str) -> list:
    """One open-work job per page with faults (EYES-<page>); a page that is clean again comes off the list."""
    sys.path.insert(0, str(HERE.parent / "crew"))
    import open_work
    from crew import now
    open_now = {i["id"] for i in open_work.items(root) if i.get("status") == "open"}
    did = []
    for p in res["pages"]:
        jid = "EYES-" + p["id"]
        if not [f for f in p["faults"] if f["sure"]]:   # hints alone stay in the summary; a team gets a job only for a sure fault
            if jid in open_now:
                open_work.done(root, jid); did.append(f"{jid}: clean again, closed")
            continue
        steps = [("" if f["sure"] else "(check first) ") + f["what"] for f in p["faults"]] + [f"picture of the page as the customer saw it: {shots}/{p['id']}/step0.png",
                 "fix it, then start the workflow 'Brain eyes and hands' again: the job closes by itself when the page is clean"]
        item = {"id": jid, "title": f"{p['name']}: {len(p['faults'])} thing(s) a visitor hits (daily look {res['day']})", "next": steps, "waits": "team",
                "world": p["world"], "status": "open", "touched": now().isoformat(timespec="seconds")}
        bad = open_work.problems(item, root)
        if bad:
            did.append(f"{jid}: not saved ({'; '.join(bad)})"); continue
        open_work.save(root, item); did.append(f"{jid}: saved for the {p['world']} team")
    return did


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hands"); ap.add_argument("--eyes"); ap.add_argument("--out", required=True)
    ap.add_argument("--record", action="store_true"); ap.add_argument("--shots", default="")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.hands:
        res = judge(a.hands, a.eyes, json.loads((HERE / "jobs.json").read_text(encoding="utf-8")))
        (out / "faults.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    res = read(out / "faults.json")
    if not res.get("pages"):
        print("no result to judge", file=sys.stderr); return 2
    text = summary(res, a.shots)
    if a.record:
        text += "\nOpen work list:\n" + "\n".join(f"- {d}" for d in record(res, a.shots, os.getcwd()) or ["nothing to change"]) + "\n"
    (out / "summary.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
