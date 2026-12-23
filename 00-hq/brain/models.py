"""Free models for the company brain, one route per kind of job (23 Dec 2026, Akhil: "Use multi model company brain")."""
import re, sys, time
from datetime import timedelta

import llm_errors
from util import http, iso, now_utc, parse_ts


# ---------------------------------------------------------------- free models: hosted pool -> local model -> rules
class Models:
    """Free models, one route per kind of job (config llm.routes); a route lists model ids from llm.models best first.

    Every model keeps its own daily count and cool-down, shared by all routes (a free quota is per model, not per job).
    A model whose context is too small for the prompt is skipped, or its context is cut when the caller allows it (the
    question comes first and the least relevant sources last, so a cut keeps what matters). `avoid` names a model family
    that must not answer: the plan checker is never from the planner's family (judges favour their own family)."""

    def __init__(self, cfg, env, state, call=http):
        llm = cfg["llm"]
        self.models, self.routes = llm["models"], llm["routes"]
        self.env, self.state, self.call = env, state, call
        self.cap = cfg["limits"]["llm_calls_per_day"]
        self.sleep = time.sleep

    def _day(self):
        day = now_utc().strftime("%Y-%m-%d")
        if self.state.d["llm"].get("date") != day:
            self.state.d["llm"] = {"date": day, "calls": {}, "cool": {}}
        return self.state.d["llm"]

    def family(self, model_name):
        for m in self.models.values():
            if m["model"] == model_name:
                return m.get("family", "")
        return ""

    def chain(self, job):
        return [dict(self.models[i], id=i) for i in self.routes.get(job, self.routes["plan"]) if i in self.models]

    def ask(self, messages, max_tokens=1500, job="plan", avoid=None, trim=False):
        """(text, model) from the first free model on the job's route that answers, or (None, None)."""
        day = self._day()
        if sum(day["calls"].values()) >= self.cap:
            return None, None
        size = sum(len(m.get("content", "")) for m in messages)
        for m in self.chain(job):
            key = self.env.get(m["key"], "")
            if not key or (avoid and m.get("family") == avoid):
                continue
            name, url = m["model"], m["url"]
            if day["calls"].get(name, 0) >= m.get("day_cap", 10):
                continue
            cool = day["cool"].get(name)
            if cool and parse_ts(cool) > now_utc():
                continue
            msgs, room = messages, m.get("max_chars", 100000)
            if size > room:
                if not trim:
                    continue
                cut = size - room
                last = messages[-1]["content"]
                if cut >= len(last) - 200:
                    continue
                msgs = messages[:-1] + [{**messages[-1], "content": last[:len(last) - cut] + "\n[...]"}]
            if m.get("local"):
                url, key = url.replace("{KL_LOCAL_URL}", key.rstrip("/")), self.env.get("KL_LOCAL_KEY", "local")
            if "{CLOUDFLARE_ACCOUNT_ID}" in url:
                if not self.env.get("CLOUDFLARE_ACCOUNT_ID"):
                    continue
                url = url.replace("{CLOUDFLARE_ACCOUNT_ID}", self.env["CLOUDFLARE_ACCOUNT_ID"])
            pay = {"model": name, "messages": msgs, "temperature": 0.2, "max_tokens": max_tokens}
            if "generativelanguage" in url and name.startswith("gemini"):
                pay["reasoning_effort"] = "low"
            for attempt in (1, 2):  # a second try only for a failure worth retrying (llm_errors.py, DeepSeek Harness)
                day["calls"][name] = day["calls"].get(name, 0) + 1
                st, body = self.call("POST", url, {"Authorization": f"Bearer {key}"}, body=pay,
                                     timeout=240 if m.get("local") else 90, tries=1)
                more = attempt == 1 and day["calls"][name] < m.get("day_cap", 10) and sum(day["calls"].values()) < self.cap
                if st == 200:
                    choice = (body.get("choices") or [{}])[0]
                    text = re.sub(r"<think>[\s\S]*?</think>", "", (choice.get("message") or {}).get("content") or "").strip()
                    if text and choice.get("finish_reason") != "length" and "<think>" not in text:
                        return text, name
                    if more and llm_errors.empty_answer(choice, text):
                        self.sleep(llm_errors.wait(attempt, st))
                        continue
                    break
                err = str(body.get("error", ""))[:300] if isinstance(body, dict) else ""
                act = llm_errors.classify(st, err)
                if act == "retry" and more:
                    self.sleep(llm_errors.wait(attempt, st))
                    continue
                if act != "skip":
                    hours = 24 if act in ("day", "key") else 1
                    day["cool"][name] = iso(now_utc() + timedelta(hours=hours))
                print(f"model {name}: HTTP {st} ({act}), " + ("next model" if act == "skip" else f"cooling {hours} h")
                      + (" - the key or model id was refused" if act == "key" else ""), file=sys.stderr)
                break
        return None, None
