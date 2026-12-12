#!/usr/bin/env python3
"""Candidate given names from Wikidata (CC0) for the naming kit (12 Dec 2026, Akhil: "Do debug and search again").
Pulls given-name items (male Q12308941, female Q11879590, unisex Q3409032, given name Q202444) that carry a Telugu or Hindi label.
Output: JSON rows {qid, type, en, te, hi}. These are CANDIDATES only: no meanings, not shown in the app or kit until a
Telugu speaker and a priest/Sanskrit reader approve each one (names-datasets-2026-12-12.md section 4).
Runs in GitHub Actions (this repo's cloud sessions cannot reach query.wikidata.org). Usage: wikidata_names.py OUT.json"""
import json, sys, time, urllib.parse, urllib.request

ENDPOINT = "https://query.wikidata.org/sparql"
UA = "KalpaLabs-names/1.0 (github.com/Akhilkanigicharla/kalpa-labs; CC0 data use)"
TYPES = {"Q12308941": "m", "Q11879590": "f", "Q3409032": "u", "Q202444": "u"}
Q = """SELECT ?item ?en ?te ?hi WHERE {
  ?item wdt:P31 wd:%s .
  OPTIONAL { ?item rdfs:label ?te FILTER(LANG(?te) = "te") }
  OPTIONAL { ?item rdfs:label ?hi FILTER(LANG(?hi) = "hi") }
  FILTER(BOUND(?te) || BOUND(?hi))
  OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") }
}"""


def run(q, tries=4):
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": q, "format": "json"})
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["results"]["bindings"]
        except Exception as e:  # 429/503/timeout: back off and retry
            print("retry", i + 1, type(e).__name__, str(e)[:120], file=sys.stderr)
            time.sleep(10 * (i + 1))
    raise SystemExit("Wikidata query failed after retries")


def main(out):
    rows, seen = [], set()
    for qid, g in TYPES.items():
        b = run(Q % qid)
        print(qid, len(b), "rows", file=sys.stderr)
        for x in b:
            item = x["item"]["value"].rsplit("/", 1)[-1]
            if item in seen:
                continue
            seen.add(item)
            rows.append({"qid": item, "type": g, "en": x.get("en", {}).get("value", ""),
                         "te": x.get("te", {}).get("value", ""), "hi": x.get("hi", {}).get("value", "")})
        time.sleep(2)
    json.dump({"source": "Wikidata (CC0 1.0)", "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": rows},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(rows), "candidate names written to", out)


if __name__ == "__main__":
    main(sys.argv[1])
