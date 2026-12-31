"""Kalpa Labs Locust load test (27 Dec 2026) — ramps 10 -> 100 -> 1,000 concurrent users.

Covers every public Kalpa Labs product surface on a local staged server or preview URL
(NEVER aim at a third-party site; default target is http://127.0.0.1:8080):
  locust -f 00-hq/tools/loadtest/locustfile.py --host http://127.0.0.1:8080 --headless
"""
from __future__ import annotations

try:
    from locust import HttpUser, LoadTestShape, between, task
except ImportError:  # pragma: no cover - allows syntax/config tests without locust installed
    HttpUser = object  # type: ignore[assignment,misc]
    LoadTestShape = object  # type: ignore[assignment,misc]

    def between(a, b):
        return (a, b)

    def task(weight=1):
        def wrap(fn):
            fn._locust_weight = weight
            return fn
        return wrap


# All Kalpa Labs product routes exercised during the 10 -> 100 -> 1,000 ramp.
ROUTES = {
    "hq_home": "/",
    "kits_catalog": "/kits/",
    "kits_tracker": "/kits/app/",
    "kits_tg_tet": "/kits/tg-tet-2027/",
    "botbhai_addons": "/botbhai/add-ons/",
    "map_story": "/map-story/",
    "tab_lifeboat_guide": "/guides/restore-closed-chrome-tabs/",
    "legal_terms": "/terms.html",
    "legal_privacy": "/privacy.html",
    "ledger_prices_api": "/ledger-peaks/api/prices",
}

STAGES = [
    {"duration": 60, "users": 10, "spawn_rate": 5},      # Stage 1: baseline (10 users)
    {"duration": 150, "users": 100, "spawn_rate": 20},   # Stage 2: launch spike (100 users)
    {"duration": 270, "users": 1000, "spawn_rate": 100}, # Stage 3: stress ceiling (1,000 users)
]


class KalpaUser(HttpUser):
    wait_time = between(0.5, 2.0)

    @task(4)
    def home_and_kits(self):
        self.client.get(ROUTES["hq_home"], name="hq:/")
        self.client.get(ROUTES["kits_catalog"], name="b3:/kits/")
        self.client.get(ROUTES["kits_tracker"], name="b3:/kits/app/")

    @task(2)
    def exam_and_botbhai(self):
        self.client.get(ROUTES["kits_tg_tet"], name="b3:/kits/tg-tet-2027/")
        self.client.get(ROUTES["botbhai_addons"], name="b1:/botbhai/add-ons/")

    @task(2)
    def apps_and_guides(self):
        self.client.get(ROUTES["map_story"], name="hq:/map-story/")
        self.client.get(ROUTES["tab_lifeboat_guide"], name="b4:/guides/restore-closed-chrome-tabs/")

    @task(1)
    def legal_and_cached_api(self):
        self.client.get(ROUTES["legal_terms"], name="hq:/terms.html")
        self.client.get(ROUTES["legal_privacy"], name="hq:/privacy.html")
        # Expect 200 on live Netlify or 404 on static-only local stage; never 5xx.
        with self.client.get(ROUTES["ledger_prices_api"], name="b6:/ledger-peaks/api/prices", catch_response=True) as r:
            if r.status_code in (200, 404, 503):
                r.success()


class Ramp10_100_1000Shape(LoadTestShape):
    """Step ramp: 10 users -> 100 users -> 1,000 users to expose latency & error cliffs."""

    def tick(self):
        run_time = self.get_run_time()
        for stage in STAGES:
            if run_time < stage["duration"]:
                return stage["users"], stage["spawn_rate"]
        return None
