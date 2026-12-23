"""A529 model scout: finds models our routes don't use, smoke-tests a few, never edits the routes. No network."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_scout as S

def fetch(url, key_env, env):
    if "openrouter" in url:
        return {"data": [{"id": "nvidia/nemotron-3-ultra-550b-a55b:free"}, {"id": "new-lab/new-model:free"}, {"id": "paid/model"}]}
    if "groq" in url:
        return {"data": [{"id": "openai/gpt-oss-120b"}, {"id": "whisper-large-v3"}, {"id": "new/groq-model"}]}
    return None

def post(url, hdr, pay):
    return {"choices": [{"message": {"content": "ok"}}]}

rows = S.scout({"OPENROUTER_API_KEY": "o", "GROQ_API_KEY": "g"}, fetch, post, smoke_max=1)
got = {(p, m): s for p, m, s in rows}
assert got[("OpenRouter :free", "new-lab/new-model:free")] == "new, answers", rows
assert ("OpenRouter :free", "paid/model") not in got            # only :free models
assert ("OpenRouter :free", "nvidia/nemotron-3-ultra-550b-a55b:free") not in got  # already in a route
assert got[("Groq", "new/groq-model")] == "new, not tested"     # smoke cap 1 reached
assert ("Groq", "whisper-large-v3") not in got                  # not a chat model
assert got[("Gemini API", "-")] == "no key set (skipped)"
before = {k: list(v) for k, v in S.R.ROUTES.items()}
S.scout({}, fetch, post)
assert before == {k: list(v) for k, v in S.R.ROUTES.items()}    # never edits the routes
print("model scout: all tests passed")
