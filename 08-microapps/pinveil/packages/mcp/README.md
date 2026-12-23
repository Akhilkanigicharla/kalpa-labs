# @kalpalabs/pinveil-mcp

An MCP server (stdio) that helps coding agents add PinVeil to a project safely. Test keys only.

## Quickstart (5 lines)
```bash
cd packages/mcp && npm ci                                   # once
claude mcp add pinveil -e PINVEIL_SECRET_KEY=pv_secret_test_… -- node "$PWD/src/index.js"
# then ask: "Add PinVeil to this React app and check the integration"
```
The agent will call `pinveil_quickstart`, preview `pinveil_add_to_project`, apply it when you agree, and
finish with `pinveil_check_integration`.

## Tools
| Tool | What it does | Writes? |
|---|---|---|
| `pinveil_quickstart` | Install lines + client and server code for `html`, `react`, `nextjs`, `vue`, `svelte`, `express`, `flask`, `wordpress` (from `templates/`) | No |
| `pinveil_add_to_project` | A patch preview; with `apply: true` it creates the files and adds `PINVEIL_SECRET_KEY=pv_secret_test_your_key_here` to `.env.example`. Only inside the given absolute folder; refuses `..`, links that leave it, and never overwrites a file | Only with `apply: true` |
| `pinveil_create_test_session` | Optionally sets a test PIN, then starts a session; returns `session`, `token`, `pair_url` | Test data on PinVeil |
| `pinveil_verify` | Reads a finished test session's result (once) | No |
| `pinveil_check_integration` | Reads the project and reports: a secret key in browser code or a public env var (`NEXT_PUBLIC_…`, `VITE_…`), no server-side `/verify`, and done handlers that unlock or redirect without asking the server. Keys are masked in the report | No |

`PINVEIL_SECRET_KEY` must be a `pv_secret_test_` key; `pv_secret_live_` keys are refused before any request. Optional
`PINVEIL_API_BASE` (https, or http for localhost) points at a staging server.

## Cursor (`.cursor/mcp.json`)
```json
{ "mcpServers": { "pinveil": { "command": "node", "args": ["/ABSOLUTE/PATH/packages/mcp/src/index.js"], "env": { "PINVEIL_SECRET_KEY": "pv_secret_test_…" } } } }
```

## VS Code (`.vscode/mcp.json`; the key is asked for, not stored)
```json
{
  "inputs": [{ "type": "promptString", "id": "pinveil-key", "description": "PinVeil test secret key (pv_secret_test_…)", "password": true }],
  "servers": { "pinveil": { "type": "stdio", "command": "node", "args": ["/ABSOLUTE/PATH/packages/mcp/src/index.js"], "env": { "PINVEIL_SECRET_KEY": "${input:pinveil-key}" } } }
}
```
Don't commit a file that contains a key.

## Develop
`npm ci && npm test` (an MCP client drives every tool in memory against `../testing/fake-api.mjs`, plus a
stdio run of `src/index.js`). Dependencies: `@modelcontextprotocol/sdk` 1.32.3 (MIT) and `zod` 4.6.7 (MIT); all
transitive licences are MIT/ISC/BSD. Licence: UNLICENSED (Kalpa Labs). Not published to npm.
