# Reel 23 Dec 2026: "Obsidian + Claude: The Ultimate AI Productivity Setup! Part 1" (AI Simplified)

Akhil sent it at 13:44 IST (Facebook reel 1064082976723554, a ~25 s loop re-posted by "AI Simplified").
Read frame by frame in the cloud browser (not logged in). Not one of today's already-handled reels.

## What the reel shows
- Top half: an Obsidian graph view with hundreds of dots; zoomed in, the node names are Claude Code docs pages
  (`_src-setup`, `_src-quickstart`, `_src-troubleshoot-install`, `_src-keybindings`, `amazon-bedrock`, `microsoft-foundry`),
  then the obsidian.md download page ("Free without limits").
- Captions (speaker): "if you don't ... Obsidian knowledge graph to improve Claude Code ... you're falling behind",
  "set up Obsidian, then inside that we designate a [folder] ... everything that is part of ... and create a ...".
- The speaker and the graph match Chase AI's write-up "Graphify + Obsidian + Claude Code second brain" (chaseai.io, 8 Jun 2026,
  Chase Hannegan): Claude Code docs (145 documents) → Graphify → 591 nodes / 685 links → `--obsidian` export → opened as a vault,
  so Claude Code walks concept → source page instead of grepping 145 files.

## Tools, each checked
| Tool | Real source (checked 23 Dec 2026) | Second source | Kalpa today | Verdict |
|---|---|---|---|---|
| Graphify | github.com/Graphify-Labs/graphify, Apache-2.0, ~164k stars, pushed 20 Dec 2026; PyPI `graphifyy` 0.9.132 | chaseai.io post; lucasrosati/claude-code-memory-setup README (MIT, ~1.1k stars) | Taken since 22 Oct (A82): code-only map, pinned 0.9.93, README still pointed at the old repo name | Keep. Fixed the link; A551 tests the bump. Docs mode stays off: it sends files to a model |
| Obsidian | obsidian.md: "Free without limits" (shown in the reel); desktop + phone apps | Chase AI post; lucasrosati README ("Obsidian: free") | Not used; the repo is already plain Markdown, so any folder of it opens as a vault | Optional viewer for Akhil only. Nothing installed by us (rule 2) |
| Graphify `--obsidian` export | Skill form only (`/graphify . --obsidian --obsidian-dir`); the headless CLI has no such flag (lucasrosati README) | Chase AI post (`graphify --obsidian`) | n/a | Replaced by our own `docs_map.py obsidian` (no model) |
| "71.5x fewer tokens" (lucasrosati) | README itself: author-reported, not reproducible; ~20k tokens of files vs ~280 tokens of graph output | — | — | Not used as a fact |
| Karpathy LLM Wiki pattern | Already checked 22 Dec (reel-strix-four-repos-2026-12-22.md): Kalpa already works this way | — | `00-hq/knowledge/` (692 pages), research notes, factory lessons, Notion wiki sync | Nothing new |
| Second-brain plugins (AgriciDaniel/claude-obsidian ~17k stars, eugeniughelbur/obsidian-second-brain ~5.8k, both MIT) | GitHub search 23 Dec | — | — | Not taken: AGENT-TOOLS.md bars third-party memory add-ons |

## What was built (A550)
`00-hq/tools/docs_map.py`: the reel's idea on our own 1,671 Markdown pages, stdlib only, no model, no install, runs anywhere.
- Edges: Markdown links plus plain repo paths the pages already write (`00-hq/tools/graph/`), 1,939 links; and roadmap ids (A82...).
- `query "words"` (BM25, so ROADMAP.md doesn't win by size) → best pages with links to / from and their items.
  "graphify code map" answers in 799 bytes; the 10 pages that mention Graphify are ~481 KB to read.
- `item A82` → the roadmap line + every page that mentions it. `lint` → broken internal links (2 found, both in generated
  marketing packs). `obsidian` → 538 item notes in git-ignored `docs-map-out/`; open the repo folder in Obsidian for the graph.
- Test: `python3 00-hq/tools/test_docs_map.py` (temp vault + real repo), added to the Kalpa quality workflow.

## For Akhil
Nothing needed. If he ever wants to see the graph himself: Obsidian (free) on his laptop, "Open folder as vault" on the repo.
