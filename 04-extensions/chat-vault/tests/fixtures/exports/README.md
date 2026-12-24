# Export test files

Files that look like the official "export my data" files from each AI site, used only by the tests.

| File | Source | License |
|---|---|---|
| chatgpt-real.json | adamkwhite/claude-memory-mcp `scripts/sanitized_chatgpt.json` (a real ChatGPT export with personal data removed, mid-2025) | MIT, (c) 2025 Adam White |
| chatgpt-bruhs.json, chatgpt-manifest.json, claude-bruhs.json, claude-manifest.json, grok-bruhs.json | bruhs-dev/bruhs-ai `crates/bruhs-core/src/import/fixtures/` | MIT, (c) 2026 Bryant Le |
| chatgpt-dfir.json, chatgpt-dfir-001.json, claude-dfir.json, deepseek-dfir.json, gemini-dfir.json | efij/AgentDFIR `internal/parsers/aiexport/testdata/` | MIT, (c) 2026 Efi Jeremiah |
| gemini-threadvault.json | ResulKarahasanMD/ThreadVault `Fixtures/Synthetic/GeminiTakeout/MyActivity.json` | MIT, (c) 2026 Resul Ahmet Karahasan |
| gemini-agentsview.html | kenn-io/agentsview `internal/parser/testdata/gemini-apps/MyActivity.html` | MIT |
| gemini-imbue.html | imbue-ai/datalib `.../google_takeout/tests/fixtures/Takeout_v2/My Activity/Gemini Apps/MyActivity.html` | MIT |
| copilot-activity-history.csv, perplexity-conversations-*.json | written for this project, in the shape that siddsachar/row-bot's tests document | ours |
| gemini-takeout-synthetic.json | written for this project (23 Dec 2026) in the shape of a real Takeout MyActivity.json: field names as read by matthewmcneill/gemini-takeout-viewer and EfeTunc/memferry (titleUrl, safeHtmlItem, attachedFiles, imageFile, Canvas records). Made-up chats, no personal data | ours |

All but chatgpt-real.json are made-up chats built to match the real formats. One real export per site is still the final check.
