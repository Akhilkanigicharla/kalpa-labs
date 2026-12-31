# Night-shift coder on the second Oracle server (A505)

Akhil, 17 Dec 2026: "utilise that free oracle server to run Claude code 24*7 free ... Use magnitude repo".

## What it is

- **Claude Code CLI** (`@anthropic-ai/claude-code`) installed on the second free Oracle server (129.159.237.246,
  the n8n box; never the gold-bot server). Instead of Anthropic's models it talks to **free OpenRouter models**
  through OpenRouter's Claude Code endpoint (`ANTHROPIC_BASE_URL=https://openrouter.ai/api`,
  openrouter.ai/docs/cookbook/coding-agents/claude-code-integration). Claude's own models can't be downloaded or run
  for free; OpenRouter says Claude Code is only *guaranteed* with Anthropic's models, so other models can stumble on
  tool calls. The smoke test picks the first free model that completes a real tool-using task.
- **kalpa-coder** (systemd timer, 05:45 and 20:00 IST; 05:45 is just after OpenRouter's free daily limit resets at 00:00 UTC, before the agent team uses it): takes the first open line of `00-hq/agents/coder-queue.md`,
  works on branch `coder/<date>-<task>` and opens a **draft pull request**. It never pushes to main, never changes
  `.github/` or secret-looking files, never deploys, posts, pays or messages anyone. Akhil merges.
- Safety: Claude Code runs as the unprivileged user `kalpacoder` in a throwaway clone. Only the root wrapper holds the
  GitHub token, and it pushes from its own clone after re-checking the changed files, so a bad model can't steal it.

## Limits (checked 17 Dec 2026)

| Free option | Limit | Fit for Claude Code |
|---|---|---|
| OpenRouter `:free` models | 50 requests/day for all free models together (under $10 credit bought), 20/min | Works; shared with the agent team, so the coder is capped at 2 runs/day x 20 turns |
| Groq free | 1,000 requests/day/model but 8k tokens/min | No: one Claude Code request is ~15-30k tokens |
| Cerebras "Free Trial" | needs a verified payment method; $5 credit expires in 30 days | Not free |
| Gemini API free | numbers only shown in AI Studio; ~20/day reported for Flash | Too small |
| Magnitude (local models) | free, unlimited, runs on CPU | This box has 1 GB RAM. Smallest Magnitude model needs ~1 GB, coding ones 4.4-14 GB |

## Magnitude (github.com/magnitudedev/magnitude, Apache 2.0)

Local model server that profiles the machine, picks a model and connects Claude Code, OpenCode, Codex, Cline and
others to it (`curl -fsSL https://magnitude.dev/install.sh | sh`, then `magnitude setup`). It needs a machine with RAM:
the free Oracle **Ampere A1** allowance (2 Arm CPUs, 12 GB since 15 Jun 2026) fits Gemma 4 12B (7.1 GB) or
Qwen 3.5 4B (4.4 GB), but not the coding models (Qwen 3.8 27B 12.2 GB, Qwen 3.6 35B-A3B 13.9 GB). On 2 CPUs expect a
few words a second, so it suits slow overnight jobs, not live work. Not installed yet: it needs the A1 server.

## How to add a task

- The coder takes the first open line, works on its own branch, and opens a **draft PR** for Akhil to review.
- It never merges, deploys, posts, or touches `.github/` or secrets.
- Runs twice daily on free OpenRouter models — keep tasks small and specific (one file or one fix).
- Add a task as `- [ ] what to do, which files`. Delivered tasks stay in the queue.

## Optional engine: DeepSeek Harness (23 Dec 2026, off by default)

`dsh_engine.py` can run the same task with **DeepSeek Harness** (`dsh`, DeepSeek's own MIT agent harness) instead of
Claude Code. It talks the plain OpenAI chat format the free OpenRouter models are built for, keeps the same safety
wrapper, turns DeepSeek's telemetry off and stops after `CODER_MAX_TURNS` model steps. Switch: run **oracle-coder-deploy**
with engine `dsh` (adds Node.js 24 + dsh `0.3.0-rc.4`, about 850 MB) or `claude` to go back. Notes and tests:
`00-hq/research/deepseek-harness-2026-12-23.md`, `python3 00-hq/oracle-coder/test_dsh_engine.py`.

## Deploy

Actions > **oracle-coder-deploy** > Run workflow: `install`, `smoke` (live model check) or `run` (one task now).
Keys come from repo secrets over SSH: `OPENROUTER_API_KEY`, `TELEGRAM_BOT_TOKEN`, and `GH_DISPATCH_TOKEN`
(fine-grained, kalpa-labs only: Contents, Actions and **Pull requests** read/write). Tests: `python3 00-hq/oracle-coder/test_kalpa_coder.py`.
