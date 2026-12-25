"""A/B proof: do the craft/vendored skills make a real agent's work better?

Runs several real marketing tasks of the HARDER kinds (SEO/AEO audit, launch plan, long post,
research brief) twice each on the free-model route - once with the craft skills in the prompt,
once without - on the SAME free model both sides, then a BLIND judge from a DIFFERENT model family
picks the better draft without being told which side used skills. Prints which side won per task and
where the skills did worse, so a human can decide whether the skills earn their place.

Needs the model API keys in the environment (repo secrets), so it runs on a GitHub runner, not a
plain session. Writes nothing public.

Usage: python3 00-hq/agents/ab_skills.py [out_dir]
"""
import json, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner  # noqa: E402
import craft  # noqa: E402

# Harder kinds than the caption test. No invented facts: these ask for craft/structure, so the
# judge scores usefulness + craft, and the facts gate (facts_check/facts_judge) checks accuracy
# separately. Each is a real task our marketing agents actually do.
TASKS = [
    {"id": "seo-audit", "kind": "mkt_check",
     "user": ("Write the on-page SEO and AI-answer-engine (AEO) audit for a free web tool's landing "
              "page. List the 8 highest-impact fixes, each with one line on why it matters and how to "
              "check it. Generic page; invent no metrics.")},
    {"id": "launch-plan", "kind": "mkt_plan",
     "user": ("Draft a one-week launch plan for a new paid add-on to a free tool, for a worldwide "
              "audience. One channel per day (choose the 7), the single idea for each day, and the one "
              "number to watch. No budgets you cannot justify.")},
    {"id": "long-post", "kind": "mkt_copy",
     "user": ("Write a 120-150 word Instagram caption introducing a made-for-you video service built "
              "on a free map tool. Warm, human, professional; no hype, no emoji spam; end with one "
              "clear next step.")},
    {"id": "research-brief", "kind": "mkt_research",
     "user": ("In 6 bullets, explain what makes a short history/geography explainer video shareable, "
              "for a content team. Each bullet one concrete, testable idea.")},
    {"id": "skill-launch", "kind": "mkt_plan",
     "user": ("Outline a 3-step launch-post plan for a Claude skill aimed at people who already pay "
              "for Claude. For each step give the hook, the proof, and the call to action.")},
    {"id": "aeo-schema", "kind": "mkt_check",
     "user": ("List 6 schema.org structured-data and llms.txt items a product landing page should "
              "expose so AI answer engines cite it correctly, each with a one-line reason.")},
]


def base_prompt(kind, root):
    who = "You are a Kalpa Labs marketing specialist."
    return f"{who}\n{runner.RULES}\n{runner.style_rules(root)}"


def unwrap(out):
    text, model = out if isinstance(out, tuple) else (out, "?")
    if isinstance(text, tuple):
        text = text[0]
    return text, model


def run_once(route, sys_msg, user, env):
    return unwrap(runner.call(route, [{"role": "system", "content": sys_msg},
                                      {"role": "user", "content": user}], env, runner.http_post))


def route_for_model(kind, model):
    for r in runner.ROUTES[kind]:
        if len(r) > 2 and r[2] == model:
            return [r]
    return runner.ROUTES[kind]


JUDGE_SYS = (
    "You are a strict senior editor. You will see a TASK and two drafts, A and B, that answer it. "
    "Judge only on how well each serves a real reader: usefulness, specificity, and craft. "
    "You are NOT told how either was produced; do not guess. "
    'Reply with ONLY one JSON object, no prose: '
    '{"winner":"A"|"B"|"tie","a_use":1-5,"a_craft":1-5,"b_use":1-5,"b_craft":1-5,"why":"one sentence"}'
)


def judge(task_user, a_text, b_text, writer_model, env):
    seats = runner.judges_for(writer_model) or runner.JUDGES
    user = (f"TASK:\n{task_user}\n\n--- DRAFT A ---\n{a_text}\n\n--- DRAFT B ---\n{b_text}\n\n"
            "Which draft better serves the task? Reply with the JSON object only.")
    text, jmodel = unwrap(runner.call(seats, [{"role": "system", "content": JUDGE_SYS},
                                              {"role": "user", "content": user}], env, runner.http_post))
    m = re.search(r"\{.*\}", text or "", re.S)
    data = {}
    if m:
        try:
            data = json.loads(m.group(0))
        except Exception:
            data = {}
    return data, jmodel, text


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ab-skills"
    os.makedirs(out_dir, exist_ok=True)
    env = dict(os.environ)
    root = runner.ROOT
    rng = random.Random(6)  # fixed seed so the blind A/B order is reproducible

    rows, skills_win, base_win, tie, unjudged = [], 0, 0, 0, 0
    for t in TASKS:
        kind = t["kind"]
        role = {"id": f"ab-{t['id']}", "dept": "marketing", "kind": kind}
        base = base_prompt(kind, root)
        craft_block = craft.craft_rules(kind, role, root)
        sys_off = base
        sys_on = base + "\n" + craft_block

        # run WITHOUT skills first to learn which model answered, then force the SAME model WITH skills
        off_text, off_model = run_once(runner.ROUTES[kind], sys_off, t["user"], env)
        on_text, on_model = run_once(route_for_model(kind, off_model), sys_on, t["user"], env)

        # blind: randomly assign on/off to A/B so the judge can't infer by position
        on_is_a = rng.random() < 0.5
        a_text, b_text = (on_text, off_text) if on_is_a else (off_text, on_text)
        data, jmodel, raw = judge(t["user"], a_text, b_text, off_model, env)
        w = str(data.get("winner", "")).upper()
        if w in ("A", "B"):
            winner = "skills" if (w == "A") == on_is_a else "no-skills"
        elif w == "TIE":
            winner = "tie"
        else:
            winner = "unjudged"

        if winner == "skills":
            skills_win += 1
        elif winner == "no-skills":
            base_win += 1
        elif winner == "tie":
            tie += 1
        else:
            unjudged += 1

        on_scores = (data.get("a_use"), data.get("a_craft")) if on_is_a else (data.get("b_use"), data.get("b_craft"))
        off_scores = (data.get("b_use"), data.get("b_craft")) if on_is_a else (data.get("a_use"), data.get("a_craft"))
        rows.append({
            "id": t["id"], "kind": kind, "model": off_model, "judge_model": jmodel,
            "winner": winner, "craft_block_chars": len(craft_block),
            "on_model_check": on_model, "same_model": on_model == off_model,
            "on_scores_use_craft": on_scores, "off_scores_use_craft": off_scores,
            "why": data.get("why", ""),
            "with_skills_output": on_text, "without_skills_output": off_text,
            "judge_raw": raw,
        })

    worse = [r["id"] for r in rows if r["winner"] == "no-skills"]
    summary = {
        "tasks": len(TASKS), "skills_win": skills_win, "no_skills_win": base_win,
        "tie": tie, "unjudged": unjudged,
        "skills_did_worse_on": worse,
        "verdict": ("skills help" if skills_win > base_win and skills_win >= 2
                    else "no clear gain" if skills_win <= base_win else "mixed"),
        "rows": rows,
    }
    with open(os.path.join(out_dir, "skills-rerun.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    lines = [f"# A/B: do the craft skills improve the HARDER-kind work?\n",
             f"Same free model both sides; a blind judge from a different family picked the winner.\n",
             f"**{skills_win} skills / {base_win} no-skills / {tie} tie / {unjudged} unjudged** out of {len(TASKS)}.",
             f"Verdict: **{summary['verdict']}**.",
             (f"Skills did worse on: {', '.join(worse)}." if worse else "Skills were not beaten on any task."), ""]
    for r in rows:
        lines.append(f"## {r['id']} ({r['kind']}) - winner: {r['winner']}")
        lines.append(f"model {r['model']}; judge {r['judge_model']}; same-model={r['same_model']}; "
                     f"on-scores(use,craft)={r['on_scores_use_craft']} off-scores={r['off_scores_use_craft']}")
        lines.append(f"why: {r['why']}\n")
        lines.append(f"### WITH skills\n{r['with_skills_output']}\n\n### WITHOUT skills\n{r['without_skills_output']}\n")
    report = "\n".join(lines)
    with open(os.path.join(out_dir, "skills-rerun.md"), "w", encoding="utf-8") as f:
        f.write(report)
    print(report[:4000])
    print(f"\n[summary] skills {skills_win} / no-skills {base_win} / tie {tie} / unjudged {unjudged}")


if __name__ == "__main__":
    main()
