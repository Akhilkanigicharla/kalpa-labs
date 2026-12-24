"""One open model reads the round 1 pack. The answer is printed encrypted; speed is printed plain. Review branch only, never merged."""
import json, os, sys, time, urllib.request
sys.path.insert(0, "00-hq/crew")
import review, standin

url, key, model, limit, effort = (os.environ[k] for k in ("B_URL", "B_KEY", "B_MODEL", "B_LIMIT", "B_EFFORT"))
job = json.load(open("00-hq/crew/request/request.json", encoding="utf-8"))
orders = open("00-hq/crew/REVIEWER.md", encoding="utf-8").read()
assert not review.sensitive(review.pack(job)[0], job.get("made_up", []))
out = {"label": os.environ["B_LABEL"], "answers": []}
for n, part in enumerate(review.pack(job, int(limit))):
    body = {"model": model, "messages": [{"role": "system", "content": orders}, {"role": "user", "content": part}], "max_tokens": int(os.environ["B_ROOM"])}
    body.update(json.loads(effort))
    t = time.time()
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "kalpa-review"})
        with urllib.request.urlopen(req, timeout=5400) as r:
            d = json.load(r)
        c = d["choices"][0]
        text = c["message"].get("content") or ""
        got = review.parse(text)
        out["answers"].append({"text": text, "got": got, "thinking_tail": (c["message"].get("reasoning_content") or "")[-3000:]})
        tm = d.get("timings") or {}
        print(json.dumps({"part": n, "minutes": round((time.time() - t) / 60, 1), "finish": c.get("finish_reason"), "usage": d.get("usage"), "findings": len(got["findings"]) if got else None,
                          "read_tok_s": tm.get("prompt_per_second"), "write_tok_s": tm.get("predicted_per_second")}), flush=True)
    except Exception as e:  # a refusal is a result too
        why = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
        print(json.dumps({"part": n, "minutes": round((time.time() - t) / 60, 1), "error": type(e).__name__, "code": getattr(e, "code", None), "why": why}), flush=True)
print("ANSWER-BEGIN\n" + standin.encrypt(json.dumps(out), "00-hq/crew/request/cert.pem") + "ANSWER-END")
