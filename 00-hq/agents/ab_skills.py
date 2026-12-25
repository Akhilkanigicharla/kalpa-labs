"""A622 proof: does loading the craft/vendored skills actually make a real agent's copy better?

Runs ONE real marketing task on the free-model route twice - once with the skills in the prompt, once
without - and saves both outputs plus the prompt sizes, so a human can judge whether the skills help.
Needs the model API keys in the environment, so it runs on a GitHub runner (the keys are repo secrets),
not in a plain session. Writes nothing public.

Usage: python3 00-hq/agents/ab_skills.py [out_dir]
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner  # noqa: E402
import craft  # noqa: E402

KIND = "mkt_copy"
ROLE = {"id": "mkt-copy", "dept": "marketing", "kind": KIND}
USER = (
    "Write a launch caption, three sentences at most, for Map Story: a free tool that turns a trip's "
    "photos into an animated map of the journey. Audience: travellers worldwide. Tone: warm, human, "
    "professional; no hype, no emoji spam."
)


def base_prompt(root):
    who = "You are a Kalpa Labs marketing copywriter."
    return f"{who}\n{runner.RULES}\n{runner.style_rules(root)}"


def run_once(sys_msg, env):
    out = runner.call(runner.ROUTES[KIND],
                      [{"role": "system", "content": sys_msg}, {"role": "user", "content": USER}],
                      env, runner.http_post)
    text, model = out if isinstance(out, tuple) else (out, "?")
    if isinstance(text, tuple):
        text = text[0]
    return text, model


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ab-skills"
    os.makedirs(out_dir, exist_ok=True)
    env = dict(os.environ)
    root = runner.ROOT
    base = base_prompt(root)
    craft_block = craft.craft_rules(KIND, ROLE, root)
    sys_on = base + "\n" + craft_block
    sys_off = base

    on_text, on_model = run_once(sys_on, env)
    off_text, off_model = run_once(sys_off, env)

    summary = {
        "task": USER,
        "with_skills": {"prompt_chars": len(sys_on), "model": on_model, "output": on_text},
        "without_skills": {"prompt_chars": len(sys_off), "model": off_model, "output": off_text},
        "craft_block_chars": len(craft_block),
    }
    with open(os.path.join(out_dir, "ab-skills.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    report = (
        f"# A/B: do the craft skills improve the copy?\n\nTask: {USER}\n\n"
        f"Craft block added {len(craft_block)} chars to the prompt.\n\n"
        f"## WITH skills (prompt {len(sys_on)} chars, model {on_model})\n{on_text}\n\n"
        f"## WITHOUT skills (prompt {len(sys_off)} chars, model {off_model})\n{off_text}\n"
    )
    with open(os.path.join(out_dir, "ab-skills.md"), "w", encoding="utf-8") as f:
        f.write(report)
    print(report)


if __name__ == "__main__":
    main()
