# Kalpa Labs Scale Audit & Load Test (`10 → 100 → 1,000`)

Covers all 5 pre-launch scaling checks across every Kalpa Labs world:

1. **Caching:** Edge CDN (`_headers` / `netlify.toml`) + Netlify Blobs (12h cache for Ledger Peaks prices).
2. **Background jobs:** Heavy work runs asynchronously in GitHub Actions, Oracle timers, and BotBhai's indexed `jobs` queue (`jobs_queue_poll`).
3. **Database indexes:** Composite B-Tree indexes across all 5 SQL databases (`01-botbhai`, `02-jobcard`, `06-finops`, `08-microapps/qr`, `00-hq/brain-watch`).
4. **Load testing (`Locust`):** Step-ramped load test (`10 → 100 → 1,000` users) against a local staged site.
5. **Horizontal scaling:** Stateless Netlify CDN + serverless Functions and Cloudflare Workers across all web worlds.

## Commands

```bash
# 1. Verify all 5 scaling pillars statically (0 dependencies)
python3 00-hq/tools/loadtest/scale_audit.py

# 2. Run unit tests
python3 00-hq/tools/loadtest/test_scale_audit.py

# 3. Run live Locust ramp against a local staged site (never against third-party sites)
python3 -m http.server 8080 --directory /tmp/stage &
pip install locust==2.32.6
locust -f 00-hq/tools/loadtest/locustfile.py --host http://127.0.0.1:8080 --headless
```
