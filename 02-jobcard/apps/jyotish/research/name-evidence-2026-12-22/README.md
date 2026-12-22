# Name evidence snapshot, 22 Dec 2026

Inputs for `tools/checked_names.js`, saved from branch `data/names-candidates` (workflow `names-candidates`, run 51026079922), gzipped.
Not shipped (`00-hq/launch/stage_apps.sh` drops `research/`).

| File | Contents | Licence |
|---|---|---|
| `wikidata-names.json.gz` | Wikidata given-name items, Telugu labels and sex of Indian people by given name, named-after (P138), Hindi/Sanskrit/Telugu lexemes with English glosses (queried through QLever's Wikidata mirror) | CC0 1.0 |
| same file, key `aksharantar` | AI4Bharat Aksharantar pairs (Telugu or Hindi word, English spelling) for the words above | CC0 (mined) / CC BY 4.0 (manual), AI4Bharat |
| same file, key `wiktionary_confirm_only` | Wiktionary glosses via kaikki.org for the same words, used only to confirm a sense or gender; never printed in the app or the kit | CC BY-SA 4.0 / GFDL, Wiktionary contributors |
| `vishnu-sahasranama.jsonl.gz` | gnumanth/vishnu-sahasranama on Hugging Face | MIT, © 2026 Hemanth HM |

Rebuild: `node tools/checked_names.js research/name-evidence-2026-12-22 2026-12-22 > research/name-coverage-2026-12-22.txt`
