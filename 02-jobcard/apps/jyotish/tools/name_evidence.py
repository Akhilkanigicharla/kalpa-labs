#!/usr/bin/env python3
"""Evidence for the naming kit's name check (22 Dec 2026). Runs in GitHub Actions through wikidata_names.py (this repo's
cloud sessions cannot reach these hosts). Every source here allows commercial reuse, or is kept only as a yes/no
confirmation and never printed:

  wikidata  CC0 1.0      given-name items with Telugu/Hindi labels; Telugu labels of Indian people with that given name
                         (P735) and their sex (P21); Hindi, Sanskrit and Telugu lexemes with English sense glosses
                         https://www.wikidata.org/wiki/Wikidata:Licensing
  aksharantar CC0 (mined) / CC-BY 4.0 (manual), AI4Bharat: Telugu and Hindi words paired with their English spelling
                         https://huggingface.co/datasets/ai4bharat/Aksharantar
  sahasranama MIT        gnumanth/vishnu-sahasranama (Hugging Face), Sanskrit names with English meanings
  wiktionary  CC BY-SA 4.0 via kaikki.org extracts: used ONLY to confirm that a sense or a gender agrees; its wording is
                         never copied into the app or the kit (share-alike). https://kaikki.org/

Output is added to the wikidata-names.json the workflow saves on branch data/names-candidates. tools/checked_names.js
turns it into src/names-checked.js with the two-source rule."""
import gzip, io, json, re, sys, time, urllib.parse, urllib.request, zipfile

ENDPOINT = "https://query.wikidata.org/sparql"
# QLever (University of Freiburg) serves the same Wikidata dump (CC0) without the WDQS outage limit; tried first.
QLEVER = "https://qlever.cs.uni-freiburg.de/api/wikidata"
PREFIXES = """PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX schema: <http://schema.org/>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX ontolex: <http://www.w3.org/ns/lemon/ontolex#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
"""
UA = "KalpaLabs-names/1.1 (github.com/Akhilkanigicharla/kalpa-labs; CC0 data use)"
GIVEN = {"Q12308941": "m", "Q11879590": "f", "Q3409032": "u", "Q202444": "u"}
LANGS = {"Q1568": "hi", "Q11059": "sa", "Q8097": "te"}
SAHASRANAMA = "https://huggingface.co/datasets/gnumanth/vishnu-sahasranama/resolve/main/vishnu_sahasranama.jsonl"
AKSHARANTAR = "https://huggingface.co/datasets/ai4bharat/Aksharantar/resolve/main/%s.zip"
KAIKKI = ["https://kaikki.org/dictionary/%s/kaikki.org-dictionary-%s.jsonl",
          "https://kaikki.org/dictionary/%s/kaikki.org-dictionary-%s.jsonl.gz"]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def get(url, timeout=300, accept=None):
    h = {"User-Agent": UA}
    if accept:
        h["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        return r.read()


T0 = time.time()
SPARQL_BUDGET = 22 * 60  # the workflow job stops at 40 minutes; leave room for the downloads and the save step
GAP = 63                 # WDQS has been limited to 1 request a minute since its December outage
_last = [0.0]


def qlever(q):
    url = QLEVER + "?" + urllib.parse.urlencode({"query": PREFIXES + q})
    try:
        b = json.loads(get(url, 120, "application/sparql-results+json"))["results"]["bindings"]
        log("qlever ok", len(b))
        return b
    except Exception as e:
        log("qlever failed", type(e).__name__, str(e)[:160])
        return None


def sparql(q, tries=2):
    if time.time() - T0 > SPARQL_BUDGET:
        log("sparql budget used up, skipping")
        return None
    b = qlever(q)
    if b:
        return b
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": q, "format": "json"})
    for i in range(tries):
        wait = _last[0] + GAP - time.time()
        if time.time() + max(wait, 0) - T0 > SPARQL_BUDGET:
            log("sparql budget used up, skipping")
            return None
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            return json.loads(get(url, 75, "application/sparql-results+json"))["results"]["bindings"]
        except Exception as e:  # 429/503/timeout (WDQS stops a query at 60 s)
            log("sparql retry", i + 1, type(e).__name__, str(e)[:160])
    return None


def v(b, k):
    return b.get(k, {}).get("value", "")


def qid(b, k):
    return v(b, k).rsplit("/", 1)[-1]


def given_names():
    """Given-name items (male, female, unisex, any) that carry a Telugu or a Hindi label: two queries, one per language."""
    out = {}
    for lang in ("te", "hi"):
        q = """SELECT ?item ?cls ?lab ?en WHERE { VALUES ?cls { wd:Q12308941 wd:Q11879590 wd:Q3409032 wd:Q202444 }
          ?item wdt:P31 ?cls ; rdfs:label ?lab . FILTER(LANG(?lab) = "%s")
          OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") } }""" % lang
        b = sparql(q)
        log("given", lang, None if b is None else len(b))
        for x in b or []:
            g = GIVEN.get(qid(x, "cls"), "u")
            r = out.setdefault(qid(x, "item"), {"qid": qid(x, "item"), "type": g, "en": v(x, "en"), "te": "", "hi": ""})
            if g != "u":
                r["type"] = g
            r[lang] = v(x, "lab")
            r["en"] = r["en"] or v(x, "en")
    return list(out.values())


def people():
    """Telugu labels and sex of Indian people (P27 India) by given name (P735): spelling and gender evidence."""
    rows = []
    q = """SELECT ?gn ?tl WHERE { ?p wdt:P27 wd:Q668 ; wdt:P735 ?gn ; rdfs:label ?tl . FILTER(LANG(?tl) = "te") }"""
    b = sparql(q)
    log("people te", None if b is None else len(b))
    for x in b or []:
        rows.append({"gn": qid(x, "gn"), "te": v(x, "tl")})
    sex = []
    q = """SELECT ?gn ?sex (COUNT(?p) AS ?c) WHERE { ?p wdt:P27 wd:Q668 ; wdt:P735 ?gn ; wdt:P21 ?sex . }
           GROUP BY ?gn ?sex"""
    b = sparql(q)
    log("people sex", None if b is None else len(b))
    for x in b or []:
        s = {"Q6581097": "m", "Q6581072": "f"}.get(qid(x, "sex"))
        if s:
            sex.append({"gn": qid(x, "gn"), "sex": s, "n": int(v(x, "c") or 0)})
    # English labels of the given names those people use (some given-name items are not in the classes above)
    q = """SELECT DISTINCT ?gn ?en WHERE { ?p wdt:P27 wd:Q668 ; wdt:P735 ?gn . ?gn rdfs:label ?en FILTER(LANG(?en) = "en") }"""
    b = sparql(q)
    log("people gn en", None if b is None else len(b))
    gn_en = {qid(x, "gn"): v(x, "en") for x in b or []}
    return rows, sex, gn_en


def named_after():
    """Given names whose Wikidata item says what they are named after (P138), with that item's English label and description."""
    q = """SELECT ?gn ?t ?tl ?td WHERE { VALUES ?cls { wd:Q12308941 wd:Q11879590 wd:Q3409032 wd:Q202444 }
      ?gn wdt:P31 ?cls ; wdt:P138 ?t . ?t rdfs:label ?tl . FILTER(LANG(?tl) = "en")
      OPTIONAL { ?t schema:description ?td FILTER(LANG(?td) = "en") } }"""
    b = sparql(q)
    log("named after", None if b is None else len(b))
    return [{"gn": qid(x, "gn"), "target": qid(x, "t"), "label": v(x, "tl"), "desc": v(x, "td")[:160]} for x in b or []]


def lexemes():
    out = []
    for lq, lang in LANGS.items():
        q = """SELECT ?l ?lemma ?cat ?g ?gloss WHERE { ?l dct:language wd:%s ; wikibase:lemma ?lemma ;
              wikibase:lexicalCategory ?cat ; ontolex:sense ?s . ?s skos:definition ?gloss FILTER(LANG(?gloss) = "en")
              OPTIONAL { ?l wdt:P5185 ?g } }""" % lq
        b = sparql(q)
        log("lexemes", lang, None if b is None else len(b))
        for x in b or []:
            g = {"Q499327": "m", "Q1775415": "f", "Q1775461": "n"}.get(qid(x, "g"), "")
            out.append({"lid": qid(x, "l"), "lang": lang, "lemma": v(x, "lemma"), "cat": qid(x, "cat"), "g": g,
                        "gloss": v(x, "gloss")[:200]})
    return out


def sahasranama():
    try:
        return [json.loads(l) for l in get(SAHASRANAMA).decode("utf-8").splitlines() if l.strip()]
    except Exception as e:
        log("sahasranama failed", e)
        return []


def keyset(cands):
    """Words we want evidence for: Devanagari and Telugu forms, and lower-case English spellings."""
    native, roman = set(), set()
    for c in cands:
        for k in ("te", "hi"):
            w = (c.get(k) or "").strip().split(" ")[0]
            if w:
                native.add(w)
        e = (c.get("en") or "").strip()
        if e and " " not in e:
            roman.add(e.lower())
    return native, roman


def aksharantar(lang, native, roman):
    """Pairs (native, english) from one Aksharantar language whose native word or English spelling we care about."""
    out = []
    try:
        z = zipfile.ZipFile(io.BytesIO(get(AKSHARANTAR % lang, 900)))
    except Exception as e:
        log("aksharantar", lang, "failed", e)
        return out
    for name in z.namelist():
        if not name.endswith(".json"):
            continue
        with z.open(name) as f:
            for line in io.TextIOWrapper(f, encoding="utf-8"):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                nw, ew = r.get("native word", ""), str(r.get("english word", "")).lower()
                if nw in native or ew in roman:
                    out.append({"lang": lang, "native": nw, "en": ew, "src": r.get("source", ""), "file": name.rsplit("/", 1)[-1]})
    log("aksharantar", lang, len(out))
    return out


def kaikki(language, native):
    """Wiktionary (CC BY-SA) entries for our words: kept only to confirm a sense or a gender, never printed."""
    data = None
    for pat in KAIKKI:
        try:
            raw = get(pat % (language, language.replace(" ", "")), 900)
            data = gzip.decompress(raw) if pat.endswith(".gz") else raw
            break
        except Exception as e:
            log("kaikki", language, pat[-9:], "failed", e)
    out = []
    for line in (data or b"").decode("utf-8", "replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        w = r.get("word", "")
        if w not in native:
            continue
        gl = []
        for s in r.get("senses", []):
            gl += s.get("glosses", [])[:1]
        out.append({"lang": language, "word": w, "pos": r.get("pos", ""), "glosses": [g[:200] for g in gl[:4]]})
    log("kaikki", language, len(out))
    return out


def add_evidence(doc, names_js_path=None, prev=None):
    """Called by wikidata_names.py after the native-label query. Adds keys to doc in place. A section that fails or comes
    back empty in this run keeps the previous run's rows (prev), so runs add up when WDQS is slow."""
    t0 = time.time()
    prev = prev or {}
    keep = lambda key, new: new if new else prev.get(key, new)
    doc["lexemes"] = keep("lexemes", lexemes())
    pt, ps, pg = people()
    doc["people_te"], doc["people_sex"], doc["people_gn_en"] = keep("people_te", pt), keep("people_sex", ps), keep("people_gn_en", pg)
    doc["given"] = keep("given", given_names())
    doc["named_after"] = keep("named_after", named_after())
    sah = sahasranama()
    cands = list(doc.get("rows", [])) + doc["given"]
    gn_en = doc["people_gn_en"]
    cands += [{"en": gn_en.get(p["gn"], ""), "te": p["te"]} for p in doc["people_te"]]
    cands += [{"en": re.sub(r"(h|m)$", "", s.get("name", "")), "hi": re.sub(r"(ः|म्|्)$", "", s.get("sanskrit", ""))} for s in sah]
    if names_js_path:
        try:
            for line in open(names_js_path, encoding="utf-8"):
                p = line.strip().split("|")
                if len(p) >= 4 and re.match(r"^[A-Z][a-z]+$", p[0]):
                    cands.append({"en": p[0], "hi": p[1], "te": p[4] if len(p) > 4 else ""})
        except OSError:
            pass
    native, roman = keyset(cands)
    log("keys", len(native), "native", len(roman), "roman")
    doc["aksharantar"] = keep("aksharantar", aksharantar("tel", native, roman) + aksharantar("hin", native, roman))
    doc["wiktionary_confirm_only"] = keep("wiktionary_confirm_only", kaikki("Telugu", native) + kaikki("Hindi", native) + kaikki("Sanskrit", native))
    doc["licences"] = {
        "wikidata": "CC0 1.0 (https://www.wikidata.org/wiki/Wikidata:Licensing)",
        "aksharantar": "AI4Bharat Aksharantar: mined data CC0, manually collected data CC-BY 4.0 (dataset card)",
        "sahasranama": "MIT (gnumanth/vishnu-sahasranama card), fetched by the workflow into vishnu-sahasranama.jsonl",
        "wiktionary_confirm_only": "CC BY-SA 4.0 / GFDL via kaikki.org; confirmation only, never printed",
    }
    log("evidence done in", int(time.time() - t0), "s")
