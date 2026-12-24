#!/usr/bin/env python3
"""Lists OpenRouter's free models that can call tools, then picks the first one that really does (2 small calls each at most).
Prints model= and upstream= for GITHUB_OUTPUT; model=local when none answers. The key is only ever in the header."""
import json, os, sys, urllib.error, urllib.request

BASE, KEY = "https://openrouter.ai/api/v1", os.environ.get("OPENROUTER_API_KEY", "")
WANT = ["qwen3-coder", "qwen/qwen3", "deepseek", "z-ai/glm", "moonshotai", "minimax", "nemotron-3", "gpt-oss-120b", "gemma-4-31b", "gpt-oss-20b"]
TOOL = [{"type": "function", "function": {"name": "write_file", "description": "write a file", "parameters": {
    "type": "object", "properties": {"path": {"type": "string"}, "text": {"type": "string"}}, "required": ["path", "text"]}}}]


def call(path, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "User-Agent": "kalpa-trial"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def main():
    free = [m for m in call("/models")["data"] if m["id"].endswith(":free")]
    for m in sorted(free, key=lambda m: m["id"]):
        print(f"  {m['id']} context {m['context_length']} tools {'tools' in (m.get('supported_parameters') or [])}", file=sys.stderr)
    ids = [m["id"] for m in free if "tools" in (m.get("supported_parameters") or []) and m["context_length"] >= 60000]
    order = [i for w in WANT for i in ids if w in i]
    for i in dict.fromkeys(order):
        try:
            r = call("/chat/completions", {"model": i, "max_tokens": 600, "tools": TOOL, "messages": [
                {"role": "user", "content": "Use the tool to write the text ok into a.txt"}]})
            calls = (r.get("choices") or [{}])[0].get("message", {}).get("tool_calls")
            print(f"  probe {i}: {'tool call' if calls else 'no tool call'} {json.dumps(r.get('error') or '')[:200]}", file=sys.stderr)
            if calls:
                print(f"model={i}")
                return
        except urllib.error.HTTPError as e:
            text = e.read(400).decode("utf-8", "replace")
            print(f"  probe {i}: HTTP {e.code} {text[:250]}", file=sys.stderr)
            if e.code == 402 or "per-day" in text:
                break
        except OSError as e:
            print(f"  probe {i}: {type(e).__name__}", file=sys.stderr)
    print("model=local")


main()
