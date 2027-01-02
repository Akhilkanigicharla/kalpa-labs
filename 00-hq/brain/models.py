"""Free models for the company brain, one route per kind of job (23 Dec 2026, Akhil: "Use multi model company brain")."""
import json, re, sys, threading, time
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

EMPTY_COOL_MIN = 3
NEAR = 3   # a quick question races the route's best with the fastest of the next three, never with the weak end of the route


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

    Every model keeps its own daily count, cool-down and recent latency (ms), shared by all routes. Quick chat calls
    race the route's best ready model and the quickest measured one near it; the first good reply wins. `avoid` excludes a model family."""

    def __init__(self, cfg, env, state, call=http):
        llm = cfg["llm"]
        self.models, self.routes = llm["models"], llm["routes"]
        here = re.compile(r"^https?://(127\.0\.0\.1|localhost)(:\d+)?(/|$)")
        self.models = {k: {x: y for x, y in m.items() if x != "bills"} if m.get("local") and here.match(env.get(m["key"], "")) else m
                       for k, m in self.models.items()}
        self.env, self.state, self.call = env, state, call
        self.cap = cfg["limits"]["llm_calls_per_day"]
        self.sleep = time.sleep
        self._lock = threading.RLock()
        self.shared = shared_quota.Shared(env) if call is http and llm.get("shared_count", True) else None

    def _day(self):
        """Call counts. Each model's count resets on its provider's day; the brain's total cap resets in IST."""
        with self._lock:
            d, today = self.state.d.setdefault("llm", {}), now_utc().astimezone(IST).strftime("%Y-%m-%d")
            for k, v in (("calls", {}), ("cool", {}), ("day_of", {}), ("tok", {}), ("neur", {}), ("lat", {})):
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
        with self._lock:
            d = self._day()
            by = lambda prov: [m["model"] for m in self.models.values() if shared_quota.bills(m) == prov]  # noqa: E731
            return {"calls": dict(d["calls"]), "tok": {k: list(v) for k, v in d["tok"].items()},
                    "cf_neurons": sum(d["neur"].get(n, 0) for n in by(shared_quota.CF)),
                    "or_calls": sum(d["calls"].get(n, 0) for n in by(shared_quota.OR))}

    def room(self, m, quick):
        return not self.shared or self.shared.room(m, self.own(), quick)

    @staticmethod
    def cool_minutes(status, body):
        """How long to leave a model alone after an error."""
        err = json.dumps(body)[:1500].lower() if isinstance(body, (dict, list)) else str(body)[:1500].lower()
        if status == 429:
            if re.search(r"per ?day|perday|daily|\btpd\b|\brpd\b", err):
                return 24 * 60
            wait_m = re.search(r'retry(?:delay)?"?:\s*"?(\d+)(?:\.\d+)?s|try again in (?:(\d+)m)?(\d+)(?:\.\d+)?s', err)
            secs = int(wait_m.group(1)) if wait_m and wait_m.group(1) else (int(wait_m.group(2) or 0) * 60 + int(wait_m.group(3))) if wait_m else 60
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

    def _note_lat(self, name, ms):
        with self._lock:
            lat = self._day()["lat"]
            prev = lat.get(name)
            lat[name] = round(ms if prev is None else 0.6 * ms + 0.4 * prev, 1)

    def _sort_quick(self, ids):
        """Keep the route's first ready model as racer #1; use EMA latency only to pick the fastest backup as racer #2."""
        if len(ids) < 2:
            return ids
        with self._lock:
            lat = self._day()["lat"]
        if not lat:
            return ids
        rest = ids[1:]
        near = rest[:NEAR]   # the first good answer wins the race, so a small fast model far down the route must not be in it
        if not any(self.models[mid]["model"] in lat for mid in near):
            return ids
        fast = min(near, key=lambda mid: (0 if self.models[mid]["model"] in lat else 1, lat.get(self.models[mid]["model"], 0.0)))
        return [ids[0], fast, *[mid for mid in rest if mid != fast]]

    def ready(self, mid):
        """A model that can take a call now: its key is set, it is under its day cap and not cooling down."""
        with self._lock:
            m, day = self.models.get(mid), self._day()
            cool = day["cool"].get(m["model"]) if m else None
            ok = bool(m and self.env.get(m["key"]) and day["calls"].get(m["model"], 0) < m.get("day_cap", 10)
                      and not (cool and parse_ts(cool) > now_utc()) and day["total"] < self.cap)
        return ok and self.room(m, True)

    def ask(self, messages, max_tokens=1500, job="plan", avoid=None, trim=False, partial_ok=False, local=None, quick=False,
            only=None):
        """A chat question (quick, whole route) races the route's best ready model with the fastest ready backup."""
        kw = dict(max_tokens=max_tokens, job=job, avoid=avoid, trim=trim, partial_ok=partial_ok, local=local, quick=quick)
        if not quick or only:
            return self._ask(messages, only=only, **kw)
        ids = [m["id"] for m in self.chain(job) if self.ready(m["id"]) and not (avoid and m.get("family") == avoid)
               and (local is None or bool(m.get("local")) == local)]
        ids = self._sort_quick(ids)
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
        """(text, model) from the first free model on the job's route that answers, or (None, None)."""
        with self._lock:
            if self._day()["total"] >= self.cap:
                return None, None
        size = sum(len(m.get("content", "")) for m in messages)
        for m in ([dict(self.models[i], id=i) for i in only if i in self.models] if only else self.chain(job)):
            key = self.env.get(m["key"], "")
            if not key or (avoid and m.get("family") == avoid) or (local is not None and bool(m.get("local")) != local):
                continue
            name, url = m["model"], m["url"]
            with self._lock:
                day = self._day()
                if day["calls"].get(name, 0) >= m.get("day_cap", 10) * (1 if quick else 0.7):  # 30% kept for Akhil's questions
                    continue
                cool = day["cool"].get(name)
                if cool and parse_ts(cool) > now_utc():
                    continue
            if not self.room(m, quick):
                continue
            msgs, room = messages, m.get("max_chars", 100000)
            if size > room:
                if not trim:
                    continue
                cut, last = size - room, messages[-1]["content"]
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
                with self._lock:
                    day = self._day()
                    if day["total"] >= self.cap or day["calls"].get(name, 0) >= m.get("day_cap", 10) * (1 if quick or attempt > 1 else 0.7):
                        break   # another question took the last call between the check above and here
                    day["calls"][name] = day["calls"].get(name, 0) + 1
                    day["total"] = day.get("total", 0) + 1
                t0 = time.monotonic()
                st, body = self.call("POST", url, {"Authorization": f"Bearer {key}"}, body=pay,
                                     timeout=240 if m.get("local") else 20 if quick else 90, tries=1)
                elapsed_ms = (time.monotonic() - t0) * 1000
                with self._lock:
                    day = self._day()
                    more = not quick and attempt == 1 and day["calls"][name] < m.get("day_cap", 10) and day["total"] < self.cap
                if st == 200:
                    use = body.get("usage") or {}
                    tin, tout = int(use.get("prompt_tokens") or 0), int(use.get("completion_tokens") or 0)
                    with self._lock:
                        day = self._day()
                        day["tok"][name] = [a + b for a, b in zip(day["tok"].get(name, [0, 0]), (tin, tout))]
                        if shared_quota.bills(m) == shared_quota.CF:
                            day["neur"][name] = day["neur"].get(name, 0) + shared_quota.neurons(name, tin, tout)
                    choice = (body.get("choices") or [{}])[0]
                    text = re.sub(r"<think>[\s\S]*?</think>", "", (choice.get("message") or {}).get("content") or "").strip()
                    if text and choice.get("finish_reason") != "length" and "<think>" not in text:
                        self._note_lat(name, elapsed_ms)
                        return text, name
                    if partial_ok and choice.get("finish_reason") == "length" and "<think>" not in text and text.count("\n") >= 2:
                        self._note_lat(name, elapsed_ms)
                        return text.rsplit("\n", 1)[0].strip() + "\n(cut short)", name
                    cut_off = choice.get("finish_reason") == "length"
                    print(f"model {name}: {'cut off at max_tokens' if cut_off else 'empty reply'}", file=sys.stderr)
                    if more and llm_errors.empty_answer(choice, text):
                        self.sleep(llm_errors.wait(attempt, st))
                        continue
                    if not cut_off and not text:  # only a really empty reply cools; a caller's own short max_tokens is not the model's fault
                        with self._lock:
                            self._day()["cool"][name] = iso(now_utc() + timedelta(minutes=EMPTY_COOL_MIN))
                    break
                if st == 0 or st >= 500:  # unreachable or provider outage: do not burn the brain's daily total cap
                    with self._lock:
                        day = self._day()
                        day["total"] = max(0, day.get("total", 0) - 1)
                err = json.dumps(body)[:1500] if isinstance(body, (dict, list)) else str(body)[:1500]
                act = llm_errors.classify(st, err)
                if act == "retry" and more:
                    self.sleep(llm_errors.wait(attempt, st))
                    continue
                if act != "skip":
                    mins = 24 * 60 if act == "key" else next_reset(m) if act == "day" else self.cool_minutes(st, body)
                    prov = shared_quota.bills(m)  # Cloudflare and OpenRouter count the day for the whole account
                    with self._lock:
                        day = self._day()
                        for o in ([x for x in self.models.values() if shared_quota.bills(x) == prov]
                                  if act == "day" and prov in (shared_quota.CF, shared_quota.OR) else [m]):
                            day["cool"][o["model"]] = iso(now_utc() + timedelta(minutes=mins))
                print(f"model {name}: HTTP {st} ({act}), " + ("next model" if act == "skip" else f"cooling {mins} min")
                      + (" - the key or model id was refused" if act == "key" else ""), file=sys.stderr)
                break
        return None, None
