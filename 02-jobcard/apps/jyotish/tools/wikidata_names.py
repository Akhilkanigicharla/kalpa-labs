#!/usr/bin/env python3
"""Candidate given names from Wikidata (CC0) for the naming kit (12 Dec 2026, Akhil: "Do debug and search again").
Pulls given-name items (male Q12308941, female Q11879590, unisex Q3409032, given name Q202444) whose native label (P1705) is Telugu, Hindi or Sanskrit.
Output: JSON rows {qid, type, en, te, hi}. These are CANDIDATES only: no meanings, not shown in the app or kit until a
Telugu speaker and a priest/Sanskrit reader approve each one (names-datasets-2026-12-12.md section 4).
Runs in GitHub Actions (this repo's cloud sessions cannot reach query.wikidata.org). Usage: wikidata_names.py OUT.json"""
import json, sys, time, urllib.parse, urllib.request

ENDPOINT = "https://query.wikidata.org/sparql"
UA = "KalpaLabs-names/1.0 (github.com/Akhilkanigicharla/kalpa-labs; CC0 data use)"
TYPES = {"Q12308941": "m", "Q11879590": "f", "Q3409032": "u", "Q202444": "u"}
Q = """SELECT ?item ?en ?te ?hi WHERE {
  ?item wdt:P31 wd:%s ; wdt:P1705 ?native .
  FILTER(LANG(?native) = "te" || LANG(?native) = "hi" || LANG(?native) = "sa")
  OPTIONAL { ?item rdfs:label ?te FILTER(LANG(?te) = "te") }
  OPTIONAL { ?item rdfs:label ?hi FILTER(LANG(?hi) = "hi") }
  OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") }
}"""


def run(q, tries=5):
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": q, "format": "json"})
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:  # 429/503/timeout: back off and retry
            print("retry", i + 1, type(e).__name__, str(e)[:120], file=sys.stderr)
            time.sleep(20)  # WDQS asks for 1 request a minute during outages
    print("Wikidata query failed after retries", file=sys.stderr)
    return None


def main(out, prev=None):
    rows, seen, prev_doc = [], set(), {}
    # Keep rows from earlier runs: WDQS often answers only some queries during an outage, so runs add up.
    if prev:
        try:
            prev_doc = json.load(open(prev, encoding="utf-8"))
            for r in prev_doc["rows"]:
                if r["qid"] not in seen:
                    seen.add(r["qid"]); rows.append(r)
        except (OSError, ValueError, KeyError):
            pass
    doc = {"source": "Wikidata (CC0 1.0)", "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": rows}
    # 22 Dec 2026: evidence for the two-source name check first (tools/name_evidence.py, tools/checked_names.js); it shares
    # one rate limiter with the queries below, because WDQS allows 1 request a minute while its outage rule is on.
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import name_evidence
    try:
        name_evidence.add_evidence(doc, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "names.js"), prev_doc)
    except Exception as e:  # keep the native-label rows even if an evidence source fails
        print("evidence failed", type(e).__name__, str(e)[:200], file=sys.stderr)
    for qid, g in TYPES.items():
        b = name_evidence.sparql(Q % qid)
        if b is None:
            continue
        print(qid, len(b), "rows", file=sys.stderr)
        for x in b:
            item = x["item"]["value"].rsplit("/", 1)[-1]
            if item in seen:
                continue
            seen.add(item)
            rows.append({"qid": item, "type": g, "en": x.get("en", {}).get("value", ""),
                         "te": x.get("te", {}).get("value", ""), "hi": x.get("hi", {}).get("value", "")})
    json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(rows), "candidate names written to", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
