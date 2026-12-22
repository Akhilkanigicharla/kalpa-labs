# Open name datasets for the Telugu naming kit (12 Dec 2026)

Goal: 25-30 good names per naming syllable (108 padas), each with Telugu, Devanagari, English, gender and a short meaning, under a licence that allows paid use. Today `src/names.js` has 239 names; 33 syllables have none and 61 more have only 1 to 4 (counted with the app's own `syllableKey`, read-only).

## 1. Answer in 5 lines
1. No open dataset found has Indian given names **with meanings and Telugu script** under a commercial-friendly licence. The big "baby name" lists (MomJunction, Behind the Name, Scribd dumps, unlicensed GitHub scrapes) are not usable.
2. Best usable seed: **Vishnu Sahasranama on Hugging Face (MIT)**, 1,000 Sanskrit names in Devanagari with English meanings. It is male-skewed, needs stems cleaned (visarga), and its meanings show machine-written errors, so every row needs review.
3. **Wikidata (CC0)** is the right legal base for name lists with Telugu and Hindi labels, but it has no meaning field, and query.wikidata.org is blocked from this session, so the count is **not tested** (query below).
4. Expect at most roughly 15-25 good names per *common* syllable from open sources; for about 15 syllables (Nga, Nya, retroflex Na/Tha/Dha and the 10 retroflex Ta/Da padas) no source will give 25, because Sanskrit and Telugu names almost never start with them.
5. Realistic route: open lists only as a **checklist of candidate names**; Kalpa writes its own meanings (as for the 239), and a Telugu-speaking reviewer plus a priest or Sanskrit reader signs off before sale.

## 2. Candidates (licence quoted)
| Source | Licence (quoted) | Size | Fields | Scripts | Verdict and red flags |
|---|---|---|---|---|---|
| [gnumanth/vishnu-sahasranama](https://huggingface.co/datasets/gnumanth/vishnu-sahasranama) (HF, Aug 2026) | Card: "MIT License © 2026 Hemanth HM"; tag `license:mit` | 1,000 rows, 15 columns (~95 repeated names per the card) | name, iast, sanskrit, meanings[], root_word, word_split | Devanagari, IAST. No Telugu, no gender (all are epithets of Vishnu) | **Usable seed, review every row.** Names are in nominative with visarga (विष्णुः, Yugavartah), so stems must be cut. Second meaning is boilerplate on rows 301-308 ("The independent Supreme Lord ... Inner Controller"). Wrong splits seen: Anantajit as "अ + नन्तजित्", Mahashanah as "Mahā + Mahashanah". Many are not baby names (Mahashanah "great consumer at dissolution", Adrishyah "invisible"). Text is under Dvaita (Madhva) reading, not neutral. |
| Wikidata given-name items (Q202444 male, Q11879590 female, Q3409032 unisex) | [Wikidata:Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing): "All structured data in the main, property and lexeme namespaces is made available under the Creative Commons CC0 License" | Not counted (endpoint blocked) | Labels per language, gender via class, sometimes "writing system", "native label", "said to be the same as" | te and hi labels where editors added them | **Best legal base, no meanings.** Labels for Indian names are added unevenly; expect gaps and mixed transliterations. Verify before relying on it. |
| [ai4bharat/naamapadam](https://huggingface.co/datasets/ai4bharat/naamapadam) | Card YAML: `license: cc0-1.0` | 1M-10M sentences, 11 languages incl. te, hi | Tokens with PER/LOC/ORG tags | Telugu, Devanagari | **Spelling evidence only.** Person names are machine-projected ("annotations_creators: machine-generated"); no gender, no meaning; includes surnames and non-Indian names. Good for "is this Telugu spelling attested?". |
| [ai4bharat/Aksharantar](https://huggingface.co/datasets/ai4bharat/Aksharantar) | Card: "Manually collected data: Released under CC-BY license. Mined dataset (from Samanantar and IndicCorp): Released under CC0 license." | 26M pairs; tel-en 2,430K train | native word, english word, source (incl. "Named Entities Indian (AK-NEI)") | Telugu, Hindi, Sanskrit + English | **Transliteration check only** (English spelling ↔ Telugu). Words, not names; no meaning. CC-BY parts need attribution. |
| [Wiktionary: Telugu male given names](https://en.wiktionary.org/wiki/Category:Telugu_male_given_names) (and Hindi categories) | [Wiktionary:Copyrights](https://en.wiktionary.com/wiki/Wiktionary:COPY): "dual-licensed to the public under both the Creative Commons Attribution-ShareAlike 4.0 International License (CC-BY-SA)" and GFDL | 74 pages ("The following 74 pages are in this category, out of 74 total") | Headword, etymology, sometimes gloss | Telugu | **Flag: CC BY-SA** (copying meanings makes our list share-alike). Tiny; includes Smith, David, Augustus. Kaikki.org extracts inherit the same terms. Use only to confirm a name exists. |
| Monier-Williams digital (Cologne, [csl-orig mwheader.xml](https://github.com/sanskrit-lexicon/csl-orig/blob/main/v02/mw/mwheader.xml)) | "All rights reserved other than those granted under the Creative Commons Attribution Non-Commercial Share Alike license" | ~180k entries | Sanskrit headword + English meaning | Devanagari/SLP1 | **Not allowed (NC).** The 1899 print is public domain, but this digital text is not free for commercial use. Fine for a human reviewer to *consult*, not to copy. |
| [swami93/indian-names-1.5M](https://huggingface.co/datasets/swami93/indian-names-1.5M) (and copy Siddhant117) | tag `license:mit` | 114.2K rows (title says 1.5M) | one `text` column | Latin only | **Reject.** No meaning, gender or script; title and row count disagree; no stated source. |
| [shisha-07/Indian_Names_with_Gender_Dataset](https://huggingface.co/datasets/shisha-07/Indian_Names_with_Gender_Dataset) | tag `license:apache-2.0` | 42.0K rows | Name, Label (male/female/random text) | Latin only | Gender hint only; no source, no meaning. |
| [philipperemy/name-dataset](https://pypi.org/project/names-dataset/) | MIT, but names "extracted from the Facebook massive dump (533M users)" | ~hundreds of millions | name, gender probability, country (IN) | Latin | **Reject: leaked personal data**, no meanings. |
| MeghanaKap/indian_names (HF) | `license:unknown`, gated; "customer names ... extracted from call/loan record databases" | 1M-10M | name, language | Latin | **Reject: customer records.** |
| GitHub searches (gh, sorted by stars: "indian baby names", "hindu names", "telugu names", "nakshatra names", etc.) | Top hits show **no licence** (e.g. MASTREX/List-of-Indian-Names 21★, balasahebgulave/Dataset-indian-names 15★, tiwari9773/IndianBabyName, bhnsadhu/nakshatra-names, jyoth444/nakshatra-baby-names) | small | mostly scraped name+meaning | some Devanagari | **Reject: no licence, mostly scrapes.** ghimiresunil/Nepali-names-with-meaning shows MIT in search metadata, but its source is not stated; repo contents could not be opened (GitHub repo access is off for this session). satvikshri/name-db (npm page): no licence named. |
| Kaggle ("Indian Names Dataset", "Indian Names (Boys & Girls)", others) | Not readable: Kaggle pages did not show licence or columns to the fetcher | unknown | titles suggest names/gender only | unknown | Unverified; none advertises meanings. Check in a browser before any use. |

## 3. Best route to 25-30 names per syllable
1. **Candidate pool (free, legal):**
   - Wikidata given names with te/hi labels (CC0). Run this from a machine that can reach query.wikidata.org (for example an n8n HTTP node); it was **not run** here:
     ```
     SELECT ?n ?gender ?te ?hi ?en WHERE {
       VALUES ?gender { wd:Q202444 wd:Q11879590 wd:Q3409032 }
       ?n wdt:P31 ?gender .
       OPTIONAL { ?n rdfs:label ?te FILTER(LANG(?te)="te") }
       OPTIONAL { ?n rdfs:label ?hi FILTER(LANG(?hi)="hi") }
       OPTIONAL { ?n rdfs:label ?en FILTER(LANG(?en)="en") }
       FILTER(BOUND(?te) || BOUND(?hi)) }
     ```
     Record the row count and how many have both te and hi labels in this file when run.
   - Vishnu Sahasranama (MIT): cut stems (विष्णुः → विष्णु), keep only names a family would give, take meanings as a draft only.
   - Traditional public-domain name lists the team can read directly: Vishnu, Lalita and Shiva Sahasranamas, Ashtottaras of Lakshmi, Saraswati, Durga, Ganesha, Venkateswara. The names in these texts are centuries old; copy names only, never a modern translation's wording.
2. **Bucket by syllable** with the app's own `syllableKey` (vowel length ignored, श = ष). Count per pada; target 25-30 where the pool allows.
3. **Write meanings ourselves** (one plain line, as in the 239), using the reviewer's knowledge and public-domain dictionaries (Apte 1890, Monier-Williams 1899 print scans as reference only, not the NC digital text).
4. **Telugu spelling:** convert from Devanagari (existing `devToTelugu`), then check against Naamapadam/Aksharantar Telugu attestations (CC0/CC-BY) and the native reviewer. English spelling: Telugu-style (Lohith, Amrutha) as the app already does.
5. **Hard syllables (about 15 padas):** Nga, Nya, retroflex Na, Tha, Dha, and retroflex Ta/Ti/Tu/Te/To and Da/Di/Du/De/Do. Do not invent names. Show the kit's existing fallback (other padas of the same nakshatra) and ask the reviewing priest which regional convention to print (for example, some lists accept dental Ta/Da names for retroflex padas; Ardra pada 4 is Chha or Na by region; Shravana has a Khi/Khu/Khe/Kho variant). Write that decision into `src/data.js` notes, with the source.
6. **Attribution page** in the kit: "Contains data from Wikidata (CC0)", "Vishnu Sahasranama dataset by Hemanth HM (MIT)", "AI4Bharat Aksharantar (CC-BY / CC0)" if used.

Rough yield (estimate, not counted): Sahasranama after cleaning maybe 300-400 usable, mostly boys' names; Wikidata unknown until the query runs. Together with the 239 this plausibly reaches 25+ for the ~40 common syllables (Ka, Ma, Sa, Ra, Pa, Va, A, Na, Da, Ga, Ha...), 10-20 for the middle group, and under 5 for the 15 hard padas.

## 4. How names must be checked before sale (native speaker, meanings)
- **Two reviewers, signed sheet per name:** (a) a native Telugu speaker (spelling in Telugu script, natural English spelling, whether the name is actually used in AP/Telangana and sounds right); (b) a Sanskrit reader or family priest (meaning, gender, and that the name is auspicious; no names meaning death, invisibility, destruction, or tied to a sad story).
- **Meaning rule:** our own one-line wording; at least two independent printed or public-domain references agree on the sense; no copying from MomJunction, Behind the Name or any baby-name site.
- **Gender rule:** grammatical gender in Sanskrit is checked, and the feminine form is a real used form (for example Amrutha, Lalitha), not an auto-generated -a/-i ending.
- **Syllable rule:** first syllable matches the pada by `syllableKey`; regional variants are printed as variants, not mixed silently.
- **Script rule:** Devanagari, Telugu and English match each other; final consonants get the Telugu virama only where Telugu usage does (many Telugu names add -u: Ramudu vs Rama). The reviewer decides per name.
- **Sample test before launch:** 20 random syllables, all names read aloud by the Telugu reviewer; any error rate above 2% sends the batch back.
- **Record:** keep the reviewer's name, date and source per row (a `src` and `checked` column), so customer questions can be answered.

## Sources
- Hugging Face cards read via the HF tools on 12 Dec 2026: gnumanth/vishnu-sahasranama (README, rows 301-308), ai4bharat/naamapadam, ai4bharat/Aksharantar, swami93/indian-names-1.5M, Siddhant117/indian-names-1.5M, shisha-07/Indian_Names_with_Gender_Dataset, MeghanaKap/indian_names, topsinfosolutions/indian-states-person-names.
- https://www.wikidata.org/wiki/Wikidata:Licensing
- https://en.wiktionary.org/wiki/Category:Telugu_male_given_names ; https://en.wiktionary.com/wiki/Wiktionary:COPY
- https://github.com/sanskrit-lexicon/csl-orig/blob/main/v02/mw/mwheader.xml ; https://sanskrit-lexicon.github.io/csl-guides/users/downloads-and-data
- https://pypi.org/project/names-dataset/ ; https://www.npmjs.com/package/name-db
- https://www.kaggle.com/datasets/ananysharma/indian-names-dataset ; https://www.kaggle.com/datasets/meemr5/indian-names-boys-girls (licence not readable)
- GitHub repository search via `gh search repos` (licence metadata from search results), 12 Dec 2026.
- Not reachable from this session: query.wikidata.org (proxy 403), direct GitHub repo contents (access not enabled), huggingface.co file download by curl (proxy 403; HF tools worked). Firecrawl search was out of credits.

## 5. Debug and second search (12 Dec 2026 evening, Akhil: "Do debug and search again ... All of them")
**Matching debug (`src/core.js` syllableKey):** the 108 aksharas map to the right keys; vowel length is already ignored (का = क), ai/au fold into e/o, conjuncts use their first consonant (प्र = प), श and ष count as one. Empty syllables are not a matching bug: no name in the 239-name list starts with them. Edge cases for the priest to rule on, not changed in code:
- ऋ/ृ counts as "i" (वृक्ष fits "Vi", कृष्ण fits "Ki"); क्ष counts as "Ka/Ki" (क्षितीश fits "Ki").
- Names starting श्री (Sri/Shri) fall on key "Shi", which no pada uses, so Sri-names never show.
- Telugu spelling made by Unicode offset writes न्त as న్త, where Telugu usually writes ంత (శాన్తిద vs శాంతిద). Rows with a Telugu label of their own keep it; every auto spelling is marked telugu_auto in the review sheet.

**Second search:** Wikidata (CC0) given names with a Telugu, Hindi or Sanskrit native label: 402 items (fetched in GitHub Actions over three runs because WDQS was rate-limited to 1 request a minute during an outage), 227 new usable names after dropping ones with no Devanagari/Telugu form or already in our list. Vishnu Sahasranama (MIT, gnumanth/vishnu-sahasranama, licence line read 12 Dec): 1,000 rows, 776 new after cutting visarga/-am endings and long epithets. Hugging Face search for "telugu names", "sanskrit names", "indian baby names": no matching dataset (only US/AU/Canada baby-name sets).

**If every candidate passed review** (`research/name-coverage-2026-12-12.txt`): syllables with 10+ names go from 1 to 35, empty ones from 33 to 28. Many Sahasranama rows are epithets, not baby names (e.g. "Vriksha" = tree, "Aushadha" = medicine), so the real number after review will be lower.
Still empty: Chu, Cho, Lu, Vu, Vo, Nga, Ho, No, Yi, Ye, Ge, Tha, Jha, Nya, Do and the 13 retroflex padas (Ta/Tha/Da/Dha/Na series). For those the kit already offers the star's other padas.

**Review sheet:** `research/name-review-sheet.csv` (1,003 rows; opens in Google Sheets). Columns for the reviewers: ok as a baby name, Telugu spelling fix, Kalpa's own meaning, reviewer, date. Approved rows move into `src/names.js` with their source; nothing in the sheet reaches the app or the kit before that (test in `test/kit.test.js`).

## 6. Two-source check, 22 Dec 2026 (`tools/checked_names.js`)
**Rule** (kept from section 4, made mechanical): a name reaches the app and the kit without a person's review only when its Devanagari, Telugu spelling, English spelling and gender each agree across at least two independent publishers (Wikidata, AI4Bharat Aksharantar, the Sahasranama dataset, Wiktionary; two Wikidata facts count once), and its printed meaning is a CC0 Wikidata gloss confirmed by a second publisher. The threshold for a syllable stays at 10 (`MIN_NAMES`). Section 4's native-speaker and priest sign-off still applies before sale.

**Data** (snapshot in `research/name-evidence-2026-12-22/`): WDQS was limited to 1 request a minute, so the workflow now asks QLever's Wikidata mirror first: 7,414 Telugu labels of Indian people by given name, 4,149 given-name sex counts, 1,141 given-name items with Telugu or Hindi labels, 753 named-after links, 1,688 lexemes with English glosses (Sanskrit 1,606, Telugu 82, Hindi 0); Aksharantar 10,091 matching pairs; Wiktionary 2,140 entries (confirmation only).

**Result:** 5 names pass (Anand, Anant, Prithu, Sundar, Vishnu). Syllables with 10+ names: **1 of 108, unchanged**; 74 thin, 33 none. Of 3,894 words that are names in some source, 90 agree on Telugu, English and gender, but only a handful have a meaning in a source whose licence lets us print it: open, commercially reusable data carries almost no meanings for Indian given names (Wikidata lexemes cover few Sanskrit words and no Hindi glosses in English; Wiktionary is share-alike; Monier-Williams digital is non-commercial).

**Next:** `research/name-review-next-2026-12-22.csv` lists 28 names that pass every check except the meaning, with their pada and sources, for the reviewers to write and sign the meaning; even all 28 would make only 2 syllables ready. Reaching 10 per syllable needs people (a Telugu speaker and a priest writing meanings from section 3's public-domain references), not more open data.
