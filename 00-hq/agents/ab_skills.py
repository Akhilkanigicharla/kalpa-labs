"""A625 proof: do the wired craft/vendor skills actually make an agent's work better, and what do they cost in tokens?

Five real jobs, one per kind of department (marketing copy, product page, code fix, test, sales reply). Each is run on the
free-model route TWICE on the SAME model: once WITHOUT the craft block (old), once WITH it (new). A blind judge from another
model family (it is never told which is which, and the order is shuffled) picks the better one or a tie. We keep a skill only
where new wins or ties; a skill that loses is dropped or mended, because longer instructions also eat the free daily limit.
Token cost (prompt + completion) is reported old vs new for every job. Needs the model keys, so it runs on a GitHub runner.

Usage: python3 00-hq/agents/ab_skills.py [out_dir]
"""
import json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner  # noqa: E402
import craft   # noqa: E402

random.seed(6)

JOBS = [
    ("marketing copy", "marketing", "mkt_copy",
     "Write a launch caption, three sentences at most, for Map Story: a free tool that turns a trip's photos into an "
     "animated map of the journey. Travellers worldwide. Warm, human, professional; no hype."),
    ("product page", "content", "copy",
     "Write the top of the Tab Lifeboat product page: a one-line headline and two short paragraphs. It saves your open "
     "browser tabs into named spaces so you never lose your work. Free plan 3 spaces, Pro up to 12. No invented numbers."),
    ("code fix", "eng", "code",
     "A Python function reads a JSON file every call and is slow in a loop. Describe the fix (cache the parse, guard a "
     "missing file) and show the corrected function. Keep it small and correct."),
    ("test", "quality", "review",
     "Write a short unit-test plan and one example test for a function `company_facts()` that must stay under a 3300-char "
     "cap and must always contain the 'SEBI' guardrail line. Say what each test proves."),
    ("sales reply", "sales", "copy",
     "A small shop owner asked by email whether BotBhai is worth it for them. Reply in four sentences: honest, no pressure, "
     "name the free 14-day pilot, and that pricing starts after the pilot only if it helped. Warm and plain."),
]


def base_prompt(root, kind, role):
    skill = runner.skill_core(kind, root)
    if role:
        skill = (runner.org.role_skill_core(role, root) + "\n\n" + skill).strip()
    who = f"You are the {role['name']} of Kalpa Labs." if role and role.get("name") else "You are a Kalpa Labs agent."
    base = f"{runner.RULES}\n{runner.style_rules(root)}\n{who}"
    if skill:
        base += f"\nYOUR ROLE SKILL ({kind}):\n{skill}"
    return base


def run_once(sys_msg, user, route, env):
    usage = {}

    def post(url, hdr, pay):
        body = runner.http_post(url, hdr, pay)
        u = body.get("usage") or {}
        usage["prompt"] = u.get("prompt_tokens"); usage["completion"] = u.get("completion_tokens"); usage["total"] = u.get("total_tokens")
        return body

    text, model = runner.call(route, [{"role": "system", "content": sys_msg}, {"role": "user", "content": user}], env, post)
    return text, model, usage


def judge(brief, a, b, writer_model, env):
    """A blind, different-family judge: which of A/B better serves the brief, or TIE. Returns 'A'|'B'|'TIE' + reason."""
    js = runner.judges_for(writer_model)
    msg = [{"role": "system", "content": "You are a strict editor. Two drafts answer the same brief. Say which better serves "
            "it, or TIE if equal. Reply as JSON: {\"winner\":\"A\"|\"B\"|\"TIE\",\"why\":\"one short line\"}. Judge only quality."},
           {"role": "user", "content": f"BRIEF:\n{brief}\n\nDRAFT A:\n{a}\n\nDRAFT B:\n{b}"}]
    text, _ = runner.call(js, msg, env, runner.http_post)
    try:
        v = json.loads((text or "").strip().strip("`").replace("json", "", 1))
        w = str(v.get("winner", "TIE")).upper()
        return (w if w in ("A", "B", "TIE") else "TIE"), str(v.get("why", ""))[:160]
    except Exception:
        t = (text or "").upper()
        return ("A" if "A" in t[:8] and "B" not in t[:8] else "B" if "B" in t[:8] else "TIE"), "unparsed"


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ab-skills"
    os.makedirs(out_dir, exist_ok=True)
    env = dict(os.environ)
    root = runner.ROOT
    rows = []
    for label, dept, kind, user in JOBS:
        role = {"id": dept + "-ab", "dept": dept, "kind": kind, "name": f"{dept} agent"}
        base = base_prompt(root, kind, role)
        block = craft.craft_rules(kind, role, root)
        route = runner.ROUTES.get(kind, runner.ROUTES["copy"])
        off_text, off_model, off_u = run_once(base, user, route, env)
        # same model both sides: pin the one the OFF run used
        pin = [m for m in route if off_model and m[2] == off_model] or route
        on_text, on_model, on_u = run_once(base + "\n" + block, user, pin, env)
        verdict = reason = "skipped (a run returned nothing)"
        if off_text and on_text:
            if random.random() < 0.5:
                w, reason = judge(user, on_text, off_text, on_model or off_model, env); new_is = "A"
            else:
                w, reason = judge(user, off_text, on_text, on_model or off_model, env); new_is = "B"
            verdict = "tie" if w == "TIE" else ("new wins" if w == new_is else "old wins")
        rows.append({"job": label, "dept": dept, "kind": kind, "model": on_model or off_model,
                     "craft_block_chars": len(block), "verdict": verdict, "why": reason,
                     "tokens_old": off_u, "tokens_new": on_u, "old_output": off_text, "new_output": on_text})
        print(f"[{label}] {verdict} | model {on_model or off_model} | +{len(block)} craft chars | old {off_u} new {on_u}")
    json.dump(rows, open(os.path.join(out_dir, "ab-skills.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    md = ["# Skills A/B - 5 real jobs, blind cross-family judge (new = with the wired skills)", "",
          "| Job | Dept/kind | Verdict | Craft block | Tokens old->new (total) | Judge said |", "|---|---|---|---|---|---|"]
    keep = drop = 0
    for r in rows:
        ot = (r["tokens_old"] or {}).get("total"); nt = (r["tokens_new"] or {}).get("total")
        md.append(f"| {r['job']} | {r['dept']}/{r['kind']} | **{r['verdict']}** | +{r['craft_block_chars']} ch | {ot}->{nt} | {r['why']} |")
        if r["verdict"] in ("new wins", "tie"):
            keep += 1
        elif r["verdict"] == "old wins":
            drop += 1
    md += ["", f"Keep (new wins or ties): {keep}/{len(rows)}. Lost (drop or mend the skill for that kind): {drop}/{len(rows)}."]
    open(os.path.join(out_dir, "ab-skills.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        open(summ, "a", encoding="utf-8").write("\n".join(md) + "\n")
    print("\nwrote", out_dir)


if __name__ == "__main__":
    main()
