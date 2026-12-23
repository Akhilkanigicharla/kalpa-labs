#!/usr/bin/env python3
"""Optional second engine for the night-shift coder: DeepSeek Harness (`dsh`, github.com/deepseek-ai/deepseek-harness,
MIT, DeepSeek's own open-source agent harness; checked 23 Dec 2026, notes in 00-hq/research/deepseek-harness-2026-12-23.md).

Why: Claude Code talks to free OpenRouter models through OpenRouter's Anthropic-format endpoint, and OpenRouter only
guarantees that with Anthropic's own models (README). dsh speaks the plain OpenAI chat format that every free model on
OpenRouter (DeepSeek, Qwen, GLM, Kimi, Nemotron, Gemma) is built for, with its own file, edit, grep and bash tools and a
workspace-write sandbox (a write outside the clone was refused in our test).

Off by default. It runs only when /etc/kalpa/coder.env has CODER_ENGINE=dsh (install.sh then also installs dsh).
Same safety as Claude Code: runs as the unprivileged user "kalpacoder" in the throwaway clone, never sees the GitHub
token, no telemetry (DSH_TELEMETRY_DISABLED=1), and the run is stopped after CODER_MAX_TURNS model steps so it cannot
eat OpenRouter's 50 free calls a day. Standard library only; never prints the key.
"""
import json, os, re, subprocess, tempfile, threading

DSH = "/opt/kalpa-coder/npm/bin/dsh"
DSH_VERSION = "0.3.0-rc.4"      # pinned: dsh is a developer preview with breaking changes between releases
HOME = "/home/kalpacoder"
PATCH = "/var/lib/kalpa-coder/dsh.patch.yml"  # no secret in it: the key is read from the env at request time
RUNUSER = "/usr/sbin/runuser"
ROUTE = "kalpa-openrouter"
MODEL_ID = re.compile(r"^[A-Za-z0-9._/:-]{1,120}$")  # OpenRouter ids; nothing that could break the YAML


def patch_yaml(model, base_url="https://openrouter.ai/api/v1"):
    """dsh profile patch: one OpenAI-format route to OpenRouter with the chosen free model as the default, and the
    extra 'session title' model call switched off (it would spend one more free request per run)."""
    if not MODEL_ID.match(model or ""):
        raise ValueError("unexpected model id")
    return (f"- id: llm-pi-ai\n  config:\n    providers:\n      {ROUTE}:\n        displayName: Kalpa free models\n"
            f"        apiKeyEnv: OPENROUTER_API_KEY\n        api: openai-completions\n        baseURL: {base_url}\n"
            f"        models:\n          - id: '{model}'\n            contextWindow: 131072\n"
            f"- id: agent-default-model\n  config:\n    provider: {ROUTE}\n    model: '{model}'\n"
            f"- id: session-title-llm\n  disabled: true\n")


def dsh_env(env, home=HOME):
    return {"HOME": home, "PATH": "/opt/kalpa-coder/npm/bin:/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
            "OPENROUTER_API_KEY": env.get("OPENROUTER_API_KEY", ""), "DSH_HOME": f"{home}/.dsh",
            "DSH_TELEMETRY_DISABLED": "1", "DSH_TELEMETRY_MODE": "DISABLED", "DSH_PERMISSION_MODE": "workspace-write",
            "NO_COLOR": "1"}


def parse_events(lines, max_steps):
    """Read dsh --json run events. Returns (result dict like run_claude's, stop) where stop is True once the run
    passed max_steps model steps."""
    out = {"is_error": True, "result": "", "num_turns": 0}
    steps, stop = 0, False
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        kind = ev.get("type")
        if kind == "status" and ev.get("phase") == "step_end":
            steps += 1
            stop = steps >= max_steps
        elif kind == "text":
            out["result"] = (out["result"] + str(ev.get("text", "")))[-4000:]
        elif kind == "final":
            out["result"] = str(ev.get("text", ""))[-4000:]
            out["is_error"] = (ev.get("reason") or {}).get("kind") != "completed"
    out["num_turns"] = steps
    if stop and out["is_error"]:
        out["result"] = f"stopped after {steps} model steps (CODER_MAX_TURNS). " + out["result"][-300:]
    return out, stop


def command(env, model, prompt, patch=PATCH, dsh=DSH, user="kalpacoder", runuser=RUNUSER, home=HOME):
    cmd = ["env", "-i"] + [f"{k}={v}" for k, v in dsh_env(env, home).items()] + [
        dsh, "--profile", "headless", "--patch", patch, "--approval-policy", "never", "--json", prompt]
    return [runuser, "-u", user, "--"] + cmd if user else cmd


def run_dsh(env, model, prompt, cwd, turns, timeout, **kw):
    """Same contract as kalpa_coder.run_claude: returns {is_error, result, num_turns, exit}."""
    patch = kw.pop("patch", PATCH)
    with open(patch, "w", encoding="utf-8") as f:
        f.write(patch_yaml(model, kw.pop("base_url", "https://openrouter.ai/api/v1")))
    os.chmod(patch, 0o644)
    errf = tempfile.TemporaryFile(mode="w+")  # a file, not a pipe: a full stderr pipe would hang the run
    p = subprocess.Popen(command(env, model, prompt, patch=patch, **kw), cwd=cwd, text=True,
                         stdout=subprocess.PIPE, stderr=errf)
    timer = threading.Timer(timeout, p.kill)
    timer.start()
    seen, out = [], {"is_error": True, "result": "", "num_turns": 0}
    try:
        for line in p.stdout:
            seen.append(line)
            out, stop = parse_events(seen, max(1, int(turns)))
            if stop and out["is_error"]:
                p.kill()
                break
        p.wait()
        errf.seek(0)
        err = errf.read()[-300:]
    finally:
        timer.cancel()
        errf.close()
    if not out["result"] and out["is_error"]:
        out["result"] = err or "dsh gave no answer"
    out["exit"] = p.returncode
    return out
