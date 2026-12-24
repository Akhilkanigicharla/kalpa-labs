# Account sync: where each connector's endpoints come from (23-24 Dec 2026)

Account sync (opt-in, per site, "Sync now" only) calls the same endpoints each site's own web app uses, from the content
script on that site, with the person's own session. These endpoints are undocumented and can change at any time, so each
connector records its source here. Rule (owner, 23 Dec 2026): a connector is **verified** only when its endpoints match an
open-source exporter or client whose source was updated in 2025-2026; otherwise the vault marks it **Unverified**.
Facts (endpoint paths, field positions) were taken from these sources; no code was copied from the AGPL one.

Sources were read on 24 Dec 2026 (raw files on raw.githubusercontent.com, commit dates from GitHub's commit feeds).
Not checked against a real signed-in account from this environment: each release still needs one live run per site
(RELEASE checklist), and the stop rules (sign-in, check page, not JSON, "changed") end a run safely if a site moved.

| Site | Status in the vault | Endpoints | Sources (file, last change) |
|---|---|---|---|
| ChatGPT | Verified | `GET /api/auth/session` (accessToken, memory only); `GET /backend-api/conversations?offset&limit&order=updated` → `{items:[{id,title,create_time,update_time}], total}`; `GET /backend-api/conversation/<id>` → export-file shape (`mapping`, `current_node`) | pionxzh/chatgpt-exporter `src/api.ts` (MIT, 2.9K stars), last commit 13 Dec 2026; mvanhorn/agent-tincan `extension/ops.js` (MIT, Chrome extension; repo commits to 24 Dec 2026), which also sends `order=updated` |
| Claude | Verified | `GET /api/organizations` → `[{uuid, capabilities}]` (first with `chat`, or with none); `GET /api/organizations/<org>/chat_conversations?limit=100&offset=n` → `[{uuid,name,created_at,updated_at}]` (an unpaged list is capped); `GET …/chat_conversations/<uuid>?tree=True&rendering_mode=messages&render_all_tools=true` → `chat_messages` with `parent_message_uuid`, `current_leaf_message_uuid` | socketteer/Claude-Conversation-Exporter `content.js`, last commit 29 Apr 2026; garrytan/gbrain `src/core/connectors/providers/claude.ts` (MIT; its spec says checked 25 Aug 2026; source of the limit/offset paging and the org choice); agent-tincan `extension/ops.js` (MIT, Dec 2026) |
| Gemini | Verified | `POST /_/BardChatUi/data/batchexecute?rpcids=MaZiqc&source-path=/app&bl&f.sid&hl&_reqid&rt=c`, form `f.req=[[["MaZiqc","[13,token,[pinned,null,1]]",null,"generic"]]]` and `at` → `[_, nextToken, [["c_<id>", title, …, [s, ns] at 5]]]`; `rpcids=hNvQHb`, `[\"c_<id>\",n,null,1,[0],[4],null,1]` → turns newest first, `[[c,r],_,[[prompt]],[[candidates],_,_,"rc_<chosen>"],[s,ns]]`; `at`/`bl`/`f.sid` from the page's `SNlM0e`/`cfb2h`/`FdrFJe` | agent-tincan `extension/ops.js` and `internal/history/gemini.go` (MIT, a Chrome extension reading the same calls; paging by token, page size 13, error row code 5 = deleted chat, `/sorry/` and `cf-mitigated` as block signs); HanaokaYuzu/Gemini-API `src/gemini_webapi/components/chat_mixin.py` (AGPL-3.0, facts only, last change 15 Aug 2026; confirms pinned and unpinned lists and the turns payload with a count) |
| DeepSeek | Off by policy (later beta), Unverified | see the file header of `lib/sync/deepseek.ts` | none readable on 23 Dec 2026; must be verified before any beta |
| Grok | Off by policy (later beta), Unverified | see the file header of `lib/sync/grok.ts` | none readable on 23 Dec 2026; must be verified before any beta |
| Perplexity | Never (terms ban third-party software) | none: no connector | n/a |
| Copilot | Never (terms ban bots and scrapers) | none: no connector | n/a |

## Choices made from the sources

- Page sizes stay at or below what the sources use: ChatGPT 50 (exporter batches 100; the web app 28), Claude 100
  (gbrain), Gemini 13 (agent-tincan). Gemini reads up to 500 turns per chat (the clients pass a caller-chosen count).
- Each list stops on an empty page or a page with nothing new, so an endpoint that ignores `offset` can't loop.
- Claude's list order isn't documented: the whole list is read, then sorted newest first (as gbrain does).
- ChatGPT team workspaces: only the personal space is read (a workspace needs the `Chatgpt-Account-Id` header, which
  would mean another call to `/backend-api/accounts/check`; left out on purpose).
- Stop signs (agent-tincan `check()`/`antiBot()`): `cf-mitigated` header, a redirect, 403 with an HTML page, an HTML or
  non-JSON body. The run never scans chat text for words like "captcha" (a chat may be about captchas).
- Rate (legal read 6.3): one request at a time, at least 2.5 s apart (Claude 4 s) plus up to 30% random; 429/5xx waits
  about 1 then 5 minutes (or a longer Retry-After up to 30 minutes) and then stops; at most 300 chats read per site per day.

## Re-check

Before each store release, and whenever a site's sync stops with "answered in a way we didn't expect", re-read the sources
above and run one live sync per site on a test account. If a site changes, switch it off in
`00-hq/site/chat-vault/sync-policy.json` the same day (each install reads it at its next Sync now once its copy is 12 hours old).
