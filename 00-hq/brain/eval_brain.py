#!/usr/bin/env python3
"""Scores the company brain on the questions Akhil asks (eval_questions.json). 23 Dec 2026, after Akhil: "I am asking
questions it says I don't know and or zero".

  python3 eval_brain.py context [--code DIR] [--kb FILE] [--notion FILE] [--out FILE]
      Do the facts a right answer needs reach the model? Builds the brain's real prompt (live facts read from GitHub +
      the knowledge base search) for every question and checks each expected fact is in it. No model is called.
  python3 eval_brain.py answer  [same options] [--part I/N] [--pause SECONDS] [--sample N]
      The full answer from the free models, checked the same way, plus: a bare "I don't know" always fails.

--code DIR runs another copy of the brain (for example main's, to measure "before"). Reads GitHub with GH_TOKEN or
GITHUB_TOKEN and the models with their usual keys; it never sends, posts or writes (dry run, own state folder).
Prints scores per kind of question and writes the per-question results to --out (JSON) for comparison."""
import importlib, json, os, re, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
DONT_KNOW = re.compile(r"\b(i don'?t know|i do not know|not sure|no information|don'?t have (that|this|any) (info|data))\b", re.I)
SHOWED_WORK = re.compile(r"\b(i checked|i looked|i searched|checked|looked in|searched)\b", re.I)
GENERIC = {"no", "not", "yes", "tap", "you", "0", "2", "3", "12", "20", "28", "99", "none", "read", "reads", "wait"}


def load_brain(code, kb, notion):
    sys.path.insert(0, code)
    for m in ("util", "models", "knowledge", "notion", "talk", "brain"):
        sys.modules.pop(m, None)
    B = importlib.import_module("brain")
    env = dict(os.environ)
    env["BRAIN_STATE_DIR"] = tempfile.mkdtemp(prefix="brain-eval-")
    env["BRAIN_KB"] = kb
    if notion:
        env["BRAIN_NOTION_DB"] = notion
    env.pop("TELEGRAM_BOT_TOKEN", None)
    env.pop("TGCLOUD_TOKEN", None)
    b = B.build(["--dry-run"], env=env)
    b.cfg["limits"]["asks_per_day"] = 10_000
    b.cfg["limits"]["llm_calls_per_day"] = 10_000
    if hasattr(b, "kb") and kb:
        b.kb.path = kb
    b.say = lambda text, buttons=None: {"dry": True}
    return b


def old_context(b, q):
    """Main's answer() before 23 Dec evening, rebuilt here without the model call (it had no context())."""
    from knowledge import Knowledge
    b.notion  # noqa: B018
    pending = bool(Knowledge.PENDING.search(q))
    hits = b.kb.search(q, k=14 if pending else 10, kinds=("owner-queue",) if pending else None)
    facts = b.live_facts()
    km = b.kb.meta()
    if pending and km.get("owner_queue"):
        facts["open_items_in_akhils_queue_file"] = int(km["owner_queue"])
    src = "\n\n".join(f"[{i}] {h['src']} ({h['date']}) · {h['title']}\n{h['body'][:1600]}" for i, h in enumerate(hits, 1))
    return json.dumps(facts, ensure_ascii=False)[:5000] + "\n" + src


def live_values(b):
    vals = {}
    try:
        vals["open_prs"] = str(len(b.gh.pulls()))
    except Exception as e:
        print(f"open PR count: {e}", file=sys.stderr)
    vals["owner_queue"] = str(b.kb.meta().get("owner_queue", ""))
    return vals


def groups(item, vals, mode):
    out = []
    for g in item["expect"]:
        alts = [vals.get(a[1:], a) if a.startswith("$") else a for a in g]
        alts = [a.lower() for a in alts if a]
        if mode == "context":
            alts = [a for a in alts if a not in GENERIC and len(a) > 1]
        if alts:
            out.append(alts)
    return out


def check(text, gs):
    low = text.lower().replace("₹", "")
    missing = [g for g in gs if not any(a in low for a in g)]
    return not missing, missing


def run(mode, code, kb, notion, out, part="1/1", pause=0.0, sample=0):
    with open(os.path.join(HERE, "eval_questions.json")) as f:
        qs = json.load(f)["questions"]
    i, n = (int(x) for x in part.split("/"))
    qs = qs[(i - 1) * len(qs) // n:i * len(qs) // n]  # parts let two runs take turns on the same free quotas
    if sample:  # every k-th question, for slow runs (the local model on 2 CPU cores)
        qs = qs[::max(1, len(qs) // sample)][:sample]
    b = load_brain(code, kb, notion)
    try:
        b.watch()  # the live facts the server keeps: money, blockers, open PRs, scorecard
    except Exception as e:
        print(f"watch: {type(e).__name__} {e}"[:200], file=sys.stderr)
    if notion and getattr(b, "notion", None) and not os.path.exists(notion):  # one Notion read per file, shared by parts
        for _ in range(8):
            if not b.notion.index_step(notion, pause=0.2):
                break
    vals = live_values(b)
    rows, per = [], {}
    for item in qs:
        gs = groups(item, vals, mode)
        if mode == "context":
            if not gs:
                continue
            text = (lambda c: c[0] + "\n" + c[1])(b.context(item["q"])) if hasattr(b, "context") else old_context(b, item["q"])
            ok, missing = check(text, gs)
            why = "" if ok else f"missing {missing}"
        else:
            time.sleep(pause)  # free models limit requests per minute; Akhil does not ask 56 questions a minute
            t0 = time.time()
            text = b.answer(item["q"]) or ""
            secs = round(time.time() - t0, 1)
            ok, missing = check(text, gs)
            bare = bool(DONT_KNOW.search(text)) and not SHOWED_WORK.search(text)
            ok = ok and bare is False and bool(text)
            why = "no answer" if not text else ("bare 'I don't know'" if bare else ("" if not missing else f"missing {missing}"))
        rows.append({"id": item["id"], "cat": item["cat"], "q": item["q"], "ok": ok, "why": why,
                     **({"answer": text[:1200], "seconds": secs} if mode == "answer" else {})})
        p = per.setdefault(item["cat"], [0, 0])
        p[0] += ok
        p[1] += 1
        tag = re.search(r"\(([\w./:@ -]{2,60})\)\s*$", text) if mode == "answer" else None  # the model's name only
        took = f" [{rows[-1]['seconds']} s, {tag.group(1) if tag else '?'}]" if mode == "answer" else ""
        print(f"{'PASS' if ok else 'FAIL'} {item['id']} {item['q']}{took}" + (f"  ({why})"[:160] if why else ""), flush=True)
    total = sum(r["ok"] for r in rows)
    print(f"\n{mode} score: {total}/{len(rows)}  " + "  ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(per.items())))
    if out:  # parts add up in one file
        old = json.load(open(out)) if os.path.exists(out) else {"rows": []}
        rows = [r for r in old["rows"] if r["id"] not in {x["id"] for x in rows}] + rows
        per = {}
        for r in rows:
            p = per.setdefault(r["cat"], [0, 0])
            p[0] += r["ok"]
            p[1] += 1
        with open(out, "w") as f:
            json.dump({"mode": mode, "score": sum(r["ok"] for r in rows), "of": len(rows), "per": per, "rows": rows}, f, indent=1)
    return total, len(rows)


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("context", "answer"):
        print(__doc__)
        sys.exit(2)
    run(a[0], os.path.abspath(arg(a, "--code", HERE)), arg(a, "--kb", os.environ.get("BRAIN_KB", "")),
        arg(a, "--notion"), arg(a, "--out"), arg(a, "--part", "1/1"), float(arg(a, "--pause", "0")), int(arg(a, "--sample", "0")))
