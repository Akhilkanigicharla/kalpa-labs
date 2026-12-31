"""Free models for the company brain, one route per kind of job (23 Dec 2026, Akhil: "Use multi model company brain")."""
import json, re, sys, time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import timedelta

import llm_errors
import shared_quota
from util import IST, http, iso, now_utc, parse_ts

try:
    from zoneinfo import ZoneInfo
    PACIFIC = ZoneInfo("America/Los_Angeles")
except Exception:  # noqa: BLE001  (no tz database: Pacific standard time)
    from datetime import timezone
    PACIFIC = timezone(timedelta(hours=-8))


def provider_day(m, now=None):
    """The day a model's free daily limit belongs to, on its provider's own clock (25 Dec 2026, Akhil: "Fix the time in
    all the brains"): Gemini resets at midnight Pacific; Cloudflare, OpenRouter and the rest at 00:00 UTC."""
    now = now or now_utc()
    return (now.astimezone(PACIFIC) if m.get("resets") == "pacific" else now).strftime("%Y-%m-%d")


def next_reset(m, now=None):
    """Minutes until the model's provider starts a new free day (a "used up for today" answer waits for that, not 24 h)."""
    now = now or now_utc()
    local = now.astimezone(PACIFIC) if m.get("resets") == "pacific" else now
    nxt = (local + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1, int((nxt - local).total_seconds() // 60) + 1)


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
        # the "local" slot spends Cloudflare's free day only as the Workers AI backup; a model on this machine spends nothing shared
        here = re.compile(r"^https?://(127\.0\.0\.1|localhost)(:\d+)?(/|$)")
        self.models = {k: {x: y for x, y in m.items() if x != "bills"} if m.get("local") and here.match(env.get(m["key"], "")) else m
                       for k, m in self.models.items()}
        self.env, self.state, self.call = env, state, call
        self.cap = cfg["limits"]["llm_calls_per_day"]
        self.sleep = time.sleep
        # what the agent teams spent today on the same free keys (off in tests, which pass their own call)
        self.shared = shared_quota.Shared(env) if call is http and llm.get("shared_count", True) else None

    def _day(self):
        """Call counts. Each model's count resets on its provider's day (provider_day); the brain's own total cap and
        "today" are Akhil's day in IST."""
        d, today = self.state.d.setdefault("llm", {}), now_utc().astimezone(IST).strftime("%Y-%m-%d")
        for k, v in (("calls", {}), ("cool", {}), ("day_of", {}), ("tok", {}), ("neur", {})):
            d.setdefault(k, v)
        if d.get("date") != today:
            d["date"], d["total"] = today, 0
        for m in self.models.values():
            name, pday = m["model"], provider_day(m)
            if d["day_of"].get(name) != pday:
                d["day_of"][name], d["calls"][name], d["tok"][name], d["neur"][name] = pday, 0, [0, 0], 0
        d.setdefault("total", sum(d["calls"].values()))
        return d

    def own(self):
        """The brain's own day in the shape shared_quota.Shared.room reads."""
        d = self._day()
        by = lambda prov: [m["model"] for m in self.models.values() if shared_quota.bills(m) == prov]  # noqa: E731
        return {"calls": d["calls"], "tok": d["tok"], "cf_neurons": sum(d["neur"].get(n, 0) for n in by(shared_quota.CF)),
                "or_calls": sum(d["calls"].get(n, 0) for n in by(shared_quota.OR))}

    def room(self, m, quick):
        return not self.shared or self.shared.room(m, self.own(), quick)

    @staticmethod
    def cool_minutes(status, body):
        """How long to leave a model alone after an error. A per-minute limit is short (Gemini says "quota" for both kinds,
        so only a per-day limit named as one cools for the day); a bad or unpaid key cools for the day; overload is brief."""
        err = json.dumps(body)[:1500].lower() if isinstance(body, (dict, list)) else str(body)[:1500].lower()
        if status == 429:
            if re.search(r"per ?day|perday|daily|\btpd\b|\brpd\b", err):
                return 24 * 60
            wait = re.search(r'retry(?:delay)?"?:\s*"?(\d+)(?:\.\d+)?s|try again in (?:(\d+)m)?(\d+)(?:\.\d+)?s', err)
            secs = int(wait.group(1)) if wait and wait.group(1) else (int(wait.group(2) or 0) * 60 + int(wait.group(3))) if wait else 60
            return max(1, min(60, -(-secs // 60)))
        if status in (401, 402, 403):
            return 24 * 60
        return 5 if status >= 500 or status in (0, 408) else 60

    def family(self, model_name):
        for m in self.models.values():
            if m["model"] == model_name:
                return m.get("family", "")
        return ""

    def chain(self, job):
        return [dict(self.models[i], id=i) for i in self.routes.get(job, self.routes["plan"]) if i in self.models]

    def ready(self, mid):
        """A model that can take a call now: its key is set, it is under its day cap and not cooling down."""
        m, day = self.models.get(mid), self._day()
        cool = day["cool"].get(m["model"]) if m else None
        return bool(m and self.env.get(m["key"]) and day["calls"].get(m["model"], 0) < m.get("day_cap", 10)
                    and not (cool and parse_ts(cool) > now_utc()) and day["total"] < self.cap and self.room(m, True))

    def ask(self, messages, max_tokens=1500, job="plan", avoid=None, trim=False, partial_ok=False, local=None, quick=False,
            only=None):
        """A chat question (quick, whole route) asks the two best ready models at once and keeps the first good answer,
        then the rest of the route one by one (25 Dec 2026: a plain answer took 58 s when the first models were busy)."""
        kw = dict(max_tokens=max_tokens, job=job, avoid=avoid, trim=trim, partial_ok=partial_ok, local=local, quick=quick)
        if not quick or only:
            return self._ask(messages, only=only, **kw)
        ids = [m["id"] for m in self.chain(job) if self.ready(m["id"]) and not (avoid and m.get("family") == avoid)
               and (local is None or bool(m.get("local")) == local)]
        if len(ids) < 2:
            return self._ask(messages, **kw)
        pool = ThreadPoolExecutor(2)
        try:
            todo = {pool.submit(self._ask, messages, only=[mid], **kw) for mid in ids[:2]}
            while todo:
                done, todo = wait(todo, return_when=FIRST_COMPLETED)
                for f in done:
                    text, name = f.result()
                    if text:
                        return text, name  # the slower call ends on its own in the background; its answer is not used
        finally:
            pool.shutdown(wait=False)
        return self._ask(messages, only=ids[2:], **kw) if ids[2:] else (None, None)

    def _ask(self, messages, max_tokens=1500, job="plan", avoid=None, trim=False, partial_ok=False, local=None, quick=False,
             only=None):
        """(text, model) from the first free model on the job's route that answers, or (None, None). partial_ok: a
        reply cut off at max_tokens is kept up to its last full line (fine for a chat answer, never for JSON).
        local: None = the whole route, False = hosted models only, True = only the local model on our own server.
        quick: Akhil is waiting in the chat, so a slow or busy model gets 30 s and no second try: the next model goes
        (24 Dec 2026, "getting very slow response": a busy Gemma waited, retried, then wrote 1,600 tokens). only: these
        model ids, in this order (the council asks one named model at a time)."""
        day = self._day()
        if day["total"] >= self.cap:
            return None, None
        size = sum(len(m.get("content", "")) for m in messages)
        for m in ([dict(self.models[i], id=i) for i in only if i in self.models] if only else self.chain(job)):
            key = self.env.get(m["key"], "")
            if not key or (avoid and m.get("family") == avoid) or (local is not None and bool(m.get("local")) != local):
                continue
            name, url = m["model"], m["url"]
            if day["calls"].get(name, 0) >= m.get("day_cap", 10) * (1 if quick else 0.7):  # 30% kept for Akhil's questions
                continue
            cool = day["cool"].get(name)
            if cool and parse_ts(cool) > now_utc() or not self.room(m, quick):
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
            pay = {"model": name, "messages": msgs, "temperature": 0.2, "max_tokens": max_tokens, **m.get("extra", {})}
            if "generativelanguage" in url and name.startswith("gemini"):
                pay["reasoning_effort"] = "low"
            for attempt in (1, 2):  # a second try only for a failure worth retrying (llm_errors.py, DeepSeek Harness)
                day["calls"][name] = day["calls"].get(name, 0) + 1
                day["total"] = day.get("total", 0) + 1
                st, body = self.call("POST", url, {"Authorization": f"Bearer {key}"}, body=pay,
                                     timeout=240 if m.get("local") else 20 if quick else 90, tries=1)
                more = not quick and attempt == 1 and day["calls"][name] < m.get("day_cap", 10) and day["total"] < self.cap
                if st == 200:
                    use = body.get("usage") or {}
                    tin, tout = int(use.get("prompt_tokens") or 0), int(use.get("completion_tokens") or 0)
                    day["tok"][name] = [a + b for a, b in zip(day["tok"].get(name, [0, 0]), (tin, tout))]
                    if shared_quota.bills(m) == shared_quota.CF:
                        day["neur"][name] = day["neur"].get(name, 0) + shared_quota.neurons(name, tin, tout)
                    choice = (body.get("choices") or [{}])[0]
                    text = re.sub(r"<think>[\s\S]*?</think>", "", (choice.get("message") or {}).get("content") or "").strip()
                    if text and choice.get("finish_reason") != "length" and "<think>" not in text:
                        return text, name
                    if partial_ok and choice.get("finish_reason") == "length" and "<think>" not in text and text.count("\n") >= 2:
                        return text.rsplit("\n", 1)[0].strip() + "\n(cut short)", name
                    print(f"model {name}: {'cut off at max_tokens' if choice.get('finish_reason') == 'length' else 'empty reply'}",
                          file=sys.stderr)
                    if more and llm_errors.empty_answer(choice, text):
                        self.sleep(llm_errors.wait(attempt, st))
                        continue
                    break
                err = json.dumps(body)[:1500] if isinstance(body, (dict, list)) else str(body)[:1500]
                act = llm_errors.classify(st, err)
                if act == "retry" and more:
                    self.sleep(llm_errors.wait(attempt, st))
                    continue
                if act != "skip":
                    mins = 24 * 60 if act == "key" else next_reset(m) if act == "day" else self.cool_minutes(st, body)
                    prov = shared_quota.bills(m)  # Cloudflare and OpenRouter count the day for the whole account
                    for o in ([x for x in self.models.values() if shared_quota.bills(x) == prov]
                              if act == "day" and prov in (shared_quota.CF, shared_quota.OR) else [m]):
                        day["cool"][o["model"]] = iso(now_utc() + timedelta(minutes=mins))
                print(f"model {name}: HTTP {st} ({act}), " + ("next model" if act == "skip" else f"cooling {mins} min")
                      + (" - the key or model id was refused" if act == "key" else ""), file=sys.stderr)
                break
        return None, None
