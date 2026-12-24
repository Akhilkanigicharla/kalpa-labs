# Reel, 24 Dec 2026: "Five websites to know when building with AI" (ssktechy, Facebook)

Read signed out in the cloud browser: the full caption and the frames for sites 1, 3, 4 and 5. Site 2 (Smithery) is taken from the caption, because Facebook's sign-in wall came back before its frame.
Corrected the same day: the first version of this note said React Bits and 21st.dev parts can never go in anything we sell. That was too broad, as the closer reading below shows. Akhil asked for all three ("make it or find a way").


| Site | What it is | Checked at the source, 24 Dec 2026 | Verdict for Kalpa |
|---|---|---|---|
| skills.sh | a ranked list of ready-made agent skills | already our source (`find-skills`, A546) | **In use.** The reel's screen led to taste-copywriting (Leonxlnx/taste-skill, MIT), which we had not read: its rules are now in `design/BRAND-WORDS.md`, read by our writing roles, and `polishcheck` fails vague buttons (A615) |
| Smithery | a directory of MCP servers | smithery.ai/future: its API, CLI, accounts and hosted servers shut on 31 Oct 2026; only a directory is left | **Left out.** The reel is out of date. If a server is ever needed, look in the official list, registry.modelcontextprotocol.io |
| 21st.dev | React components to copy | Terms, pricing and help pages: code belongs to its authors, each part shows its own licence (most community parts are MIT), copying from the site itself needs a visible link back | **Use an MIT part from its original project, with its notice.** Nothing copied from the site itself, and never its previews. Our own parts come first: the grove kit (A617) |
| React Bits | animated React components | LICENSE.md, read in full: MIT plus Commons Clause. Fine inside a finished website or app, for any purpose; the parts themselves may not be sold or passed on, alone, in a bundle or as a port | **Allowed inside a finished React app, with its notice. Not in the agent template, code packs or a shared kit.** Our plain pages get the same kinds of effect from the grove kit (A617) |
| Context7 | current library docs for coding agents | Works without an account at a low limit they do not state; 1,000 calls a month with a free account; self-hosting is Enterprise only. Community-written, with no promise of accuracy | **We built our own (A616):** `libdocs/lib_docs.py` reads 20 libraries' official docs at the versions we pin, free, for sessions, GitHub jobs and the free builder |

Also on the reel's skills.sh screen: frontend-design, impeccable and addyosmani/agent-skills are in use already. premium-frontend-ui (github/awesome-copilot, MIT) was read and left out: it asks for dark neon looks, grain and glass, which Akhil's white design rule and `vibecheck` bar.
