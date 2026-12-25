# Library versions Kalpa uses (for the company brain)

Written by `python3 00-hq/libdocs/lib_docs.py page`; a test fails when a version here is out of date.
To see how a library works at our version: `python3 00-hq/libdocs/lib_docs.py ask <library> "question"` in a
GitHub job or a session. It reads the library's own docs at that version, free and with no account.

| Library | Our version | Licence | Set in |
|---|---|---|---|
| playwright | 1.64.0 | Apache-2.0 | 04-extensions/src/package.json |
| wxt | 0.21.4 | MIT | 04-extensions/src/package.json |
| vite | 8.1.5 | MIT | 04-extensions/src/package.json |
| vitest | 5.0.4 | MIT | 04-extensions/src/package.json |
| zod | 4.6.7 | MIT | 08-microapps/pinveil/packages/mcp/package.json |
| mcp-sdk | 1.32.3 | MIT | 08-microapps/pinveil/packages/mcp/package.json |
| simplewebauthn | 14.2.1 | MIT | 00-hq/site/package.json |
| netlify-blobs | 11.1.12 | MIT | 00-hq/site/package.json |
| idb | 8.0.4 | ISC | 04-extensions/src/package.json |
| minisearch | 7.2.0 | MIT | 04-extensions/chat-vault/package.json |
| fflate | 0.8.2 | MIT | 04-extensions/chat-vault/package.json |
| pdf-lib | 1.17.1 | MIT | 02-jobcard/package.json |
| pandas | 3.0.6 | BSD-3-Clause | 07-trading/requirements.txt |
| scikit-learn | 1.9.1 | BSD-3-Clause | 07-trading/requirements.txt |
| yfinance | 1.7.0 | Apache-2.0 | 07-trading/requirements.txt |
| pipecat | 1.13.0 | BSD-2-Clause | 01-botbhai/botbhai/voice/requirements.txt |
| hyperframes | 0.8.169 | Apache-2.0 | 01-botbhai/botbhai/social/hfvideo.py |
| upload-artifact | v4 | MIT | .github/workflows/quality.yml |
| actions-cache | v4 | MIT | .github/workflows/agent-eval.yml |
| setup-node | v4 | MIT | .github/workflows/quality.yml |
