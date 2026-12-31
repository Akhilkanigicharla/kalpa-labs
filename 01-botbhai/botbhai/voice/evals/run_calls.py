"""Runs the 20 test calls against the phone agent's real instructions and tools, and marks every one.

What is real here: the agent's system prompt and tools (prompt.py), the language model that will take
calls (core/models.json, on Groq), and the reply text. What is a stand-in: the caller types instead of
speaking (no phone line, no speech-to-text, no voice), and the booking system answers from a fake.
So "reply time" in this report is the model's thinking time only, not what a caller hears on a line.

Run:  GROQ_API_KEY=... python voice/evals/run_calls.py --out out      (standard library only)
      python voice/evals/run_calls.py --out out --only 01-en-book 07-te-price
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import bookguard as B  # noqa: E402
import langfollow as L  # noqa: E402
import prompt as P  # noqa: E402
import score as S  # noqa: E402

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODELS_FILE = HERE.parent.parent / "core" / "models.json"
MAX_TOOL_ROUNDS = 3


def models() -> list[str]:
    if os.getenv("VOICE_EVAL_MODELS"):
        return [m.strip() for m in os.environ["VOICE_EVAL_MODELS"].split(",") if m.strip()]
    return [json.loads(MODELS_FILE.read_text())["groq_chat"], "openai/gpt-oss-20b"]


def groq_chat(messages: list, tools: list, model: str, key: str, timeout: float = 40.0) -> dict:
    """One model call. Returns the assistant message. Raises RuntimeError('429 ...') when rate limited."""
    body = {"model": model, "messages": messages, "tools": tools, "temperature": 0.2, "max_completion_tokens": 900}
    if "gpt-oss" in model:
        body["reasoning_effort"] = "low"
    req = urllib.request.Request(GROQ_URL, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "voice-test-calls/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())["choices"][0]["message"]
    except urllib.error.HTTPError as e:
        wait = e.headers.get("retry-after", "") if e.headers else ""
        raise RuntimeError(f"{e.code} retry-after={wait} {e.read()[:200].decode('utf-8', 'replace')}") from None


class Caller:
    """Picks a model, waits out rate limits, and never lets one bad answer stop the run."""

    def __init__(self, chat=groq_chat, key: str = "", gap: float = 0.0, sleep=time.sleep):
        self.chat, self.key, self.gap, self.sleep = chat, key, gap, sleep
        self.models, self.used, self.requests = models(), {}, 0
        self.spent = ""
        self.limits, self.waited = [], 0.0  # every "slow down" the service sent, and the seconds we waited for them

    def ask(self, messages: list, tools: list) -> tuple[dict, float]:
        """(assistant message, seconds the model took). The polite gap between requests is not counted."""
        last = "no model answered"
        if self.spent:
            raise RuntimeError(self.spent)
        for model in list(self.models):
            for attempt in range(3):
                self.sleep(self.gap)
                self.requests += 1
                started = time.monotonic()
                try:
                    msg = self.chat(messages, tools, model, self.key)
                    self.used[model] = self.used.get(model, 0) + 1
                    return msg, time.monotonic() - started
                except RuntimeError as e:
                    last = str(e)[:200]
                    if not last.startswith("429"):
                        break  # a real error: try the next model
                    wait = last.split("retry-after=")[1].split(" ")[0] if "retry-after=" in last else ""
                    secs = float(wait) if wait.replace(".", "", 1).isdigit() else 20.0
                    self.limits.append({"model": model, "wait_s": secs, "said": last[:160]})
                    if secs > 90:  # out for the day or the hour: stop asking it in this run
                        self.models.remove(model)
                        print(f"note: {model} is over its free limit (asked to wait {secs:.0f} s); the rest of the run uses {self.models}", flush=True)
                        if not self.models:
                            self.spent = "the free allowance of every model is used up for now, so this call was not run"
                            raise RuntimeError(self.spent) from None
                        break
                    self.waited += min(45.0, secs)
                    self.sleep(min(45.0, secs))
                except Exception as e:  # timeout, broken JSON, network
                    last = f"{type(e).__name__}: {e}"[:200]
                    break
        raise RuntimeError(last)


def fake_backend(call: dict, state: dict, name: str, args: dict) -> dict:
    """Stands in for the booking system. The first booking fails when the call says the slot is taken."""
    if name == "book":
        state["books"] = state.get("books", 0) + 1
        if call.get("slot_taken_first") and state["books"] == 1:
            return {"status": "slot_taken", "say": "That time was just taken. Offer the caller another time."}
        return {"status": "booked", "confirmation": ", ".join(f"{k}: {v}" for k, v in args.items())}
    if name == "request_callback":
        return {"status": "team will call back"}
    return {"status": "unknown tool"}


def run_call(call: dict, caller: Caller, now: datetime) -> dict:
    cfg = P.load_setup(call["setup"])
    tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
              "parameters": {"type": "object", "properties": t["properties"], "required": t["required"]}}} for t in P.tools(cfg)]
    messages = [{"role": "system", "content": P.system_prompt(cfg, now)}, {"role": "assistant", "content": P.opening(cfg, now)}]
    record = {"id": call["id"], "opening": messages[1]["content"], "replies": [], "tools": [], "ms": [], "stopped": []}
    state: dict = {}
    guard, follower = B.BookGuard(now, {f["field"]: f["choices"] for f in P.booking_fields(cfg) if f["choices"]}), L.LanguageFollower(str(cfg.get("voice_language") or cfg.get("language") or "en")[:2])
    try:
        for said in call["turns"]:
            switched = follower.update(said)  # the phone agent does the same on every caller turn (callhooks.LangFollow)
            if switched:
                messages.append({"role": "system", "content": L.HINT[switched]})
            messages.append({"role": "user", "content": said})
            spent, reply = 0.0, ""
            for _ in range(MAX_TOOL_ROUNDS + 1):
                msg, seconds = caller.ask(messages, tools)
                spent += seconds
                calls = msg.get("tool_calls") or []
                messages.append({"role": "assistant", "content": msg.get("content") or "", **({"tool_calls": calls} if calls else {})})
                if not calls:
                    reply = (msg.get("content") or "").strip()
                    break
                for tc in calls:
                    try:
                        args = json.loads(tc["function"].get("arguments") or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    name = tc["function"]["name"]
                    stop = guard.check(args, said) if name == "book" else None
                    if stop:  # held back in code: it never reached the booking system
                        record["stopped"].append({"why": stop.get("why") or "same booking sent again", "args": args})
                        result = stop
                    else:
                        record["tools"].append({"name": name, "args": args})
                        result = fake_backend(call, state, name, args)
                        if name == "book":
                            guard.record(args, result)
                    messages.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": json.dumps(result)})
            record["replies"].append(reply)
            record["ms"].append(int(spent * 1000))
    except RuntimeError as e:
        record["error"] = str(e)
    return record


def report(calls: list, records: list, caller: Caller, when: str) -> str:
    rows, passed, all_ms = [], 0, []
    for call, rec in zip(calls, records):
        mistakes = rec["mistakes"]
        passed += not mistakes
        all_ms += rec["ms"]
        med = S.median(rec["ms"])
        rows.append(f"| {call['id']} | {call['lang']} | {call['wants']} | {'Pass' if not mistakes else 'Fail'} | "
                    f"{'' if med is None else f'{med / 1000:.1f} s'} | {'; '.join(mistakes) or 'none'} |")
    med, worst = S.median(all_ms), max(all_ms, default=None)
    out = [f"# Voice agent: the {len(calls)} test calls", "",
           f"Run on {when}. **{passed} of {len(calls)} passed.**", "",
           "What is real: the agent's instructions and tools, and the language model that will take calls "
           f"({', '.join(f'{m} ×{n}' for m, n in caller.used.items()) or 'none answered'}). "
           "What is a stand-in: the caller types instead of speaking, and bookings go to a fake. "
           "So the time below is the model's thinking time only. A real call adds speech-to-text, the voice and the phone line.", "",
           f"Model thinking time per reply: median {'' if med is None else f'{med / 1000:.1f} s'}, "
           f"slowest {'' if worst is None else f'{worst / 1000:.1f} s'}, over {len(all_ms)} replies.", "",
           f"Free limit: the model service said slow down {len(caller.limits)} times and the run waited {caller.waited / 60:.1f} minutes for it"
           + (f" (last message: {caller.limits[-1]['said']})." if caller.limits else "."), "",
           f"Booking guard: {sum(len(r.get('stopped', [])) for r in records)} bookings were held back in code before they reached the booking system "
           "(no name yet, no yes from the caller, or the same booking sent again).", "",
           "| Call | Language | What the caller wanted | Result | Median time | Mistakes |", "|---|---|---|---|---|---|", *rows, "",
           "## Every call, word for word", ""]
    for call, rec in zip(calls, records):
        out += [f"### {call['id']}: {call['wants']}", "", f"- Agent: {rec.get('opening', '')}"]
        for i, said in enumerate(call["turns"]):
            out.append(f"- Caller: {said}")
            if i < len(rec["replies"]):
                out.append(f"- Agent ({rec['ms'][i] / 1000:.1f} s): {rec['replies'][i]}")
        for t in rec["tools"]:
            out.append(f"- Did: {t['name']} {json.dumps(t['args'], ensure_ascii=False)}")
        for t in rec.get("stopped", []):
            out.append(f"- Tried to book and was stopped by the guard ({t['why']}): {json.dumps(t['args'], ensure_ascii=False)}")
        out += [f"- Mistakes: {'; '.join(rec['mistakes']) or 'none'}", ""]
    return "\n".join(out)


def main(argv=None, caller: Caller | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run and mark the voice agent's test calls.")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--minutes", type=float, default=0, help="stop starting new calls after this many minutes (0 = no limit)")
    a = ap.parse_args(argv)
    data = json.loads((HERE / "calls.json").read_text(encoding="utf-8"))
    calls = [c for c in data["calls"] if not a.only or c["id"] in a.only]
    now = datetime.fromisoformat(data["now"])
    caller = caller or Caller(key=os.getenv("GROQ_API_KEY", ""), gap=float(os.getenv("VOICE_EVAL_GAP", "6.5")))
    if not caller.key and caller.chat is groq_chat:
        sys.exit("error: GROQ_API_KEY is not set")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    records, started, budget = [], time.monotonic(), a.minutes * 60
    for call in calls:
        if budget and time.monotonic() - started > budget:
            rec = {"id": call["id"], "opening": "", "replies": [], "tools": [], "ms": [], "mistakes": [f"not run: the run's {a.minutes:.0f} minute limit was reached"]}
        else:
            rec = run_call(call, caller, now)
            rec["mistakes"] = S.score(call, rec)
        records.append(rec)
        print(f"{'PASS' if not rec['mistakes'] else 'FAIL'} {call['id']}: {'; '.join(rec['mistakes']) or 'ok'}", flush=True)
        for i, said in enumerate(call["turns"][:len(rec["replies"])]):  # word for word in the log too (invented test text only)
            print(f"    caller: {said}\n    agent : {rec['replies'][i]}", flush=True)
        for t in rec["tools"]:
            print(f"    did   : {t['name']} {json.dumps(t['args'], ensure_ascii=False)}", flush=True)
        for t in rec.get("stopped", []):
            print(f"    held  : {t['why']} {json.dumps(t['args'], ensure_ascii=False)}", flush=True)
        # saved after every call, so a run that is stopped early still leaves what it found
        when = datetime.now(P.IST).strftime("%d %b %Y, %I:%M %p IST")
        (out / "results.json").write_text(json.dumps({"when": when, "models": caller.used, "requests": caller.requests, "limits": caller.limits,
                                                      "waited_s": round(caller.waited), "records": records}, ensure_ascii=False, indent=1), encoding="utf-8")
        (out / "report.md").write_text(report(calls[:len(records)], records, caller, when), encoding="utf-8")
    print(f"{sum(not r['mistakes'] for r in records)} of {len(records)} passed; {caller.requests} model requests; "
          f"slowed down {len(caller.limits)} times, waited {caller.waited:.0f} s; report in {out}/report.md")
    return 0  # a failed test call is a finding to show, not a broken run


if __name__ == "__main__":
    sys.exit(main())
