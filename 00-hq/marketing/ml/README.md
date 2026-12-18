# Marketing ML agents (team v3, 18 Dec 2026)

Small free models that run on CPU in GitHub Actions (`.github/workflows/marketing-ml.yml`). Inference is stdlib Python, so
`swarm.py` can score and screen posts with no installs and no model calls. Research and sources:
`../swarm/research/team-v3-2026-12-18.md`.

| Agent | File | What it does | Data it learns from |
|---|---|---|---|
| Nadi | `trends.py` | Spikes on 23 syllabus articles + top-list titles that pass a strict gate (`pillars.json`: keywords, blocklist); e5 only re-ranks | Wikimedia pageviews en/te/hi (CC0) + `03-kits/engine/dist/exam-dates.json` |
| Tula | `scorer.py`, `train_hooks.py` | Ranks the 10 hooks (best 3 go to the copywriter) and orders cleared posts | Upworthy Research Archive (CC BY 4.0), later our own results |
| Kavach | `safety.py` | Holds back posts with promises, prices in tips, non-Kalpa links, >3 hashtags, over-length | rules |
| Kaal | `timing.py` | Picks the campaign slot time per day (Thompson sampling); no results = calendar time kept | our results + study priors |
| Prayog | `abtest.py` | P(variant B beats A), expected loss | our results |
| Mapak + Abhyas | `learner.py` | Reads `results.jsonl`, updates Kaal, trains the post model at 150+ results, writes `ml-report.md` | our results |

Outputs live in `00-hq/knowledge/marketing/ml/` (trends.json, trend-history.json, timing.json, slot_times.json, hook_model.json,
post_model.json, ml-report.md). `results.jsonl` is filled only from official APIs of Kalpa's own accounts; no channel reports
numbers yet, so Kaal keeps the calendar time and Tula uses the Upworthy model or the hand prior.

```bash
python3 00-hq/marketing/ml/test_ml.py                 # offline tests (training tests need scikit-learn)
python3 00-hq/marketing/ml/trends.py fetch --dry-run  # network: Wikimedia
python3 00-hq/marketing/ml/train_hooks.py --dry-run   # network: OSF (Upworthy); needs scikit-learn
python3 00-hq/marketing/ml/timing.py                  # writes slot_times.json
python3 00-hq/marketing/ml/learner.py --dry-run
```
