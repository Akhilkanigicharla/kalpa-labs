#!/usr/bin/env python3
"""The free stand-in reviewer (A620): open-weight models read a review pack when Antigravity is not signed in or its week is used
up. Runs on GitHub's free machines (.github/workflows/crew-review.yml). Because this repo and its logs are public, the answers
are printed only encrypted, for the one session that asked (its public key is in the request). Standard library + openssl.
Run: python3 00-hq/crew/standin.py REQUEST.json CERT.pem"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agents")]
import review  # noqa: E402
import runner  # noqa: E402

# Best open reviewers first, from the boards read on 24 Dec 2026 (PLAN.md): Kodus code review, 250 planted bugs: GLM-5.3 86,
# Qwen3.8-27B 46. The number is how many characters of code one call may carry (Groq's free plan takes 8,000 tokens a minute).
CHAIN = [
    (runner.OR, runner.OR_URL, "z-ai/glm-5.3:free", 0),
    (runner.GM, runner.GM_URL, "gemma-4-31b-it", 30000),
    (runner.GQ, runner.GQ_URL, "qwen/qwen3.8-27b", 9000),
    (runner.CF, runner.CF_URL, "@cf/zai-org/glm-4.7-flash", 30000),
    (runner.GM, runner.GM_URL, "gemma-4-26b-a4b-it", 30000),
    (runner.GQ, runner.GQ_URL, "openai/gpt-oss-120b", 9000),
]
WANTED = 1  # the second reader is Qwen4 on GitHub's own machine: together they miss less than one
PATIENCE = 900  # seconds: with one answer in hand after 15 minutes, nobody waits for a second (24 Dec: 24 minutes for nothing)


# No daily or weekly limit, so it reads every pack. 24 Dec 2026, the old sales desk, two runs of 33 and 37 minutes: 7 real problems, 2 of them
# new. On the same machine gpt-oss-20b, Gemma 4 26B and Gemma 4 E4B gave no answer.
LOCAL = ("KL_LOCAL_URL", "{KL_LOCAL_URL}/v1/chat/completions", "Qwen4-35B-A3B 2-bit (on this machine)", 60000)
ROOM = {runner.OR_URL: {"max_tokens": 60000, "reasoning": {"effort": "medium"}}, runner.GM_URL: {"max_tokens": 32000},
        runner.GQ_URL: {"max_tokens": 3000, "reasoning_effort": "low"},  # Groq counts the room asked for against 8,000 tokens a minute
        runner.CF_URL: {"max_tokens": 12000}, LOCAL[1]: {"max_tokens": 14000, "temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.01}}


def send(entry, messages, env):
    """One request. -> the model's text; raises on any refusal."""
    key, url, model = entry[:3]
    where = re.sub(r"{(\w+)}", lambda m: env[m.group(1)], url)
    token = "local" if key == "KL_LOCAL_URL" else env[key]
    body = json.dumps({"model": model, "messages": messages, "temperature": 0.2, **ROOM[url]}).encode()
    req = urllib.request.Request(where, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "kalpa-review"})
    with urllib.request.urlopen(req, timeout={"KL_LOCAL_URL": 5400, "OPENROUTER_API_KEY": 1200}.get(key, 420)) as r:
        choice = (json.load(r).get("choices") or [{}])[0]
    if choice.get("finish_reason") == "length":
        raise ValueError("ran out of room")
    return choice.get("message", {}).get("content") or ""


def call(entry, messages, env, ask_once=send, wait=time.sleep):
    """Free models are often busy: wait and try again, up to 5 times. A used-up day is not worth waiting for. -> text or None"""
    if not env.get(entry[0]):
        return None
    failed = 0
    for n in range(5):
        try:
            return ask_once(entry, messages, env)
        except urllib.error.HTTPError as e:
            why = (e.read() or b"").decode("utf-8", "replace")
            spent = e.code in (401, 402, 403, 404, 413) or re.search(r"per[- _]?day|daily|neurons", why, re.I)
            print(f"  {entry[2]}: HTTP {e.code}{', used up for today' if spent else ', busy'}", file=sys.stderr)
            if spent:
                return None
            wait(max(30 * 2 ** n, min(120, float((e.headers or {}).get("retry-after") or 45))))  # 25 Dec: five tries in 25 seconds met the same crowd
        except (OSError, ValueError) as e:  # a timeout already cost 7 minutes: one more try, then the next model
            print(f"  {entry[2]}: {'ran out of room' if 'out of room' in str(e) else type(e).__name__}", file=sys.stderr)
            failed += 1
            if failed > 1:
                return None
            wait(20)
    return None


def ask(entry, orders, parts, call):
    """One model reads every part. -> a merged answer, or None when it failed on any part (half a review is no review)."""
    merged = {"asks": [], "findings": [], "verdict": "accept"}
    for n, part in enumerate(parts):
        if n:
            time.sleep(float(os.environ.get("KL_PART_WAIT", 0)))  # free per-minute limits
        got = review.parse(call(entry, [{"role": "system", "content": orders}, {"role": "user", "content": part}], os.environ))
        if not got:
            return None
        merged["asks"] += got.get("asks") or []
        merged["findings"] += got["findings"]
        merged["verdict"] = "fix first" if got.get("verdict") != "accept" else merged["verdict"]
    return merged


def run(job, orders, call=call, chain=None, wanted=WANTED, files=None):
    answers, tried, began = [], [], time.monotonic()
    for entry in sorted(chain or CHAIN, key=lambda e: e[2] != job.get("first")):  # "first" in the job: start with this model
        if len(answers) >= wanted or answers and time.monotonic() - began > PATIENCE:
            break
        parts = review.pack(job, entry[3], files)
        got = ask(entry, orders, parts, call)
        tried.append({"model": entry[2], "parts": len(parts), "answered": bool(got)})
        if got:
            answers.append({"model": entry[2], **got})
    return {"answers": answers, "tried": tried}


def encrypt(text, cert):
    r = subprocess.run(["openssl", "cms", "-encrypt", "-aes256", "-binary", "-outform", "PEM", cert], input=text.encode(), capture_output=True, check=True)
    return r.stdout.decode()


def main(path, cert):
    with open(path, encoding="utf-8") as f:
        job = json.load(f)
    with open(os.path.join(review.HERE, "REVIEWER.md"), encoding="utf-8") as f:
        orders = f.read()
    bad = review.sensitive(review.pack(job)[0], job.get("made_up", []))
    if bad:
        print("Not sent: the pack holds " + " and ".join(bad))
        return 1
    out = run(job, orders, chain=[LOCAL] if os.environ.get("KL_LOCAL_URL") else None)
    print("Tried:", json.dumps(out["tried"]))  # model names and yes/no only, never a finding
    print("ANSWER-BEGIN\n" + encrypt(json.dumps(out), cert) + "ANSWER-END")
    return 0 if out["answers"] else 3


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
