# Open-source AI chat export / backup projects on GitHub (checked 22 Dec 2026)

Akhil asked (22 Dec) that each app take the best from top GitHub repos. Searched GitHub (by stars, then recent pushes) for
ChatGPT/Claude/Gemini/DeepSeek/Grok export, backup, search and folder extensions. Only MIT/Apache projects may be reused in a
product we sell; GPL/AGPL and unlicensed code is read for ideas only, never copied. Stars and dates are from the GitHub API.

| Repo | Stars | Licence | Last push | What it does | Used? |
|---|---|---|---|---|---|
| pionxzh/chatgpt-exporter | 2,988 | MIT | 13 Dec 2026 | ChatGPT export: text, PNG, Markdown, HTML, JSON (OpenAI/SillyTavern) | Checked; its bulk export calls ChatGPT's private API, which we avoid on purpose (site terms). Filename templates noted for later. |
| saeedezzati/superpower-chatgpt | 1,704 | none | Jun 2024 | Search, folders, export inside ChatGPT | Not copied (no licence). Confirms folders + search are the core demand. |
| rashidazarang/chatgpt-chat-exporter | 459 | MIT | 15 Dec 2026 | Lightweight ChatGPT export | Nothing new for us. |
| abraxas914/VESTI | 350 | none | Oct 2026 | Local-first AI conversation memory hub | Not copied (no licence); same direction as ours. |
| abacaj/chatgpt-backup | 277 | MIT | Jul 2024 | Script that backs up all ChatGPT chats via its API | Not used (private API). |
| Hugo-COLLIN/SaveMyPhind-conversation-exporter | 248 | unclear | Jan 2026 | Save ChatGPT, Claude, Perplexity, Phind | Not copied (licence unclear). |
| revivalstack/ai-chat-exporter | 235 | MIT | 18 Dec 2026 | ChatGPT, Claude, Copilot, Gemini, Grok to Markdown/JSON, outline of questions | **Adopted (ideas, rewritten in our code):** ChatGPT's newer turn layout read by its hidden "You said:" heading; Claude's thinking block left out and artifacts kept as one line; #tags in a chat title become tags; a list of questions to jump through long chats. Its selectors also confirmed ours for Gemini, Copilot (www.copilot.com) and Grok. |
| Sxuan-Coder/gemini_chat_export | 184 | Apache-2.0 | Sep 2026 | Gemini export with scroll-to-load | Same scroll-up approach as our readFull(). |
| Covai-Labs/ace | 141 | AGPL-3.0 | 21 Dec 2026 | Privacy-focused AI chat exporter | Not copied (AGPL). |
| akivacp/chatgpt-json-tree-viewer | 83 | MIT | 17 Dec 2026 | Viewer for ChatGPT export branches | Confirms our importer's choice: follow current_node, the branch the person last saw. |
| sugurutakahashi-1234/ai-chat-md-export | 63 | MIT | 10 Dec 2026 | CLI: ChatGPT and Claude exports to Markdown | Same official export formats our importer reads. |
| StashDock/StashDock | 1,207 | AGPL-3.0 | Dec 2026 | Local visual context library for AI | Not copied (AGPL). |
| rajz3006/ChatVault | 15 | MIT | Jul 2026 | Local-first AI chat history assistant | Another "ChatVault" name: one more reason to rename. |

No code was copied: each adopted idea was written fresh in `lib/sites.ts`, `lib/model.ts` (titleTags) and the vault's chat
screen, with a credit comment, and covered by new tests (`tests/sites.test.ts`, 34 tests in all).
