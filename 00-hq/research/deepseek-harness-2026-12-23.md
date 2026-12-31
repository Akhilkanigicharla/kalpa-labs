# DeepSeek Harness (`dsh`): checked 23 Dec 2026

Source: a Facebook reel Akhil shared on 23 Dec 2026 showing github.com/deepseek-ai/deepseek-harness.

## Verdict
Real, official and free (MIT). Worth one thing for Kalpa today: an **optional engine for the night-shift coder** on the
second Oracle server, because it speaks the plain OpenAI chat format that the free OpenRouter models (DeepSeek, Qwen,
GLM, Kimi, Nemotron, Gemma) are built for. Added as `00-hq/oracle-coder/dsh_engine.py`, **off until Akhil switches it on**.
Not worth it for the company brain, the gold quant agents or the marketing agents (reasons below).

## Facts, each from more than one source
| Fact | Sources |
|---|---|
| Official DeepSeek project: pinned on the deepseek-ai GitHub org, linked from deepseek.com/en/harness, LICENSE says "Copyright (c) 2026 DeepSeek" | GitHub org page; deepseek.com/en/harness; LICENSE in the clone |
| MIT licence, so commercial use is allowed with the notice kept (our rule 3) | LICENSE; npm `@deepseek-ai/dsh` licence field; aiagentslist.io |
| Developer preview since Aug 2026, breaking changes expected; **not security audited**, "must not be treated as secure or production-ready" | README; SAFETY.md; dev.to (kushkrg) |
| Very active: ~270k stars and 33k forks (GitHub page, Nov copy); newest commit 23 Dec 2026; npm latest `0.3.0-rc.4` | GitHub; our clone; `npm view` |
| The harness is free; you pay only the model provider. Works with any OpenAI-Chat, OpenAI-Responses or Anthropic-format endpoint, so OpenRouter free models work with our own key | `packages/llm/llm-pi-ai/README.md`; docs/user/guide/providers.md; aiagentslist.io |
| Computer use ("cua") works only on **macOS and Windows** (Swift / Windows UI Automation), experimental | `packages/computer-use/README.md`; aiagentslist.io |
| Signing in with a DeepSeek account sends session logs to DeepSeek; with your own key it does not. Usage telemetry is on by default and is switched off with `DSH_TELEMETRY_DISABLED=1` | aiagentslist.io; DeepSeek's network-proxy docs in the repo |

## What we tested here (Linux, Node 22, a fake local model, no key, no internet model calls)
- `dsh --profile headless` booted, sent 23 tools (read, write, edit, grep, glob, bash, apply_patch, subagent, web_fetch…),
  ran a bash tool call the model asked for and returned the answer: **2 s, ~180 MB peak memory** (the coder box has 1 GB).
- Sandbox (`workspace-write`): a write to a folder outside the working copy got "Permission denied", even as root.
  Temp folders (`/tmp`) stay writable by design.
- One run = 2 model calls for a one-step task once the extra "session title" call is switched off (it would cost one more
  of OpenRouter's 50 free calls a day).
- Install size: ~850 MB in node_modules; npm says it wants Node.js 24 (it ran on 22, but install.sh installs 24 for it).

## Where it fits Kalpa
| Area | Fit | Why |
|---|---|---|
| Night-shift coder (Oracle, A505) | **Yes, optional** | Claude Code reaches free models through OpenRouter's Anthropic-format endpoint, which OpenRouter only guarantees with Anthropic models; dsh's native OpenAI format suits the free models. Same safety wrapper (unprivileged user, no GitHub token, draft PR only). |
| Company brain (A540) | No | The brain is a small standard-library service with its own model fallbacks; a 850 MB agent runtime adds risk, not money. |
| Gold quant agents (b7) | No | Real-money trading must not run on an unaudited agent that executes model-written commands. |
| Marketing agents (n8n) | No | They draft text through n8n + OpenRouter already; dsh adds nothing there. |
| Computer use | No | macOS/Windows only, and our rule 2 says nothing gets installed on Akhil's PC. |
| Python SDK (`deepseek-harness-sdk`) | Later, maybe | Only if a future job needs a full coding agent called from Python. |

## How to turn it on (Akhil's yes needed, server change)
GitHub > Actions > **oracle-coder-deploy** > Run workflow, mode `smoke`, engine `dsh`. That installs Node.js 24 and dsh
`0.3.0-rc.4` on the second Oracle server and checks which free model can finish a real tool task. Engine `claude` switches
back. Until then nothing on the server changes.

## Used since 24 Dec 2026: the free builder's second try
Akhil asked whether the harness is in use. It was not: every coder deploy ran with engine `keep`. Side-by-side trial the same day, same
free model (Nemotron 3.5 Super on OpenRouter), scored by checks neither engine saw (branch `trial/dsh-vs-builder-2026-12-24`, runs
51585032326 and 51593276042):

| Engine | Task | Result | Model calls | Minutes |
|---|---|---|---|---|
| DeepSeek Harness | spend jump | 9 of 9 | 10 | 5.6 |
| DeepSeek Harness | fix list | 12 of 12 | 12 | 3.5 |
| Our builder | spend jump, 8,000-token answers | cut off twice, nothing written | 2 | 4.7 |
| Our builder | spend jump, 32,000-token answers | 9 of 9 | 1 | 4.2 |
| Our builder | fix list | not run: the day's 50 free calls were gone | 0 | 0 |

Two tasks are a small sample. Both can do the work; ours costs a tenth of the calls. Akhil's pick: "Yes, as second try" (`00-hq/autoship/second_try.py`).
