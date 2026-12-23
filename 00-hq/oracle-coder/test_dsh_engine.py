#!/usr/bin/env python3
"""Checks for dsh_engine.py (DeepSeek Harness engine for the night-shift coder). Run:
python3 00-hq/oracle-coder/test_dsh_engine.py
Live part (optional, no internet or key needed): KC_DSH_BIN=/path/to/node_modules/.bin/dsh python3 ... runs the real
dsh against a fake model server on 127.0.0.1 and checks a tool round trip, the sandbox and the step cap."""
import json, os, shutil, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsh_engine as d
import kalpa_coder as k

fails = 0
def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name); fails += 0 if cond else 1

y = d.patch_yaml("deepseek/deepseek-v4-flash:free")
check("patch routes to OpenRouter's OpenAI-format API", "baseURL: https://openrouter.ai/api/v1" in y and "api: openai-completions" in y)
check("patch makes the free model the default", "model: 'deepseek/deepseek-v4-flash:free'" in y and f"provider: {d.ROUTE}" in y)
check("patch turns off the extra title call", "- id: session-title-llm\n  disabled: true" in y)
check("patch holds no key, only the env name", "apiKeyEnv: OPENROUTER_API_KEY" in y and "sk-" not in y)
for bad in ["a'\nb", "x#y", "", "m\" : z", "a" * 200]:
    try:
        d.patch_yaml(bad); check(f"refuses model id {bad[:12]!r}", False)
    except ValueError:
        check(f"refuses model id {bad[:12]!r}", True)
check("accepts openrouter/free", d.patch_yaml("openrouter/free").count("openrouter/free") == 2)
e = d.dsh_env({"OPENROUTER_API_KEY": "sk-test", "GH_TOKEN": "nope"})
check("env passes the OpenRouter key", e["OPENROUTER_API_KEY"] == "sk-test")
check("env has no GitHub token", not any("GH" in x or "GITHUB" in x for x in e))
check("telemetry off", e["DSH_TELEMETRY_DISABLED"] == "1" and e["DSH_TELEMETRY_MODE"] == "DISABLED")
check("sandbox stays workspace-write", e["DSH_PERMISSION_MODE"] == "workspace-write")
c = d.command({"OPENROUTER_API_KEY": "sk-test"}, "m:free", "do it")
check("runs as kalpacoder via absolute runuser", c[:4] == [d.RUNUSER, "-u", "kalpacoder", "--"] and d.RUNUSER.startswith("/"))
check("clean env, headless, no approvals, json events", c[4:6] == ["env", "-i"] and c[-7:] == [
    "headless", "--patch", d.PATCH, "--approval-policy", "never", "--json", "do it"])

ev = [json.dumps(x) + "\n" for x in (
    {"type": "session", "sessionId": "s"}, {"type": "status", "phase": "step_end", "turn": 1, "step": 1},
    {"type": "tool_call", "tool": "bash"}, {"type": "status", "phase": "step_end", "turn": 1, "step": 2},
    {"type": "text", "text": "Done."}, {"type": "final", "reason": {"kind": "completed"}, "text": "Done."})]
out, stop = d.parse_events(ev, 20)
check("parses a completed run", out == {"is_error": False, "result": "Done.", "num_turns": 2} and not stop)
out, stop = d.parse_events(ev[:4], 2)
check("asks to stop at the step cap", stop and out["is_error"] and "stopped after 2" in out["result"])
out, _ = d.parse_events(["not json\n", json.dumps({"type": "final", "reason": {"kind": "error"}, "text": "x"})], 5)
check("an unfinished run is an error", out["is_error"])
check("coder picks dsh only when asked", 'env.get("CODER_ENGINE") == "dsh"' in open(k.__file__, encoding="utf-8").read())


class Fake(BaseHTTPRequestHandler):  # an OpenAI-format model: asks for one bash call, then answers
    cmd, always = "echo kalpa > made-by-dsh.txt", False
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        tools = [t["function"]["name"] for t in body.get("tools") or []]
        done = any(m.get("role") == "tool" for m in body.get("messages", []))
        delta = ({"role": "assistant", "tool_calls": [{"index": 0, "id": "c1", "type": "function", "function": {
            "name": "bash", "arguments": json.dumps({"command": Fake.cmd})}}]} if "bash" in tools and (Fake.always or not done)
            else {"role": "assistant", "content": "SMOKE OK"})
        self.send_response(200); self.send_header("content-type", "text/event-stream"); self.end_headers()
        for ch in (delta, {}):
            fin = None if ch else ("tool_calls" if "tool_calls" in delta else "stop")
            msg = {"id": "x", "object": "chat.completion.chunk", "created": 1, "model": "m",
                   "choices": [{"index": 0, "delta": ch, "finish_reason": fin}]}
            self.wfile.write(b"data: " + json.dumps(msg).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")
    def log_message(self, *a): pass


BIN = os.environ.get("KC_DSH_BIN")
if BIN:
    srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
    tmp = tempfile.mkdtemp(); work = os.path.join(tmp, "repo"); os.makedirs(work)
    kw = dict(dsh=BIN, user=None, home=tmp, patch=os.path.join(tmp, "p.yml"), base_url=f"http://127.0.0.1:{srv.server_port}/v1")
    run = lambda turns=6: d.run_dsh({"OPENROUTER_API_KEY": "sk-test"}, "test/free-model:free", "make a file", work, turns, 120, **kw)
    out = run()
    check(f"live: tool round trip ({out['num_turns']} steps, exit {out['exit']})", not out["is_error"] and
          out["result"] == "SMOKE OK" and open(os.path.join(work, "made-by-dsh.txt")).read() == "kalpa\n")
    side = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(__file__)))  # not under /tmp: dsh allows temp dirs
    outside = os.path.join(side, "outside.txt")
    Fake.cmd = f"echo escaped > {outside}"; run()
    check("live: sandbox refuses a write outside the clone", not os.path.exists(outside))
    shutil.rmtree(side, ignore_errors=True)
    Fake.cmd, Fake.always = "echo again", True
    out = run(turns=3)
    check(f"live: step cap stops a looping model ({out['num_turns']} steps)", out["is_error"] and out["num_turns"] <= 4)
    srv.shutdown()
else:
    print("skip live checks (set KC_DSH_BIN to a dsh binary)")
sys.exit(1 if fails else 0)
